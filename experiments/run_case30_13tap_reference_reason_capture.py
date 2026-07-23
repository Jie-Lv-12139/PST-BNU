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
from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_reference_reason_capture_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_reference_reason_capture_v1.json"
)
CHECKPOINT = (
    ROOT
    / "results/experiments/case30_13tap_reference_reason_capture_v1.checkpoint.json"
)


def _load_registration() -> tuple[dict, str, dict, dict]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_REASON_CAPTURE":
        raise ValueError("reference reason-capture protocol is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("reference reason-capture runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"reason-capture input drifted: {item['path']}")
    formal, formal_sha, amendment, amendment_sha = _load_formal_registration()
    if formal_sha != registration["formal_source"]["preregistration_sha256"]:
        raise ValueError("reason-capture FORMAL preregistration drifted")
    if amendment_sha != registration["formal_source"]["amendment_sha256"]:
        raise ValueError("reason-capture FORMAL amendment drifted")
    return registration, registration_sha, formal, amendment


def _monitor(stop_event: threading.Event, interval_seconds: float) -> None:
    while not stop_event.is_set():
        frame = _find_luo_frame()
        if frame is None:
            record = {
                "schema_version": "case30_reference_reason_checkpoint_v1",
                "status": "WAITING_FOR_LUO_FRAME",
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        else:
            locals_snapshot = dict(frame.f_locals)
            record = _checkpoint_from_luo_locals(locals_snapshot)
            record["schema_version"] = "case30_reference_reason_checkpoint_v1"
            for name in (
                "partition_reference_failure_reasons",
                "partition_reference_selection_failure_reasons",
                "partition_reference_selection_fallback_reasons",
            ):
                record[name] = list(locals_snapshot.get(name, ()))
        _atomic_write(CHECKPOINT, record)
        stop_event.wait(interval_seconds)


def _capture_status(summary: dict, required_rounds: int) -> str:
    if (
        summary["partition_reference_round_count"] != required_rounds
        or summary["missing_dual_leaf_count"] != 0
        or summary["missing_dual_row_count"] != 0
    ):
        return "CAPTURE_INCOMPLETE"
    if (
        summary["partition_reference_failure_count"] == 0
        and summary["partition_reference_selection_failure_count"] == 0
        and summary["partition_reference_selection_fallback_count"] == 0
    ):
        return "CAPTURED_CLEAN_REQUIRED_REFERENCE_ROUNDS"
    if (
        len(summary["partition_reference_failure_reasons"])
        == summary["partition_reference_failure_count"]
        and len(summary["partition_reference_selection_failure_reasons"])
        == summary["partition_reference_selection_failure_count"]
        and len(summary["partition_reference_selection_fallback_reasons"])
        == summary["partition_reference_selection_fallback_count"]
    ):
        return "CAPTURED_COMPLETE_REFERENCE_FAILURE_REASONS"
    return "CAPTURE_INCOMPLETE"


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite reference reason capture")
    registration, registration_sha, formal, amendment = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / formal["base_physical_protocol"]["path"]
    )
    study, scenario_set, _ = _scenario_set(
        physical,
        formal,
        amendment,
    )
    config = registration["solver_configuration"]
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(stop_event, float(config["checkpoint_interval_seconds"])),
        daemon=True,
    )
    started = time.perf_counter()
    monitor.start()
    try:
        result = solve_matpower_luo_decomposition(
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
        summary = _summary(result)
        status = _capture_status(
            summary,
            int(registration["success_gate"]["required_reference_rounds"]),
        )
        record = {
            "schema_version": "case30_13tap_reference_reason_capture_v1",
            "status": status,
            "claim_scope": "DEVELOPMENT_REASON_CAPTURE_ONLY",
            "registration_sha256": registration_sha,
            "elapsed_wall_seconds": time.perf_counter() - started,
            "v5_authorized": False,
            "algorithm_change_authorized": False,
            "result": summary,
        }
        _atomic_write(OUTPUT, _json_safe(record))
        _atomic_write(
            CHECKPOINT,
            {
                "schema_version": "case30_reference_reason_checkpoint_v1",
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
                "schema_version": "case30_reference_reason_checkpoint_v1",
                "status": "FAILED",
                "error_type": type(exc).__name__,
                "error": str(exc),
                "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            },
        )
        raise
    finally:
        stop_event.set()
        monitor.join(timeout=5.0)


if __name__ == "__main__":
    raise SystemExit(main())
