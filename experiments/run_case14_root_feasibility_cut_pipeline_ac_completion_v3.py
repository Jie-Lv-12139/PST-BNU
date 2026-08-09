#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import time
from pathlib import Path

try:
    from experiments import (
        run_case14_root_feasibility_cut_pipeline_smoke_recovery_v2 as smoke_v2,
    )
except ModuleNotFoundError as exc:
    if exc.name != "experiments":
        raise
    import run_case14_root_feasibility_cut_pipeline_smoke_recovery_v2 as smoke_v2

from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_root_feasibility_cut_pipeline_ac_completion_v3_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_root_feasibility_cut_pipeline_ac_completion_v3.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _load_registration() -> dict[str, object]:
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_AC_COMPONENT_RECOVERY":
        raise ValueError("AC component recovery preregistration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    return registration


def _render(record: dict[str, object]) -> str:
    audit = record["independent_original_ac"]
    row = (
        audit["tap_rows"][0]
        if audit is not None and audit["tap_rows"]
        else {
            "solver_status": "NOT_AVAILABLE",
            "physical_status": "NOT_AVAILABLE",
            "lower_bound": None,
            "upper_bound": None,
            "ac_balance_residual": None,
            "max_limit_violation": None,
        }
    )
    return "\n".join((
        "## Material Passport",
        "",
        "- Origin Skill: experiment-agent",
        "- Origin Mode: run",
        f"- Origin Date: {record['finished_at_utc']}",
        "- Verification Status: VERIFIED",
        "- Version Label: case14_pipeline_ac_completion_v3",
        "",
        "# Case14 Root-Feasibility Pipeline AC Component Completion",
        "",
        f"Status: `{record['status']}`",
        f"Audit tap: `{tuple(record['audit_target']['tap_vector'])}`",
        f"Solver / physical status: `{row['solver_status']} / {row['physical_status']}`",
        f"Objective interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"AC balance residual: `{row['ac_balance_residual']}`",
        f"Maximum limit violation: `{row['max_limit_violation']}`",
        "",
        "This is a post-run component recovery for pipeline verification only.",
        "The historical tap was never passed to the Luo master, its fixed-tap",
        "candidate generator, or the root-feasibility-cut generator. It cannot",
        "support an algorithm-effect, economic, convergence, or speed claim.",
        "",
    ))


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite AC completion artifact")
    registration = _load_registration()
    started_at = _utc_now()
    started_wall = time.perf_counter()

    prior_result_path = ROOT / registration["prior_short_run"]["result_path"]
    prior_checkpoint_path = (
        ROOT / registration["prior_short_run"]["checkpoint_path"]
    )
    prior_result = json.loads(prior_result_path.read_text(encoding="utf-8"))
    prior_checkpoint = json.loads(
        prior_checkpoint_path.read_text(encoding="utf-8")
    )
    prior_row = prior_result["benchmark"]["rows"][0]
    if (
        prior_result["status"] != "PARTIAL_PIPELINE_SMOKE_NOT_EVIDENCE"
        or prior_row["tap_vector"]
        or not prior_result["checks"]["real_4x13_model_and_solver_invocation"]
        or not prior_result["checks"]["root_feasibility_feature_enabled"]
        or not prior_result["checks"][
            "no_cartesian_selector_vectors_entered_active_path"
        ]
        or prior_checkpoint["status"]
        != "BENCHMARK_COMPLETE_POST_RUN_AUDITS_PENDING"
    ):
        raise ValueError("prior short-run recovery premise drifted")

    base_registration, study, scenario_set = smoke_v2.runner._load_inputs()
    audit_tap = tuple(int(value) for value in registration["audit_target"]["tap_vector"])
    historical = json.loads(
        (ROOT / registration["audit_target"]["source_path"]).read_text(
            encoding="utf-8"
        )
    )
    if (
        audit_tap != tuple(historical["benchmark"]["rows"][0]["tap_vector"])
        or study.tap_vector_count != 28561
        or base_registration["evidence_mode"] != "PIPELINE_SMOKE_NOT_EVIDENCE"
    ):
        raise ValueError("registered audit target or case14 identity drifted")

    audit = smoke_v2.runner._run_selected_ac_audit(
        scenario_set,
        audit_tap,
        base_registration["configuration"],
    )
    audit_pass = smoke_v2.runner._selected_ac_pass(
        audit,
        float(base_registration["configuration"]["relative_gap_tolerance"]),
    )
    audit_record = None if audit is None else audit.to_record()
    record = {
        "schema_version": "case14_root_feasibility_cut_pipeline_ac_completion_v3",
        "evidence_mode": "PIPELINE_COMPONENT_RECOVERY_NOT_ALGORITHM_EVIDENCE",
        "status": (
            "PASS_COMPONENT_COMPLETE_PIPELINE_SMOKE_NOT_EVIDENCE"
            if audit_pass
            else "PARTIAL_COMPONENT_COMPLETE_PIPELINE_SMOKE_NOT_EVIDENCE"
        ),
        "started_at_utc": started_at,
        "finished_at_utc": _utc_now(),
        "wall_seconds": time.perf_counter() - started_wall,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "prior_short_run": {
            "result_path": str(prior_result_path.relative_to(ROOT)),
            "result_sha256": _sha256(prior_result_path),
            "checkpoint_path": str(prior_checkpoint_path.relative_to(ROOT)),
            "checkpoint_sha256": _sha256(prior_checkpoint_path),
            "main_lower_bound": prior_row["lower_bound"],
            "main_wall_seconds": prior_row["wall_seconds"],
            "main_termination_reason": prior_row["termination_reason"],
            "selected_tap_available": False,
        },
        "audit_target": {
            "tap_vector": list(audit_tap),
            "source": "frozen_historical_ac_feasible_result_post_run_only",
            "entered_master_or_cut_generation": False,
        },
        "independent_original_ac": audit_record,
        "checks": {
            "main_component_completed": True,
            "checkpoint_component_completed": True,
            "json_and_markdown_component_completed": True,
            "independent_original_ac_invoked": audit is not None,
            "independent_original_ac_pass": audit_pass,
            "historical_tap_entered_master_or_cut_generation": False,
            "single_process_end_to_end": False,
            "component_chain_end_to_end": audit_pass,
        },
        "claim_boundary": (
            "This split recovery verifies the previously missing AC audit and "
            "serialization component only. It does not convert the 120-second "
            "main run into an incumbent-producing run and authorizes no "
            "algorithm-effect claim."
        ),
    }
    safe_record = smoke_v2.runner._json_safe(record)
    if not math.isfinite(float(prior_row["lower_bound"])):
        raise ValueError("prior short-run lower bound is not finite")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(safe_record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    report.write_text(_render(safe_record), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": safe_record["status"],
        "tap_vector": list(audit_tap),
        "solver_status": (
            None if audit_record is None else audit_record["tap_rows"][0]["solver_status"]
        ),
        "physical_status": (
            None if audit_record is None else audit_record["tap_rows"][0]["physical_status"]
        ),
        "wall_seconds": safe_record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
