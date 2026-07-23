#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import sys
import threading
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import numpy as np

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from experiments.run_case30_13tap_reference_blocker_current import (
    _json_safe,
    _sha256,
    _summary,
)
from experiments.run_case30_13tap_single_recipient_formal_backup import (
    _atomic_write,
    _checkpoint_from_luo_locals,
    _find_luo_frame,
    _load_registration as _load_formal_registration,
    _scenario_set,
)
import pst_decomp.matpower_perspective as perspective
import pst_decomp.matpower_perspective_dual_selection as dual_selection
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT / "experiments/case30_13tap_selector_trace_preregistration.json"
)
OUTPUT = ROOT / "results/experiments/case30_13tap_selector_trace_v1.json"
CHECKPOINT = (
    ROOT
    / "results/experiments/case30_13tap_selector_trace_v1.checkpoint.json"
)


def _finite_scalar(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _numeric_stats(values) -> dict:
    array = np.asarray(values, dtype=float).ravel()
    finite = array[np.isfinite(array)]
    absolute = np.abs(finite)
    positive = absolute[absolute > 0.0]
    return {
        "count": int(array.size),
        "finite_count": int(finite.size),
        "nonzero_count": int(positive.size),
        "min_nonzero_abs": (
            float(np.min(positive)) if positive.size else None
        ),
        "median_abs": (
            float(np.median(absolute)) if absolute.size else None
        ),
        "max_abs": float(np.max(absolute)) if absolute.size else None,
    }


def _phase_name(order: str, index: int) -> str:
    names = {
        "linf_then_reference": (
            "min_linf",
            "reference_on_linf_face",
        ),
        "reference_then_linf": (
            "scaling_min_linf",
            "reference_primary_without_epigraph",
            "linf_on_reference_face",
        ),
        "reference_weighted": (
            "scaling_min_linf",
            "weighted_reference",
        ),
        "reference_dual_feasible": (
            "scaling_min_linf",
            "weighted_reference_dual_feasible",
        ),
    }
    sequence = names.get(order, ())
    return sequence[index] if index < len(sequence) else f"phase_{index + 1}"


class _SelectorTrace:
    """Observe selector calls without changing any solver input or result."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._local = threading.local()
        self._records: list[dict] = []
        self._original_selector = (
            perspective.select_conic_kkt_reference_cut
        )
        self._original_solve = dual_selection._solve_conic_lp

    def select(self, *args, **kwargs):
        previous = getattr(self._local, "selection", None)
        record = {
            "reference_id": str(kwargs.get("reference_id", "")),
            "selection_order": str(
                kwargs.get("selection_order", "linf_then_reference")
            ),
            "y_anchor": tuple(float(value) for value in kwargs["y_anchor"]),
            "y_reference": tuple(
                float(value) for value in kwargs["y_reference"]
            ),
            "phases": [],
        }
        self._local.selection = record
        try:
            selection = self._original_selector(*args, **kwargs)
            record["selection"] = asdict(selection)
            return selection
        except BaseException as exc:
            record["selector_exception"] = {
                "type": type(exc).__name__,
                "message": str(exc),
            }
            raise
        finally:
            self._local.selection = previous
            with self._lock:
                self._records.append(_json_safe(record))

    def solve(
        self,
        selector,
        objective,
        *,
        deadline,
        feasibility_tolerance,
    ):
        parent = getattr(self._local, "selection", None)
        index = len(parent["phases"]) if parent is not None else 0
        order = (
            str(parent["selection_order"])
            if parent is not None else "unscoped"
        )
        matrix = selector.matrix
        phase = {
            "phase_index": index,
            "phase_name": _phase_name(order, index),
            "program": {
                "matrix_shape": tuple(int(value) for value in matrix.shape),
                "matrix_nnz": int(matrix.nnz),
                "matrix_data": _numeric_stats(matrix.data),
                "rhs": _numeric_stats(selector.rhs),
                "objective": _numeric_stats(objective),
                "dual_scales": _numeric_stats(selector.dual_scales),
                "stationarity_scales": _numeric_stats(
                    selector.stationarity_scales
                ),
                "objective_scale": float(selector.objective_scale),
                "coefficient_scale": float(selector.coefficient_scale),
                "feasibility_tolerance": float(feasibility_tolerance),
            },
        }
        started = time.perf_counter()
        try:
            solution = self._original_solve(
                selector,
                objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tolerance,
            )
            vector = np.asarray(solution.x, dtype=float).ravel()
            phase["result"] = {
                "raw_status": str(solution.status),
                "iterations": getattr(solution, "iterations", None),
                "solve_time": _finite_scalar(
                    getattr(solution, "solve_time", None)
                ),
                "primal_objective": _finite_scalar(
                    getattr(solution, "obj_val", None)
                ),
                "dual_objective": _finite_scalar(
                    getattr(solution, "obj_val_dual", None)
                ),
                "objective_gap": dual_selection._clarabel_objective_gap(
                    solution
                ),
                "primal_residual": _finite_scalar(
                    getattr(solution, "r_prim", None)
                ),
                "dual_residual": _finite_scalar(
                    getattr(solution, "r_dual", None)
                ),
                "vector": _numeric_stats(vector),
                "certified_by_repository_rule": (
                    dual_selection._clarabel_solution_is_certified(
                        solution,
                        vector,
                        expected_size=int(matrix.shape[1]),
                        feasibility_tolerance=feasibility_tolerance,
                    )
                ),
            }
            return solution
        except BaseException as exc:
            phase["solver_exception"] = {
                "type": type(exc).__name__,
                "message": str(exc),
            }
            raise
        finally:
            phase["observer_wall_seconds"] = time.perf_counter() - started
            if parent is not None:
                parent["phases"].append(_json_safe(phase))

    def records(self) -> tuple[dict, ...]:
        with self._lock:
            return tuple(self._records)

    def checkpoint_summary(self) -> dict:
        records = self.records()
        failures = tuple(
            record for record in records
            if record.get("selection", {}).get("failure_reason")
        )
        return {
            "selector_call_count": len(records),
            "selector_failure_count": len(failures),
            "selector_failure_reasons": [
                (
                    f"{record['reference_id']}:"
                    f"{record['selection']['failure_reason']}"
                )
                for record in failures
            ],
        }


def _load_registration() -> tuple[dict, str, dict, dict]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRACE":
        raise ValueError("selector trace protocol is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("selector trace runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"selector trace input drifted: {item['path']}")
    formal, formal_sha, amendment, amendment_sha = (
        _load_formal_registration()
    )
    if formal_sha != registration["formal_source"]["preregistration_sha256"]:
        raise ValueError("selector trace FORMAL preregistration drifted")
    if amendment_sha != registration["formal_source"]["amendment_sha256"]:
        raise ValueError("selector trace FORMAL amendment drifted")
    return registration, registration_sha, formal, amendment


def _monitor(
    stop_event: threading.Event,
    interval_seconds: float,
    trace: _SelectorTrace,
) -> None:
    while not stop_event.is_set():
        frame = _find_luo_frame()
        if frame is None:
            record = {
                "schema_version": "case30_selector_trace_checkpoint_v1",
                "status": "WAITING_FOR_LUO_FRAME",
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        else:
            record = _checkpoint_from_luo_locals(dict(frame.f_locals))
            record["schema_version"] = (
                "case30_selector_trace_checkpoint_v1"
            )
        record["selector_trace"] = trace.checkpoint_summary()
        _atomic_write(CHECKPOINT, record)
        stop_event.wait(interval_seconds)


def _trace_status(
    summary: dict,
    records: tuple[dict, ...],
    registration: dict,
) -> tuple[str, dict]:
    failures = tuple(
        record for record in records
        if record.get("selection", {}).get("failure_reason")
    )
    observed = sorted(
        (
            f"{record['reference_id']}:"
            f"{record['selection']['failure_reason']}"
        )
        for record in failures
    )
    expected = sorted(registration["success_gate"]["expected_failures"])
    failed_phases = tuple(
        phase
        for record in failures
        for phase in record["phases"]
    )
    phase_evidence_complete = bool(failed_phases) and all(
        phase.get("program", {}).get("matrix_nnz", 0) > 0
        and "raw_status" in phase.get("result", {})
        and "primal_residual" in phase.get("result", {})
        and "dual_residual" in phase.get("result", {})
        for phase in failed_phases
    )
    gate = {
        "expected_failures_match": observed == expected,
        "failed_phase_evidence_complete": phase_evidence_complete,
        "required_reference_rounds_match": (
            summary["partition_reference_round_count"]
            == int(
                registration["success_gate"]["required_reference_rounds"]
            )
        ),
        "missing_dual_leaf_count_zero": (
            summary["missing_dual_leaf_count"] == 0
        ),
        "missing_dual_row_count_zero": (
            summary["missing_dual_row_count"] == 0
        ),
        "observed_failures": observed,
    }
    status = (
        "TRACE_COMPLETE_REPRODUCED_BLOCKER"
        if all(
            value for key, value in gate.items()
            if key != "observed_failures"
        )
        else "TRACE_INCOMPLETE_OR_DRIFT"
    )
    return status, gate


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite selector trace")
    registration, registration_sha, formal, amendment = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / formal["base_physical_protocol"]["path"]
    )
    study, scenario_set, _ = _scenario_set(physical, formal, amendment)
    config = registration["solver_configuration"]
    trace = _SelectorTrace()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(
            stop_event,
            float(config["checkpoint_interval_seconds"]),
            trace,
        ),
        daemon=True,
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
            patch.object(
                dual_selection,
                "_solve_conic_lp",
                trace.solve,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                load_scenario_set=scenario_set,
                total_variation_radius=0.0,
                relative_gap_tolerance=float(
                    config["relative_gap_tolerance"]
                ),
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
        summary = _summary(result)
        records = trace.records()
        status, gate = _trace_status(
            summary,
            records,
            registration,
        )
        record = {
            "schema_version": "case30_13tap_selector_trace_v1",
            "status": status,
            "claim_scope": "DEVELOPMENT_OBSERVATION_ONLY",
            "registration_sha256": registration_sha,
            "elapsed_wall_seconds": time.perf_counter() - started,
            "solver_input_altered_by_trace": False,
            "formal_rerun_authorized_by_trace": False,
            "algorithm_pass_claimed": False,
            "trace_gate": gate,
            "selector_trace": records,
            "result": summary,
        }
        _atomic_write(OUTPUT, _json_safe(record))
        _atomic_write(
            CHECKPOINT,
            {
                "schema_version": "case30_selector_trace_checkpoint_v1",
                "status": "FINISHED",
                "output_sha256": _sha256(OUTPUT),
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        )
        print(json.dumps(_json_safe(record), indent=2, sort_keys=True))
        return 0
    except BaseException as exc:
        _atomic_write(
            CHECKPOINT,
            {
                "schema_version": "case30_selector_trace_checkpoint_v1",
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
