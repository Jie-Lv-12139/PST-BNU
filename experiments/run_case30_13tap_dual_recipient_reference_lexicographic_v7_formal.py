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

import experiments.run_case30_13tap_reference_lexicographic_v7_formal as shared


ROOT = shared.ROOT
PAIR = (0, 5)
REGISTRATION = (
    ROOT
    / "experiments/"
    "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_"
    "preregistration.json"
)
RELEASE_GATE = (
    ROOT
    / "results/experiments/"
    "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_"
    "release_gate.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_v1.json"
)
CHECKPOINT = OUTPUT.with_suffix(".checkpoint.json")
TRAJECTORY = OUTPUT.with_suffix(".trajectory.csv")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("dual-recipient V7 FORMAL protocol is not frozen")
    registration_sha = hashlib.sha256(raw).hexdigest()
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("dual-recipient V7 FORMAL runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                "dual-recipient V7 FORMAL input drifted: "
                f"{item['path']}"
            )

    release_raw = RELEASE_GATE.read_bytes()
    release = json.loads(release_raw.decode("utf-8"))
    release_sha = hashlib.sha256(release_raw).hexdigest()
    expected = registration["information_firewall"][
        "boolean_release_gate"
    ]
    if release_sha != expected["sha256"]:
        raise ValueError("dual-recipient Boolean release gate drifted")
    if release["status"] != "BACKUP_FORMAL_PROTOCOL_FREEZE_AUTHORIZED":
        raise ValueError("dual-recipient Boolean gate is not PASS")
    if not release["authority"][
        "backup_formal_protocol_freeze_authorized"
    ]:
        raise ValueError("dual-recipient protocol freeze not authorized")
    if release["authority"]["unfrozen_backup_formal_run_authorized"]:
        raise ValueError("dual-recipient Boolean authority is malformed")
    if release["information_firewall"][
        "gate_contains_taps_bounds_gaps_cuts_or_solver_state"
    ]:
        raise ValueError("dual-recipient Boolean gate leaks optimizer state")
    if release["information_firewall"][
        "gate_contains_train_objectives_or_ac_states"
    ]:
        raise ValueError("dual-recipient Boolean gate leaks TRAIN state")
    return registration, registration_sha


def _formal_scenario_set(physical, registration):
    config = registration["formal_source"]
    factors = tuple(
        float(value) for value in config["bus_load_multipliers"]
    )
    study = shared._build_study(physical.study.network, PAIR)
    scenario_set = shared.build_load_scenario_set_from_bus_factors(
        study,
        role=config["optimizer_role_encoding"],
        scenario_names=(config["scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name=config["generator_name"],
        generator_configuration={
            "source_train_factor_sha256": (
                config["source_train_factor_sha256"]
            ),
            "shrink_weight": float(config["shrink_weight"]),
            "recipient_bus_ids": config["recipient_bus_ids"],
            "recipient_weights": config["recipient_weights"],
            "formal_total_load_share": float(
                config["formal_total_load_share"]
            ),
            "formal_shift_mw": float(config["formal_shift_mw"]),
            "selection_scope": config["selection_scope"],
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != config["factor_sha256"]:
        raise ValueError("dual-recipient V7 FORMAL factor drifted")
    if scenario_set.fingerprint != config[
        "optimizer_scenario_set_fingerprint"
    ]:
        raise ValueError(
            "dual-recipient V7 FORMAL optimizer scenario set drifted"
        )
    return study, scenario_set, factors


def _checkpoint_from_frame() -> dict:
    record = shared._checkpoint_from_frame()
    record["schema_version"] = (
        "case30_dual_recipient_v7_formal_checkpoint_v1"
    )
    return record


def _monitor(
    stop_event: threading.Event,
    interval_seconds: float,
) -> None:
    while not stop_event.is_set():
        shared._atomic_write(CHECKPOINT, _checkpoint_from_frame())
        stop_event.wait(interval_seconds)


def _render(record: dict) -> str:
    summary = record.get("m_result")
    if summary is None:
        return "\n".join((
            "# Case30 Dual-Recipient V7 FORMAL",
            "",
            f"Status: `{record['status']}`",
            "",
            "No complete M result was returned; this is not closure.",
            "",
        ))
    return "\n".join((
        "# Case30 Dual-Recipient V7 FORMAL",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{summary['best_tap_vector']}`",
        (
            "LB/UB: "
            f"`[{summary['lower_bound']}, {summary['upper_bound']}]`"
        ),
        f"Gap: `{100.0 * summary['relative_gap']}%`",
        f"Strict Luo: `{summary['strict_luo_status']}`",
        (
            "Integrated Kocuk-Luo: "
            f"`{summary['integrated_kocuk_luo_status']}`"
        ),
        (
            "Final spatial certificate: "
            f"`{summary['branching_certificate_status']}`"
        ),
        (
            "Scientific gate: "
            f"`{record['scientific_gate']['status']}`"
        ),
        "",
        "Only every registered gate passing permits a FORMAL closure claim.",
        "",
    ))


def _last_checkpoint_or_waiting() -> dict:
    if CHECKPOINT.exists():
        try:
            return json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return {
        "schema_version": (
            "case30_dual_recipient_v7_formal_checkpoint_v1"
        ),
        "status": "NO_COMPLETED_CHECKPOINT_AVAILABLE",
    }


def _configure_shared_outputs() -> None:
    shared.REGISTRATION = REGISTRATION
    shared.RELEASE_GATE = RELEASE_GATE
    shared.OUTPUT = OUTPUT
    shared.CHECKPOINT = CHECKPOINT
    shared.TRAJECTORY = TRAJECTORY
    shared.PAIR = PAIR
    shared._render = _render


def main() -> int:
    _configure_shared_outputs()
    if OUTPUT.exists() or TRAJECTORY.exists():
        raise FileExistsError(
            "refusing to overwrite dual-recipient V7 FORMAL artifacts"
        )
    registration, registration_sha = _load_registration()
    physical = shared.build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    study, scenario_set, factors = _formal_scenario_set(
        physical,
        registration,
    )

    started = time.perf_counter()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        args=(
            stop_event,
            float(registration["checkpoint"]["interval_seconds"]),
        ),
        daemon=True,
        name="case30-dual-recipient-v7-formal-monitor",
    )
    monitor.start()
    try:
        result = shared._run_m(study, scenario_set, registration)
    except KeyboardInterrupt:
        stop_event.set()
        monitor.join(timeout=5.0)
        terminal = _last_checkpoint_or_waiting()
        terminal.update({
            "status": (
                "DUAL_RECIPIENT_FORMAL_INTERRUPTED_PARTIAL_NO_GO"
            ),
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": time.perf_counter() - started,
        })
        shared._atomic_write(CHECKPOINT, terminal)
        record = {
            "schema_version": (
                "case30_13tap_dual_recipient_reference_lexicographic_"
                "v7_formal_v1"
            ),
            "status": (
                "DUAL_RECIPIENT_FORMAL_INTERRUPTED_PARTIAL_NO_GO"
            ),
            "claim_scope": "FIREWALLED_BACKUP_FORMAL_TEST",
            "preregistration_sha256": registration_sha,
            "m_result": None,
            "scientific_gate": {
                "status": "PARTIAL_NO_GO",
                "gates": {},
            },
            "checkpoint": {
                "path": str(CHECKPOINT.relative_to(ROOT)),
                "sha256": _sha256(CHECKPOINT),
            },
            "information_firewall": registration[
                "information_firewall"
            ],
            "wall_seconds": time.perf_counter() - started,
            "case_closed": False,
            "project_complete": False,
        }
        shared._write_final_output(record)
        return 130
    except BaseException as exc:
        stop_event.set()
        monitor.join(timeout=5.0)
        shared._atomic_write(CHECKPOINT, {
            "schema_version": (
                "case30_dual_recipient_v7_formal_checkpoint_v1"
            ),
            "status": "PROCESS_EXITED_BEFORE_M_RESULT",
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__,
            "error": str(exc),
            "elapsed_seconds": time.perf_counter() - started,
        })
        raise
    stop_event.set()
    monitor.join(timeout=5.0)

    summary = shared._result_summary(result)
    shared._write_trajectory(result)
    shared._atomic_write(CHECKPOINT, {
        "schema_version": (
            "case30_dual_recipient_v7_formal_checkpoint_v1"
        ),
        "status": "M_RETURNED_ZERO_AC_AUDIT_PENDING",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_result": summary,
        "trajectory_sha256": _sha256(TRAJECTORY),
    })
    zero_ac = shared._ac_audit(
        factors,
        (0, 0),
        registration,
        "dual_recipient_v7_formal_zero",
    )
    shared._atomic_write(CHECKPOINT, {
        "schema_version": (
            "case30_dual_recipient_v7_formal_checkpoint_v1"
        ),
        "status": "M_RETURNED_SELECTED_AC_AUDIT_PENDING",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_result": summary,
        "zero_tap_original_ac": zero_ac,
        "trajectory_sha256": _sha256(TRAJECTORY),
    })
    if summary["best_tap_vector"] is None:
        selected_ac = {
            "label": "dual_recipient_v7_formal_selected",
            "tap_vector": None,
            "solver_status": "NOT_RUN_NO_INCUMBENT",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    else:
        selected_ac = shared._ac_audit(
            factors,
            summary["best_tap_vector"],
            registration,
            "dual_recipient_v7_formal_selected",
        )
    scientific_gate = shared._scientific_gate(
        summary,
        zero_ac,
        selected_ac,
        registration,
    )
    passed = scientific_gate["status"] == "PASS"
    shared._atomic_write(CHECKPOINT, {
        "schema_version": (
            "case30_dual_recipient_v7_formal_checkpoint_v1"
        ),
        "status": (
            "DUAL_RECIPIENT_FORMAL_PASS"
            if passed
            else "DUAL_RECIPIENT_FORMAL_PARTIAL_NO_GO"
        ),
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": time.perf_counter() - started,
        "m_result": summary,
        "original_ac": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_gate": scientific_gate,
        "trajectory_sha256": _sha256(TRAJECTORY),
    })
    record = {
        "schema_version": (
            "case30_13tap_dual_recipient_reference_lexicographic_"
            "v7_formal_v1"
        ),
        "status": (
            "DUAL_RECIPIENT_FORMAL_M_CLOSURE_PASS"
            if passed
            else "PARTIAL_DUAL_RECIPIENT_FORMAL_M_NO_GO"
        ),
        "claim_scope": "FIREWALLED_BACKUP_FORMAL_TEST",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "formal_source_provenance": registration[
            "formal_source_provenance"
        ],
        "boolean_release_gate": {
            "path": str(RELEASE_GATE.relative_to(ROOT)),
            "sha256": _sha256(RELEASE_GATE),
        },
        "formal_factor": registration["formal_source"],
        "optimizer_scenario_set_fingerprint": scenario_set.fingerprint,
        "m_result": summary,
        "post_m_original_ac_audit": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_gate": scientific_gate,
        "trajectory": {
            "path": str(TRAJECTORY.relative_to(ROOT)),
            "sha256": _sha256(TRAJECTORY),
        },
        "checkpoint": {
            "path": str(CHECKPOINT.relative_to(ROOT)),
            "sha256": _sha256(CHECKPOINT),
            "scope": (
                "read-only progress snapshot; not resumable solver state"
            ),
        },
        "information_firewall": registration[
            "information_firewall"
        ],
        "wall_seconds": time.perf_counter() - started,
        "case_closed": passed,
        "project_complete": False,
    }
    shared._write_final_output(record)
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "checkpoint": str(CHECKPOINT.relative_to(ROOT)),
        "trajectory": str(TRAJECTORY.relative_to(ROOT)),
        "status": record["status"],
        "tap_vector": summary["best_tap_vector"],
        "gap_percent": 100.0 * summary["relative_gap"],
        "strict_luo_status": summary["strict_luo_status"],
        "integrated_kocuk_luo_status": (
            summary["integrated_kocuk_luo_status"]
        ),
        "branching_certificate_status": (
            summary["branching_certificate_status"]
        ),
        "missing_dual_leaf_count": summary[
            "missing_dual_leaf_count"
        ],
        "missing_dual_row_count": summary["missing_dual_row_count"],
        "combined_access_fraction": (
            summary["full_oracle_and_reference_tap_fraction"]
        ),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
