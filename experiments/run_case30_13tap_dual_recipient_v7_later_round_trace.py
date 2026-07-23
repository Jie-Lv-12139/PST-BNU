#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

import experiments.run_case30_13tap_dual_recipient_reference_lexicographic_v7_formal as formal_runner
import experiments.run_case30_13tap_selector_trace as trace_base
import pst_decomp.matpower_perspective as perspective
import pst_decomp.matpower_perspective_dual_selection as dual_selection
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_v7_later_round_"
    "trace_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_dual_recipient_v7_"
    "later_round_trace_v1.json"
)
CHECKPOINT = OUTPUT.with_suffix(".checkpoint.json")
_LEGACY_PHASE_NAME = trace_base._phase_name

def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _v7_phase_name(order: str, index: int) -> str:
    if order == "reference_dual_feasible":
        names = (
            "reference_primary_without_epigraph",
            "linf_on_reference_optimal_face",
        )
        return names[index] if index < len(names) else f"phase_{index + 1}"
    return _LEGACY_PHASE_NAME(order, index)

def _load_registration() -> tuple[dict, str, dict]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DEVELOPMENT_TRACE":
        raise ValueError("later-round trace protocol is not frozen")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("later-round trace runner drifted")
    for item in registration["frozen_inputs"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"later-round trace input drifted: {item['path']}")
    source = registration["formal_source"]
    formal_path = ROOT / source["preregistration_path"]
    formal = json.loads(formal_path.read_text(encoding="utf-8"))
    if _sha256(formal_path) != source["preregistration_sha256"]:
        raise ValueError("sanitized dual-recipient FORMAL protocol drifted")
    if formal["status"] != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("source FORMAL protocol is not frozen")
    return registration, hashlib.sha256(raw).hexdigest(), formal

def _monitor(
    stop_event: threading.Event,
    interval_seconds: float,
    trace: trace_base._SelectorTrace,
) -> None:
    while not stop_event.is_set():
        frame = trace_base._find_luo_frame()
        if frame is None:
            record = {
                "schema_version": "case30_v7_later_round_trace_checkpoint_v1",
                "status": "WAITING_FOR_LUO_FRAME",
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        else:
            locals_snapshot = dict(frame.f_locals)
            record = trace_base._checkpoint_from_luo_locals(locals_snapshot)
            record["schema_version"] = (
                "case30_v7_later_round_trace_checkpoint_v1"
            )
            for name in (
                "partition_reference_failure_reasons",
                "partition_reference_selection_failure_reasons",
                "partition_reference_selection_fallback_reasons",
            ):
                record[name] = list(locals_snapshot.get(name, ()))
        record["selector_trace"] = trace.checkpoint_summary()
        trace_base._atomic_write(CHECKPOINT, record)
        stop_event.wait(interval_seconds)

def _trace_gate(
    summary: dict,
    records: tuple[dict, ...],
    registration: dict,
) -> tuple[str, dict]:
    failures = tuple(
        item
        for item in records
        if item.get("selection", {}).get("failure_reason")
    )
    observed = [
        f"{item['reference_id']}:{item['selection']['failure_reason']}"
        for item in failures
    ]
    counts = {key: observed.count(key) for key in sorted(set(observed))}
    required = registration["success_gate"]["required_failures"]
    required_match = all(
        counts.get(item["key"], 0) >= int(item["minimum_occurrences"])
        for item in required
    )
    failed_phase_evidence_complete = bool(failures) and all(
        item["phases"]
        and all(
            phase.get("program", {}).get("matrix_nnz", 0) > 0
            and "raw_status" in phase.get("result", {})
            and "primal_residual" in phase.get("result", {})
            and "dual_residual" in phase.get("result", {})
            and "objective_gap" in phase.get("result", {})
            for phase in item["phases"]
        )
        for item in failures
    )
    gate = {
        "required_failures_reproduced": required_match,
        "failed_phase_evidence_complete": failed_phase_evidence_complete,
        "minimum_reference_rounds_reached": (
            summary["partition_reference_round_count"]
            >= int(registration["success_gate"]["minimum_reference_rounds"])
        ),
        "missing_dual_leaf_count_zero": (
            summary["missing_dual_leaf_count"] == 0
        ),
        "missing_dual_row_count_zero": (
            summary["missing_dual_row_count"] == 0
        ),
        "observed_failure_counts": counts,
    }
    booleans = tuple(
        value for key, value in gate.items()
        if key != "observed_failure_counts"
    )
    if all(booleans):
        status = "TRACE_COMPLETE_REQUIRED_LATER_ROUND_FAILURES_REPRODUCED"
    elif all(booleans[1:]):
        status = "TRACE_COMPLETE_DIFFERENT_LATER_ROUND_FAILURE"
    else:
        status = "TRACE_INCOMPLETE_OR_DRIFT"
    return status, gate


def _run(study, scenario_set, config):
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
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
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


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite later-round trace")
    registration, registration_sha, formal = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / formal["base_physical_protocol"]["path"]
    )
    study, scenario_set, _ = formal_runner._formal_scenario_set(
        physical,
        formal,
    )
    config = registration["solver_configuration"]
    trace = trace_base._SelectorTrace()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(
            stop_event,
            float(config["checkpoint_interval_seconds"]),
            trace,
        ),
        daemon=True,
        name="case30-v7-later-round-trace-monitor",
    )
    started = time.perf_counter()
    monitor.start()
    try:
        with (
            patch.object(
                perspective,
                "select_conic_kkt_reference_cut",
                trace.select,
            ),
            patch.object(dual_selection, "_solve_conic_lp", trace.solve),
            patch.object(trace_base, "_phase_name", _v7_phase_name),
        ):
            result = _run(study, scenario_set, config)
        summary = trace_base._summary(result)
        records = trace.records()
        status, gate = _trace_gate(summary, records, registration)
        record = {
            "schema_version": "case30_13tap_v7_later_round_trace_v1",
            "status": status,
            "claim_scope": "POST_FORMAL_DEVELOPMENT_OBSERVATION_ONLY",
            "registration_sha256": registration_sha,
            "elapsed_wall_seconds": time.perf_counter() - started,
            "solver_input_altered_by_trace": False,
            "formal_evidence_claimed": False,
            "algorithm_pass_claimed": False,
            "trace_gate": gate,
            "selector_trace": records,
            "result": summary,
        }
        trace_base._atomic_write(OUTPUT, trace_base._json_safe(record))
        trace_base._atomic_write(
            CHECKPOINT,
            {
                "schema_version": "case30_v7_later_round_trace_checkpoint_v1",
                "status": "FINISHED",
                "output_sha256": _sha256(OUTPUT),
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        )
        print(json.dumps({
            "status": status,
            "elapsed_wall_seconds": record["elapsed_wall_seconds"],
            "trace_gate": gate,
            "result": {
                "partition_reference_round_count": (
                    summary["partition_reference_round_count"]
                ),
                "relative_gap": summary["relative_gap"],
                "best_tap_vector": summary["best_tap_vector"],
            },
        }, indent=2, sort_keys=True))
        return 0
    except BaseException as exc:
        trace_base._atomic_write(
            CHECKPOINT,
            {
                "schema_version": "case30_v7_later_round_trace_checkpoint_v1",
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "selector_trace": trace.checkpoint_summary(),
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        )
        raise
    finally:
        stop_event.set()
        monitor.join(timeout=5.0)


if __name__ == "__main__":
    raise SystemExit(main())
