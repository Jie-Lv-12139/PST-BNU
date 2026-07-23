#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import threading
import time
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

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
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/"
    "case30_13tap_reference_lexicographic_v7_regression_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_regression_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_regression_v1.checkpoint.json"
)


class _SelectionRecorder:
    """Record unchanged selector outputs returned to the Luo control flow."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._records: list[dict] = []
        self._original = perspective.select_conic_kkt_reference_cut

    def select(self, *args, **kwargs):
        started = time.perf_counter()
        try:
            selection = self._original(*args, **kwargs)
        except BaseException as exc:
            record = {
                "reference_id": str(kwargs.get("reference_id", "")),
                "selection_order": str(
                    kwargs.get(
                        "selection_order",
                        "linf_then_reference",
                    )
                ),
                "exception_type": type(exc).__name__,
                "exception": str(exc),
                "observer_wall_seconds": time.perf_counter() - started,
            }
            with self._lock:
                self._records.append(_json_safe(record))
            raise
        record = {
            "reference_id": str(kwargs.get("reference_id", "")),
            "selection_order": str(
                kwargs.get("selection_order", "linf_then_reference")
            ),
            "y_anchor": tuple(float(value) for value in kwargs["y_anchor"]),
            "y_reference": tuple(
                float(value) for value in kwargs["y_reference"]
            ),
            "selection": asdict(selection),
            "observer_wall_seconds": time.perf_counter() - started,
        }
        with self._lock:
            self._records.append(_json_safe(record))
        return selection

    def records(self) -> tuple[dict, ...]:
        with self._lock:
            return tuple(self._records)

    def checkpoint_summary(self) -> dict:
        records = self.records()
        return {
            "selection_call_count": len(records),
            "selection_pass_count": sum(
                record.get("selection", {}).get("status") == "PASS"
                for record in records
            ),
            "selection_failure_reasons": [
                (
                    f"{record.get('reference_id', '')}:"
                    f"{record.get('selection', {}).get('failure_reason')}"
                )
                for record in records
                if record.get("selection", {}).get("failure_reason")
            ],
        }


def _load_registration() -> tuple[dict, str, dict, dict]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_REGRESSION":
        raise ValueError("V7 regression protocol is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("V7 regression runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"V7 regression input drifted: {item['path']}")
    formal, formal_sha, amendment, amendment_sha = (
        _load_formal_registration()
    )
    if formal_sha != registration["formal_source"]["preregistration_sha256"]:
        raise ValueError("V7 regression FORMAL preregistration drifted")
    if amendment_sha != registration["formal_source"]["amendment_sha256"]:
        raise ValueError("V7 regression FORMAL amendment drifted")
    return registration, registration_sha, formal, amendment


def _monitor(
    stop_event: threading.Event,
    interval_seconds: float,
    recorder: _SelectionRecorder,
) -> None:
    while not stop_event.is_set():
        frame = _find_luo_frame()
        if frame is None:
            record = {
                "schema_version": "case30_v7_regression_checkpoint_v1",
                "status": "WAITING_FOR_LUO_FRAME",
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        else:
            record = _checkpoint_from_luo_locals(dict(frame.f_locals))
            record["schema_version"] = (
                "case30_v7_regression_checkpoint_v1"
            )
        record["selection_observer"] = recorder.checkpoint_summary()
        _atomic_write(CHECKPOINT, record)
        stop_event.wait(interval_seconds)


def _regression_gate(
    summary: dict,
    records: tuple[dict, ...],
    registration: dict,
) -> tuple[str, dict]:
    expected_calls = int(
        registration["success_gate"]["selection_call_count"]
    )
    expected_per_id = registration["success_gate"][
        "selection_calls_per_reference_id"
    ]
    reference_counts = Counter(
        record.get("reference_id", "") for record in records
    )
    selections = tuple(
        record.get("selection") for record in records
    )
    selection_certificates_pass = (
        len(selections) == expected_calls
        and all(selection is not None for selection in selections)
        and all(
            selection["status"] == "PASS"
            and selection["failure_reason"] is None
            and selection["selection_order"] == "reference_dual_feasible"
            and selection["reference_first_solver_status"]
            in {"optimal", "optimal_inaccurate"}
            and selection["min_linf_solver_status"]
            in {"optimal", "optimal_inaccurate"}
            and selection["reference_first_support"] is not None
            and selection["reference_support_floor"] is not None
            and not selection["secondary_objective_fallback"]
            and not selection["fallback_recovery_attempted"]
            for selection in selections
        )
    )
    zero_fields = (
        "partition_reference_failure_count",
        "partition_reference_selection_failure_count",
        "partition_reference_selection_fallback_count",
        "partition_reference_selection_recovery_failure_count",
        "missing_dual_leaf_count",
        "missing_dual_row_count",
    )
    gate = {
        "required_reference_rounds_match": (
            summary["partition_reference_round_count"]
            == int(
                registration["success_gate"]["required_reference_rounds"]
            )
        ),
        "selection_call_count_match": len(records) == expected_calls,
        "selection_calls_per_reference_id_match": (
            dict(reference_counts) == expected_per_id
        ),
        "selection_certificates_pass": selection_certificates_pass,
        "all_registered_zero_counts_pass": all(
            summary[field] == 0 for field in zero_fields
        ),
        "strict_luo_pass": summary["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo_pass": (
            summary["integrated_kocuk_luo_status"] == "PASS"
        ),
        "nonenumeration_pass": (
            not summary["active_path_materialized_tap_vectors"]
            and not summary["active_path_uses_exhaustive_truth"]
        ),
        "observed_reference_counts": dict(reference_counts),
        "observed_zero_fields": {
            field: summary[field] for field in zero_fields
        },
    }
    status = (
        "V7_REFERENCE_REGRESSION_PASS"
        if all(
            value for key, value in gate.items()
            if key
            not in {
                "observed_reference_counts",
                "observed_zero_fields",
            }
        )
        else "V7_REFERENCE_REGRESSION_NO_GO"
    )
    return status, gate


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite V7 regression")
    registration, registration_sha, formal, amendment = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / formal["base_physical_protocol"]["path"]
    )
    study, scenario_set, _ = _scenario_set(physical, formal, amendment)
    config = registration["solver_configuration"]
    recorder = _SelectionRecorder()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(
            stop_event,
            float(config["checkpoint_interval_seconds"]),
            recorder,
        ),
        daemon=True,
    )
    started = time.perf_counter()
    monitor.start()
    try:
        with patch.object(
            perspective,
            "select_conic_kkt_reference_cut",
            recorder.select,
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
        records = recorder.records()
        status, gate = _regression_gate(
            summary,
            records,
            registration,
        )
        record = {
            "schema_version": (
                "case30_13tap_reference_lexicographic_v7_regression_v1"
            ),
            "status": status,
            "claim_scope": "ALGORITHM_REGRESSION_ONLY",
            "registration_sha256": registration_sha,
            "elapsed_wall_seconds": time.perf_counter() - started,
            "selection_observer_altered_solver_input": False,
            "formal_run_authorized": False,
            "formal_protocol_freeze_authorized": (
                status == "V7_REFERENCE_REGRESSION_PASS"
            ),
            "case_closed": False,
            "project_complete": False,
            "regression_gate": gate,
            "selection_records": records,
            "result": summary,
        }
        _atomic_write(OUTPUT, _json_safe(record))
        _atomic_write(
            CHECKPOINT,
            {
                "schema_version": "case30_v7_regression_checkpoint_v1",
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
                "schema_version": "case30_v7_regression_checkpoint_v1",
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "selection_observer": recorder.checkpoint_summary(),
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        )
        raise
    finally:
        stop_event.set()
        monitor.join(timeout=5.0)


if __name__ == "__main__":
    raise SystemExit(main())
