#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import threading
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _build_study,
    _solve_ac_task,
)
from pst_decomp.matpower_uncertainty import build_load_scenario_set_from_bus_factors
from pst_decomp.pglib_publication_benchmark import (
    run_pglib_publication_benchmark,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_single_recipient_formal_backup_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_single_recipient_formal_backup_execution_amendment.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_single_recipient_formal_backup_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/case30_13tap_single_recipient_formal_backup_v1.checkpoint.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _atomic_write(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(_json_safe(record), indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _find_luo_frame():
    for frame in tuple(sys._current_frames().values()):
        current = frame
        while current is not None:
            if (
                current.f_code.co_name == "solve_matpower_luo_decomposition"
                and current.f_globals.get("__name__") == "pst_decomp.matpower_luo"
            ):
                return current
            current = current.f_back
    return None


def _checkpoint_from_luo_locals(local_state: dict) -> dict:
    iterations = tuple(local_state.get("iterations", ()))
    oracles = tuple(local_state.get("oracles", ()))
    evaluated = tuple(local_state.get("evaluated", ()))
    reference_taps = tuple(local_state.get("partition_reference_taps", ()))
    latest_oracles = tuple(local_state.get("scenario_oracles", ()))
    combined_taps = frozenset(evaluated) | frozenset(reference_taps)
    start = local_state.get("start")
    elapsed = (
        None
        if not isinstance(start, (int, float))
        else max(0.0, time.perf_counter() - float(start))
    )
    latest_iteration = None if not iterations else asdict(iterations[-1])
    return {
        "schema_version": "case30_formal_checkpoint_v1",
        "status": "RUNNING",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed,
        "latest_iteration": latest_iteration,
        "incumbent_tap_vector": local_state.get("incumbent_tap"),
        "evaluated_tap_count": len(evaluated),
        "partition_reference_tap_count": len(frozenset(reference_taps)),
        "combined_distinct_tap_count": len(combined_taps),
        "oracle_count": len(oracles),
        "spatial_node_count": sum(
            int(getattr(oracle, "spatial_nodes", 0)) for oracle in oracles
        ),
        "missing_dual_leaf_count": sum(
            int(getattr(oracle, "missing_dual_leaf_count", 0))
            for oracle in oracles
        ),
        "latest_scenario_ac_statuses": [
            str(getattr(oracle, "ac_status", "UNKNOWN"))
            for oracle in latest_oracles
        ],
        "partition_reference_failure_count": int(
            local_state.get("partition_reference_failures", 0)
        ),
        "partition_reference_selection_failure_count": int(
            local_state.get("partition_reference_selection_failures", 0)
        ),
        "partition_reference_selection_fallback_count": int(
            local_state.get("partition_reference_selection_fallbacks", 0)
        ),
        "branching_certificate_status": local_state.get(
            "branching_certificate_status",
            "NOT_STARTED",
        ),
        "termination_reason": local_state.get(
            "termination_reason",
            "RUNNING",
        ),
        "monitor_scope": (
            "read-only completed-iteration/oracle snapshot; not resumable "
            "solver state"
        ),
    }


def _monitor_luo(stop_event: threading.Event, interval_seconds: float) -> None:
    while not stop_event.is_set():
        frame = _find_luo_frame()
        if frame is None:
            record = {
                "schema_version": "case30_formal_checkpoint_v1",
                "status": "WAITING_FOR_LUO_FRAME",
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
                "monitor_scope": (
                    "read-only completed-iteration/oracle snapshot; not "
                    "resumable solver state"
                ),
            }
        else:
            record = _checkpoint_from_luo_locals(dict(frame.f_locals))
        _atomic_write(CHECKPOINT, record)
        stop_event.wait(interval_seconds)


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("case30 single-recipient FORMAL backup is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_FORMAL_EXECUTION":
        raise ValueError("case30 FORMAL execution amendment is not frozen")
    if amendment["base_preregistration"]["sha256"] != registration_sha:
        raise ValueError("case30 FORMAL base preregistration drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 FORMAL backup input drifted: {item['path']}"
            )
    if _sha256(Path(__file__)) != amendment["corrected_runner"]["sha256"]:
        raise ValueError("case30 corrected FORMAL backup runner drifted")
    return (
        registration,
        registration_sha,
        amendment,
        hashlib.sha256(amendment_raw).hexdigest(),
    )


def _scenario_set(physical, registration, amendment):
    config = registration["formal_factor"]
    factors = tuple(float(value) for value in config["bus_load_multipliers"])
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role=amendment["interface_correction"]["optimizer_role_encoding"],
        scenario_names=(config["scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_single_recipient_formal_backup_v1",
        generator_configuration={
            "recipient_bus_id": 2,
            "formal_total_load_share": 0.147,
            "formal_shift_mw": 41.6598,
            "selection_scope": "FORMAL_TEST_single_recipient_backup",
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != config["factor_sha256"]:
        raise ValueError("case30 FORMAL backup factor drifted")
    if scenario_set.fingerprint != amendment["interface_correction"][
        "corrected_optimizer_scenario_set_fingerprint"
    ]:
        raise ValueError("case30 FORMAL backup scenario set drifted")
    return study, scenario_set, factors


def _run_m(study, scenario_set, registration, registration_sha):
    config = registration["m_configuration"]
    return run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=True,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["core_budget"]),
        luo_max_wall_seconds=float(config["wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(config["core_budget"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=1,
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            config["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1e6,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": "FORMAL_SINGLE_RECIPIENT_14P7_BACKUP",
            "scenario_role": "FORMAL_TEST_via_INTEGRATION_optimizer_role",
            "preregistration_sha256": registration_sha,
            "train_tap_read": "false",
            "train_bound_read": "false",
            "train_cut_read": "false",
            "train_checkpoint_read": "false",
            "cartesian_tap_vectors_materialized": "false",
            "selected_placement": json.dumps(list(PAIR)),
        },
    )


def _ac_audit(factors, tap, registration, label):
    config = registration["post_m_ac_audit"]
    return _solve_ac_task((
        label,
        factors,
        PAIR,
        tuple(tap),
        config["time_limit_seconds"],
        config["relative_gap_tolerance"],
        None,
    ))


def _diagnostics(row):
    families = row.cuts_by_family_dict
    return {
        "benchmark_row_status": row.status,
        "termination_reason": row.termination_reason,
        "partition_reference_rounds": families.get(
            "partition_reference_round",
            0,
        ),
        "partition_reference_failures": families.get(
            "partition_reference_failure",
            0,
        ),
        "partition_reference_selection_failures": families.get(
            "partition_reference_selection_failure",
            0,
        ),
        "partition_reference_selection_fallbacks": families.get(
            "partition_reference_selection_fallback",
            0,
        ),
        "leaf_parametric_time_limits": families.get(
            "leaf_parametric_time_limit",
            0,
        ),
        "fractional_rows": families.get(
            "partition_fractional_reanchor_master",
            0,
        ),
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "scenario_worker_failures": row.scenario_parallel_worker_failure_count,
        "master_model_build_count": row.master_model_build_count,
        "perspective_obbt_workers_effective": (
            row.perspective_obbt_workers_effective
        ),
    }


def _gate(row, diagnostics, zero_ac, selected_ac, registration):
    gates = registration["scientific_acceptance"]
    gap_fraction = row.gap_percent / 100.0
    improvement = None
    if (
        zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
    ):
        improvement = (
            float(zero_ac["objective"]) - float(selected_ac["objective"])
        ) / abs(float(zero_ac["objective"]))
    passed = (
        row.status == "PASS"
        and row.strict_luo_status == "PASS"
        and row.integrated_kocuk_luo_status == "PASS"
        and row.branching_certificate_status == "PASS"
        and row.gap_percent
        <= 100.0 * float(registration["m_configuration"]["relative_gap_tolerance"])
        + 1e-6
        and max(abs(value) for value in row.tap_vector)
        >= int(gates["far_tap_minimum_index"])
        and diagnostics["partition_reference_rounds"] == 6
        and diagnostics["partition_reference_failures"] == 0
        and diagnostics["partition_reference_selection_failures"] == 0
        and diagnostics["partition_reference_selection_fallbacks"] == 0
        and diagnostics["leaf_parametric_time_limits"] == 0
        and row.missing_dual_leaves == 0
        and diagnostics["fractional_rows"] > 0
        and diagnostics["scenario_worker_failures"] == 0
        and diagnostics["combined_access_fraction"]
        <= float(gates["maximum_combined_access_fraction"])
        and diagnostics["master_model_build_count"] == 1
        and diagnostics["perspective_obbt_workers_effective"] == 4
        and not row.active_path_materialized_tap_vectors
        and not row.active_path_uses_exhaustive_truth
        and zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
        and float(zero_ac["relative_gap"])
        <= float(registration["post_m_ac_audit"]["relative_gap_tolerance"]) * 1.01
        and float(selected_ac["relative_gap"])
        <= float(registration["post_m_ac_audit"]["relative_gap_tolerance"]) * 1.01
        and improvement is not None
        and improvement >= float(gates["minimum_relative_improvement"])
        and improvement
        >= float(gates["minimum_benefit_to_gap_ratio"]) * gap_fraction
    )
    return passed, improvement


def _render(record):
    row = record["benchmark"]["rows"][0]
    return "\n".join((
        "# Case30 Single-Recipient 14.7% FORMAL Backup",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Tap: `{row['tap_vector']}`",
        f"LB/UB: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Final spatial certificate: `{row['branching_certificate_status']}`",
        f"Original AC: `{record['scientific_checks']['selected_tap_original_ac']}`",
        "",
        "This is the firewalled FORMAL backup. PASS requires every registered",
        "method, dual, certificate, physical, far-tap, materiality, and",
        "nonenumeration gate.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 FORMAL backup")
    (
        registration,
        registration_sha,
        amendment,
        amendment_sha,
    ) = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    study, scenario_set, factors = _scenario_set(
        physical,
        registration,
        amendment,
    )
    started = time.perf_counter()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor_luo,
        args=(
            stop_event,
            float(registration["checkpoint"]["interval_seconds"]),
        ),
        daemon=True,
        name="case30-formal-checkpoint-monitor",
    )
    monitor.start()
    try:
        benchmark = _run_m(
            study,
            scenario_set,
            registration,
            registration_sha,
        )
    except BaseException as exc:
        stop_event.set()
        monitor.join(timeout=5.0)
        _atomic_write(CHECKPOINT, {
            "schema_version": "case30_formal_checkpoint_v1",
            "status": "PROCESS_EXITED_BEFORE_M_RESULT",
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__,
            "error": str(exc),
            "elapsed_seconds": time.perf_counter() - started,
        })
        raise
    stop_event.set()
    monitor.join(timeout=5.0)
    row, = benchmark.rows
    diagnostics = _diagnostics(row)
    _atomic_write(CHECKPOINT, {
        "schema_version": "case30_formal_checkpoint_v1",
        "status": "M_RETURNED_AC_AUDIT_PENDING",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_row": {
            "status": row.status,
            "termination_reason": row.termination_reason,
            "tap_vector": row.tap_vector,
            "lower_bound": row.lower_bound,
            "upper_bound": row.upper_bound,
            "gap_percent": row.gap_percent,
            "strict_luo_status": row.strict_luo_status,
            "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
            "branching_certificate_status": row.branching_certificate_status,
            "missing_dual_leaves": row.missing_dual_leaves,
            "combined_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
        },
        "diagnostics": diagnostics,
    })
    zero_ac = _ac_audit(factors, (0, 0), registration, "formal_zero")
    selected_ac = _ac_audit(
        factors,
        row.tap_vector,
        registration,
        "formal_selected",
    )
    passed, improvement = _gate(
        row,
        diagnostics,
        zero_ac,
        selected_ac,
        registration,
    )
    final_checkpoint = {
        "schema_version": "case30_formal_checkpoint_v1",
        "status": "FORMAL_PASS" if passed else "FORMAL_PARTIAL_NO_GO",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_row": {
            "status": row.status,
            "termination_reason": row.termination_reason,
            "tap_vector": row.tap_vector,
            "lower_bound": row.lower_bound,
            "upper_bound": row.upper_bound,
            "gap_percent": row.gap_percent,
            "strict_luo_status": row.strict_luo_status,
            "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
            "branching_certificate_status": row.branching_certificate_status,
            "missing_dual_leaves": row.missing_dual_leaves,
            "combined_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
        },
        "diagnostics": diagnostics,
        "original_ac": {
            "zero_status": zero_ac["physical_status"],
            "selected_status": selected_ac["physical_status"],
            "zero_relative_gap": zero_ac["relative_gap"],
            "selected_relative_gap": selected_ac["relative_gap"],
            "improvement": improvement,
        },
    }
    _atomic_write(CHECKPOINT, final_checkpoint)
    checkpoint_sha = _sha256(CHECKPOINT)
    record = {
        "schema_version": "case30_13tap_single_recipient_formal_backup_v1",
        "status": (
            "FORMAL_M_CLOSURE_PASS" if passed else "PARTIAL_FORMAL_M_NO_GO"
        ),
        "screen_result": "PASS_FORMAL_M" if passed else "NO_GO",
        "claim_scope": "FIREWALLED_FORMAL_SINGLE_RECIPIENT_14P7_BACKUP",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
        "formal_factor": registration["formal_factor"],
        "optimizer_scenario_set_fingerprint": scenario_set.fingerprint,
        "benchmark": benchmark.to_record(),
        "diagnostics": diagnostics,
        "post_m_ac_audit": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_checks": {
            "far_tap": (
                "PASS"
                if max(abs(value) for value in row.tap_vector)
                >= int(registration["scientific_acceptance"]["far_tap_minimum_index"])
                else "PARTIAL"
            ),
            "zero_tap_original_ac": zero_ac["physical_status"],
            "selected_tap_original_ac": selected_ac["physical_status"],
            "zero_to_selected_ac_improvement": improvement,
            "benefit_to_certified_gap_ratio": (
                None
                if improvement is None or row.gap_percent <= 0.0
                else improvement / (row.gap_percent / 100.0)
            ),
        },
        "checkpoint": {
            "path": str(CHECKPOINT.relative_to(ROOT)),
            "sha256": checkpoint_sha,
            "scope": "read-only progress snapshot; not resumable solver state",
        },
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "checkpoint": str(CHECKPOINT.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "tap_vector": list(row.tap_vector),
        "gap_percent": row.gap_percent,
        "strict_luo_status": row.strict_luo_status,
        "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
        "branching_certificate_status": row.branching_certificate_status,
        "combined_access_fraction": diagnostics["combined_access_fraction"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
