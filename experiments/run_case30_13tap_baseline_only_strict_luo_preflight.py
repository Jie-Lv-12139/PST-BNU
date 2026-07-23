#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

import experiments.run_case30_13tap_dual_recipient_reference_lexicographic_v7_formal as scenario_runner
import experiments.run_case30_13tap_reference_lexicographic_v7_formal as shared
from experiments.run_case30_13tap_alternative_placement_funnel import (
    _solve_ac_task,
)
from experiments.case30_baseline_only_preflight_gate import (
    evaluate_preflight_gate,
)
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_baseline_only_strict_luo_"
    "preflight_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_baseline_only_strict_luo_"
    "preflight_v1.json"
)
CHECKPOINT = OUTPUT.with_suffix(".checkpoint.json")
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict, str, dict]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DEVELOPMENT_PREFLIGHT":
        raise ValueError("baseline-only preflight protocol is not frozen")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("baseline-only preflight runner drifted")
    gate_module = registration["gate_module"]
    if _sha256(ROOT / gate_module["path"]) != gate_module["sha256"]:
        raise ValueError("baseline-only preflight gate module drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"baseline-only preflight input drifted: {item['path']}"
            )
    source = registration["scenario_source"]
    source_path = ROOT / source["preregistration_path"]
    formal = json.loads(source_path.read_text(encoding="utf-8"))
    if _sha256(source_path) != source["preregistration_sha256"]:
        raise ValueError("sanitized scenario protocol drifted")
    return registration, hashlib.sha256(raw).hexdigest(), formal


def _monitor(stop_event: threading.Event, interval_seconds: float) -> None:
    while not stop_event.is_set():
        record = shared._checkpoint_from_frame()
        record["schema_version"] = (
            "case30_baseline_only_preflight_checkpoint_v1"
        )
        shared._atomic_write(CHECKPOINT, record)
        stop_event.wait(interval_seconds)


def _run_m(study, scenario_set, config):
    return solve_matpower_luo_decomposition(
        study,
        method="M",
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        max_iterations=int(config["max_iterations"]),
        max_wall_seconds=float(config["max_wall_seconds"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        scenario_parallel_workers=1,
        scenario_parallel_backend="sequential",
        ac_solver_threads_per_worker=int(config["core_budget"]),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(config["core_budget"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        partition_reference_max_rounds=0,
        partition_transfer_mode="baseline",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1e6,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=1,
        require_branching_certificate=False,
        branching_certificate_wall_fraction=0.0,
        initial_tap_vector=(0, 0),
    )


def _ac_record(factors, tap, registration, label):
    config = registration["post_m_ac_audit"]
    if tap is None:
        return {
            "label": label,
            "tap_vector": None,
            "physical_status": "NOT_RUN",
            "objective": None,
            "relative_gap": None,
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    return _solve_ac_task((
        label,
        factors,
        PAIR,
        tuple(tap),
        float(config["time_limit_seconds"]),
        float(config["relative_gap_tolerance"]),
        None,
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite baseline-only preflight")
    registration, registration_sha, formal = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / formal["base_physical_protocol"]["path"]
    )
    study, scenario_set, factors = scenario_runner._formal_scenario_set(
        physical,
        formal,
    )
    config = registration["m_configuration"]
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(
            stop_event,
            float(registration["checkpoint_interval_seconds"]),
        ),
        daemon=True,
        name="case30-baseline-only-preflight-monitor",
    )
    started = time.perf_counter()
    monitor.start()
    try:
        result = _run_m(study, scenario_set, config)
        stop_event.set()
        monitor.join(timeout=5.0)
        summary = shared._result_summary(result)
        shared._atomic_write(CHECKPOINT, {
            "schema_version": "case30_baseline_only_preflight_checkpoint_v1",
            "status": "M_COMPLETE_AC_AUDIT_RUNNING",
            "m_result": summary,
        })
        zero_ac = _ac_record(factors, (0, 0), registration, "zero")
        selected_ac = _ac_record(
            factors,
            summary["best_tap_vector"],
            registration,
            "selected",
        )
        gate = evaluate_preflight_gate(
            summary,
            zero_ac,
            selected_ac,
            registration,
        )
        record = {
            "schema_version": "case30_13tap_baseline_only_preflight_v1",
            "status": gate["status"],
            "claim_scope": "DEVELOPMENT_PREFLIGHT_ONLY",
            "registration_sha256": registration_sha,
            "elapsed_wall_seconds": time.perf_counter() - started,
            "m_result": summary,
            "zero_tap_original_ac": zero_ac,
            "selected_tap_original_ac": selected_ac,
            "preflight_gate": gate,
            "formal_case_closed": False,
            "project_complete": False,
        }
        shared._atomic_write(OUTPUT, record)
        shared._atomic_write(CHECKPOINT, {
            "schema_version": "case30_baseline_only_preflight_checkpoint_v1",
            "status": "FINISHED",
            "output_sha256": _sha256(OUTPUT),
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        })
        print(json.dumps({
            "status": record["status"],
            "elapsed_wall_seconds": record["elapsed_wall_seconds"],
            "tap": summary["best_tap_vector"],
            "gap": summary["relative_gap"],
            "improvement": gate["original_ac_improvement"],
            "benefit_to_gap_ratio": gate["benefit_to_current_gap_ratio"],
        }, indent=2, sort_keys=True))
        return 0
    except BaseException as exc:
        shared._atomic_write(CHECKPOINT, {
            "schema_version": "case30_baseline_only_preflight_checkpoint_v1",
            "status": "FAILED",
            "error_type": type(exc).__name__,
            "error": str(exc),
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        })
        raise
    finally:
        stop_event.set()
        monitor.join(timeout=5.0)


if __name__ == "__main__":
    raise SystemExit(main())
