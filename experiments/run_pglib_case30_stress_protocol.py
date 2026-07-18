#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import time
from pathlib import Path

from pst_decomp.case30_stress_oos import (
    run_case30_stress_oos_batch,
    summarize_case30_stress_oos,
)
from pst_decomp.case30_stress_protocol import (
    STRESS_CHECKPOINT_VERSION,
    Case30StressProtocolConfig,
    Case30StressProtocolRegistration,
    build_case30_stress_formal_batches,
    build_case30_stress_manifest,
    build_case30_stress_protocol_plan,
    validate_case30_stress_registration,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the frozen case30 congestion-stress CALIBRATION gate and, "
            "only after a positive gate, its held-out TEST."
        )
    )
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    return parser


def main() -> int:
    args = _parser().parse_args()
    registration_path = _project_path(args.registration)
    registration = Case30StressProtocolRegistration.from_record(
        _load_json(registration_path, "stress registration")
    )
    spec_path = _project_path(Path(registration.spec_path))
    config = Case30StressProtocolConfig.from_record(
        _load_json(spec_path, "stress protocol specification")
    )
    plan = build_case30_stress_protocol_plan(
        config,
        project_root=PROJECT_ROOT,
    )
    validate_case30_stress_registration(registration, plan)
    if args.plan_only:
        if args.resume:
            raise ValueError("--plan-only and --resume are mutually exclusive")
        print(plan.to_json(), end="")
        return 0
    if _tracked_dirty():
        raise RuntimeError(
            "formal stress execution requires a clean tracked worktree"
        )
    if (os.cpu_count() or 0) < config.declared_core_budget:
        raise RuntimeError("formal stress host has fewer CPUs than declared")

    raw_path = _project_path(Path(plan.expected_raw_artifact_path))
    report_path = _project_path(Path(plan.expected_report_path))
    manifest_path = _project_path(
        Path(plan.expected_scenario_manifest_path)
    )
    checkpoint_path = _project_path(Path(plan.expected_checkpoint_path))
    paths = (raw_path, report_path, manifest_path, checkpoint_path)
    if args.resume:
        checkpoint = _load_checkpoint(checkpoint_path, plan.fingerprint)
        manifest = _load_json(manifest_path, "stress scenario manifest")
        if manifest != build_case30_stress_manifest(
            plan,
            project_root=PROJECT_ROOT,
        ):
            raise RuntimeError("stress resume scenario manifest mismatch")
        checkpoint["resume_count"] += 1
    else:
        collisions = tuple(path for path in paths if path.exists())
        if collisions:
            raise RuntimeError(
                "formal stress output collision: "
                + ", ".join(str(path) for path in collisions)
            )
        manifest = build_case30_stress_manifest(
            plan,
            project_root=PROJECT_ROOT,
        )
        _write_json(manifest_path, manifest)
        checkpoint = _new_checkpoint(plan)
        _write_json(checkpoint_path, checkpoint)

    study, calibration_batches = build_case30_stress_formal_batches(
        config,
        role="CALIBRATION",
        project_root=PROJECT_ROOT,
    )
    _, test_batches = build_case30_stress_formal_batches(
        config,
        role="TEST",
        project_root=PROJECT_ROOT,
    )
    if tuple(batch.fingerprint for batch in calibration_batches) != (
        plan.calibration_batch_fingerprints
    ):
        raise RuntimeError("stress CALIBRATION fingerprints changed")
    if tuple(batch.fingerprint for batch in test_batches) != (
        plan.test_batch_fingerprints
    ):
        raise RuntimeError("stress TEST fingerprints changed")

    taps = (plan.saa_tap_vector, plan.dro_tap_vector)
    if checkpoint["calibration_summary"] is None:
        checkpoint["phase"] = "CALIBRATION"
        _run_missing_batches(
            checkpoint,
            checkpoint_path,
            key="calibration_batches",
            batches=calibration_batches,
            taps=taps,
            config=config,
        )
        checkpoint["calibration_summary"] = summarize_case30_stress_oos(
            checkpoint["calibration_batches"],
            baseline_tap_vector=plan.saa_tap_vector,
            candidate_tap_vector=plan.dro_tap_vector,
            cvar_level=config.cvar_level,
            confidence_level=config.confidence_level,
            maximum_mean_cost_increase_fraction=(
                config.maximum_mean_cost_increase_fraction
            ),
            minimum_batch_count=config.calibration_batch_count,
        )
        _write_json(checkpoint_path, checkpoint)

    calibration_status = checkpoint["calibration_summary"]["status"]
    if calibration_status != "PASS":
        checkpoint["execution_status"] = (
            "NO_DRO_BENEFIT"
            if calibration_status == "NO_DRO_BENEFIT"
            else "PARTIAL"
        )
        checkpoint["phase"] = "COMPLETE"
        checkpoint["termination_reason"] = (
            "calibration_did_not_authorize_held_out_test"
        )
        _write_json(checkpoint_path, checkpoint)
        _write_final_artifacts(
            raw_path,
            report_path,
            checkpoint_path,
            plan,
            checkpoint,
            study,
        )
        return 0

    if checkpoint["test_summary"] is None:
        checkpoint["phase"] = "TEST"
        _write_json(checkpoint_path, checkpoint)
        _run_missing_batches(
            checkpoint,
            checkpoint_path,
            key="test_batches",
            batches=test_batches,
            taps=taps,
            config=config,
        )
        checkpoint["test_summary"] = summarize_case30_stress_oos(
            checkpoint["test_batches"],
            baseline_tap_vector=plan.saa_tap_vector,
            candidate_tap_vector=plan.dro_tap_vector,
            cvar_level=config.cvar_level,
            confidence_level=config.confidence_level,
            maximum_mean_cost_increase_fraction=(
                config.maximum_mean_cost_increase_fraction
            ),
            minimum_batch_count=config.test_batch_count,
        )
    checkpoint["execution_status"] = checkpoint["test_summary"]["status"]
    checkpoint["phase"] = "COMPLETE"
    checkpoint["termination_reason"] = (
        "held_out_dro_benefit_established"
        if checkpoint["execution_status"] == "PASS"
        else "held_out_dro_benefit_not_established"
    )
    _write_json(checkpoint_path, checkpoint)
    _write_final_artifacts(
        raw_path,
        report_path,
        checkpoint_path,
        plan,
        checkpoint,
        study,
    )
    return 0


def _run_missing_batches(
    checkpoint,
    checkpoint_path,
    *,
    key,
    batches,
    taps,
    config,
):
    completed = checkpoint[key]
    if len(completed) > len(batches):
        raise RuntimeError("stress checkpoint has excess batches")
    for index, record in enumerate(completed):
        if (
            int(record["batch_index"]) != index
            or record["batch_fingerprint"] != batches[index].fingerprint
        ):
            raise RuntimeError("stress checkpoint batch identity mismatch")
    for batch_index in range(len(completed), len(batches)):
        batch_start = time.perf_counter()
        record = run_case30_stress_oos_batch(
            batch_index,
            batches[batch_index],
            taps,
            initial_time_limit_seconds=(
                config.initial_ac_time_limit_seconds
            ),
            retry_time_limit_seconds=config.retry_ac_time_limit_seconds,
            terminal_time_limit_seconds=config.tail_ac_time_limit_seconds,
            paired_objective_consistency_threshold=(
                config.paired_objective_consistency_threshold
            ),
            cvar_level=config.cvar_level,
            terminal_quality_max_rounds=config.tail_quality_max_rounds,
            workers=config.oos_parallel_workers,
        )
        completed.append(record)
        checkpoint["total_wall_seconds"] += (
            time.perf_counter() - batch_start
        )
        _write_json(checkpoint_path, checkpoint)
        print(json.dumps({
            "phase": checkpoint["phase"],
            "batch": batch_index + 1,
            "batch_count": len(batches),
            "physical_complete": record["physical_complete"],
            "quality_complete": record["quality_complete"],
            "ac_oracle_calls": record["ac_oracle_calls"],
            "wall_seconds": record["batch_wall_seconds"],
        }, sort_keys=True), flush=True)


def _new_checkpoint(plan):
    return {
        "checkpoint_version": STRESS_CHECKPOINT_VERSION,
        "protocol_id": plan.config.protocol_id,
        "plan_fingerprint": plan.fingerprint,
        "git_commit": _git_commit(),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "logical_cpu_count": os.cpu_count(),
            "declared_core_budget": plan.config.declared_core_budget,
        },
        "phase": "NOT_STARTED",
        "execution_status": "RUNNING",
        "termination_reason": None,
        "resume_count": 0,
        "total_wall_seconds": 0.0,
        "calibration_batches": [],
        "calibration_summary": None,
        "test_batches": [],
        "test_summary": None,
    }


def _load_checkpoint(path, fingerprint):
    checkpoint = _load_json(path, "stress checkpoint")
    required = {
        "checkpoint_version",
        "protocol_id",
        "plan_fingerprint",
        "git_commit",
        "environment",
        "phase",
        "execution_status",
        "termination_reason",
        "resume_count",
        "total_wall_seconds",
        "calibration_batches",
        "calibration_summary",
        "test_batches",
        "test_summary",
    }
    if set(checkpoint) != required:
        raise ValueError("stress checkpoint schema is invalid")
    if checkpoint["checkpoint_version"] != STRESS_CHECKPOINT_VERSION:
        raise RuntimeError("stress checkpoint version mismatch")
    if checkpoint["plan_fingerprint"] != fingerprint:
        raise RuntimeError("stress checkpoint plan mismatch")
    if checkpoint["git_commit"] != _git_commit():
        raise RuntimeError("stress resume git commit mismatch")
    return checkpoint


def _write_final_artifacts(
    raw_path,
    report_path,
    checkpoint_path,
    plan,
    checkpoint,
    study,
):
    checkpoint_sha256 = _file_sha256(checkpoint_path)
    status = checkpoint["execution_status"]
    record = {
        "status": status,
        "protocol_id": plan.config.protocol_id,
        "protocol_version": plan.protocol_version,
        "checkpoint_version": plan.checkpoint_version,
        "protocol_plan_fingerprint": plan.fingerprint,
        "decision_rule": plan.config.decision_rule,
        "evidence_scope": (
            "FORMAL_DISJOINT_CALIBRATION_AND_HELD_OUT_TEST_PHYSICAL_AC_"
            "INCUMBENTS_NOT_GLOBAL_NONCONVEX_AC_COST_CERTIFICATES"
        ),
        "case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": list(plan.pst_branch_indices),
        "pst_endpoints": [list(value) for value in plan.pst_endpoints],
        "pst_on_cycle": plan.pst_on_cycle,
        "pst_step_degrees": list(plan.pst_step_degrees),
        "tap_domains": [list(value) for value in plan.tap_domains],
        "tap_cost": plan.tap_cost,
        "policies": {
            "saa_rho0": {
                "tap_vector": list(plan.saa_tap_vector),
                "training_artifact": plan.config.saa_training_artifact,
                "training_artifact_sha256": (
                    plan.config.saa_training_sha256
                ),
                "solver_backed_kocuk_luo_closure": "PASS",
            },
            "dro_rho0p2": {
                "tap_vector": list(plan.dro_tap_vector),
                "training_artifact": plan.config.dro_training_artifact,
                "training_artifact_sha256": (
                    plan.config.dro_training_sha256
                ),
                "solver_backed_kocuk_luo_closure": "PASS",
            },
            "deterministic": {
                "tap_vector": list(plan.deterministic_tap_vector),
                "source_artifact": plan.config.physical_screen_artifact,
                "source_artifact_sha256": (
                    plan.config.physical_screen_sha256
                ),
                "comparison_semantics": (
                    "EXACT_POLICY_IDENTITY_WITH_DRO_NO_DUPLICATE_AC_SOLVES"
                ),
            },
        },
        "deterministic_dro_policy_identity": (
            plan.deterministic_dro_policy_identity
        ),
        "training_scenario_set_fingerprint": (
            plan.training_scenario_set_fingerprint
        ),
        "calibration_batch_fingerprints": list(
            plan.calibration_batch_fingerprints
        ),
        "test_batch_fingerprints": list(plan.test_batch_fingerprints),
        "split_disjointness_status": plan.split_disjointness_status,
        "paired_test_design_power": plan.paired_test_design_power,
        "calibration_summary": checkpoint["calibration_summary"],
        "test_summary": checkpoint["test_summary"],
        "checkpoint_path": str(checkpoint_path.relative_to(PROJECT_ROOT)),
        "checkpoint_sha256": checkpoint_sha256,
        "checkpoint_complete": checkpoint["phase"] == "COMPLETE",
        "git_commit": checkpoint["git_commit"],
        "environment": checkpoint["environment"],
        "resume_count": checkpoint["resume_count"],
        "total_wall_seconds": checkpoint["total_wall_seconds"],
        "termination_reason": checkpoint["termination_reason"],
    }
    _write_json(raw_path, record)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = report_path.with_suffix(report_path.suffix + ".tmp")
    temporary.write_text(_render_report(record), encoding="utf-8")
    temporary.replace(report_path)
    print(json.dumps({
        "status": status,
        "raw_artifact": str(raw_path),
        "report": str(report_path),
        "checkpoint": str(checkpoint_path),
        "checkpoint_sha256": checkpoint_sha256,
    }, indent=2, sort_keys=True), flush=True)


def _render_report(record):
    calibration = record["calibration_summary"]
    test = record["test_summary"]
    lines = [
        "# Case30 Congestion-Stress Formal Protocol",
        "",
        f"- Status: `{record['status']}`",
        f"- Plan fingerprint: `{record['protocol_plan_fingerprint']}`",
        "- PST branches: `(0,17)`, both on cycles",
        "- Tap domains: `(-1,0,1)^2`, step `1.75 deg`, direct cost `0`",
        "- SAA policy: `(1,-1)`",
        "- DRO policy: `(1,0)`",
        "- Deterministic policy: `(1,0)` (policy identity with DRO)",
        "",
        "## Calibration",
        "",
        _summary_line(calibration),
        "",
        "## Held-Out Test",
        "",
        _summary_line(test),
        "",
        "## Scope",
        "",
        (
            "All reported rows are physically feasible fixed-tap AC incumbents "
            "under common random numbers and the frozen symmetric tail-quality "
            "protocol. They are not claimed as globally optimal solutions of "
            "the nonconvex ACOPF."
        ),
        "",
    ]
    return "\n".join(lines)


def _summary_line(summary):
    if summary is None:
        return "Not executed because the preceding gate did not authorize it."
    comparison = summary.get("paired_conditional_cvar_comparison")
    if comparison is None:
        return f"Status `{summary['status']}`; no valid paired interval."
    return (
        f"Status `{summary['status']}` over {summary['batch_count']} by "
        f"{summary['scenarios_per_batch']} scenarios; candidate-minus-SAA "
        f"CVaR mean `{comparison['mean_candidate_minus_baseline']:.9g}`, "
        f"95% CI `[{comparison['confidence_interval_lower']:.9g}, "
        f"{comparison['confidence_interval_upper']:.9g}]`; mean-cost change "
        f"fraction `{summary['candidate_mean_cost_increase_fraction']:.9g}`."
    )


def _project_path(path):
    return path if path.is_absolute() else PROJECT_ROOT / path


def _load_json(path, label):
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label} must be readable JSON") from exc
    if not isinstance(record, dict):
        raise ValueError(f"{label} must be a JSON object")
    return record


def _write_json(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _tracked_dirty():
    result = subprocess.run(
        ("git", "status", "--porcelain", "--untracked-files=no"),
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return bool(result.stdout.strip())


def _git_commit():
    return subprocess.run(
        ("git", "rev-parse", "HEAD"),
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _file_sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
