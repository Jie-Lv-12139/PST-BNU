#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from experiments.case30_b2_global_lb_gate import (
    classify_b2_threshold,
    parse_gurobi_progress,
)
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    run_pglib_publication_benchmark,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_b2_global_lb_diagnostic_"
    "preregistration.json"
)
REGISTRATION_HASH = REGISTRATION.with_suffix(".sha256")
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_b2_global_lb_"
    "diagnostic_v1.json"
)
CHECKPOINT = OUTPUT.with_suffix(".checkpoint.json")
SOLVER_LOG = OUTPUT.with_suffix(".gurobi.log")
TAPS = tuple(range(-6, 7))
STEP_DEG = 2.5


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(
            _json_safe(payload),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    actual = hashlib.sha256(raw).hexdigest()
    recorded = REGISTRATION_HASH.read_text(encoding="utf-8").split()[0]
    if actual != recorded:
        raise ValueError("case30 B2 diagnostic protocol hash mismatch")
    if registration["status"] != (
        "FROZEN_BEFORE_B2_GLOBAL_LB_DIAGNOSTIC"
    ):
        raise ValueError("case30 B2 diagnostic protocol is not frozen")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 B2 diagnostic runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 B2 frozen input drifted: {item['path']}"
            )
    return registration, actual


def _build_study(network, branches) -> MatpowerPSTCase:
    pair = tuple(int(value) for value in branches)
    if pair != (0, 5):
        raise ValueError("case30 B2 diagnostic requires PST branches (0,5)")
    cycle = frozenset(cycle_branch_indices(network))
    if any(branch not in cycle for branch in pair):
        raise ValueError("case30 B2 diagnostic PST must lie on a cycle")
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, TAPS, STEP_DEG) for branch in pair
        ),
    )
    if (
        study.tap_vector_count != 169
        or study.selector_layout.width != 26
        or study.tap_cost((0, 0)) != 0.0
    ):
        raise ValueError("case30 B2 factorized selector domain drifted")
    return study


def _build_scenario(registration):
    source_item = registration["consumed_development_factor"]
    source_path = ROOT / source_item["source_protocol_path"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    config = source["formal_source"]
    if float(config["formal_total_load_share"]) != 0.1225:
        raise ValueError("case30 B2 diagnostic may use only 12.25 percent")
    if config["factor_sha256"] != source_item["factor_sha256"]:
        raise ValueError("case30 B2 factor hash drifted")
    if (
        config["optimizer_scenario_set_fingerprint"]
        != source_item["optimizer_scenario_set_fingerprint"]
    ):
        raise ValueError("case30 B2 scenario fingerprint drifted")

    physical_item = registration["base_physical_protocol"]
    physical = build_preregistered_physical_bundle(
        ROOT / physical_item["path"]
    )
    study = _build_study(
        physical.study.network,
        source_item["pst_branch_indices"],
    )
    factors = tuple(
        float(value) for value in config["bus_load_multipliers"]
    )
    scenario_set = build_load_scenario_set_from_bus_factors(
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
    if scenario.factor_sha256 != source_item["factor_sha256"]:
        raise ValueError("case30 B2 reconstructed factor drifted")
    if scenario_set.fingerprint != source_item[
        "optimizer_scenario_set_fingerprint"
    ]:
        raise ValueError("case30 B2 reconstructed scenario set drifted")
    return study, scenario_set


def _log_progress() -> dict:
    if not SOLVER_LOG.exists():
        return {
            "incumbent": None,
            "best_bound": None,
            "gap_percent": None,
            "nodes_explored": None,
            "nodes_unexplored": None,
            "solver_seconds": None,
            "final_summary_found": False,
            "termination_marker": None,
        }
    return parse_gurobi_progress(
        SOLVER_LOG.read_text(encoding="utf-8", errors="replace")
    )


def _checkpoint_record(
    *,
    started: float,
    target: float,
    protocol_sha: str,
) -> dict:
    progress = _log_progress()
    stage = (
        "POBBT_OR_MODEL_BUILD_RUNNING"
        if not SOLVER_LOG.exists()
        else (
            "MISOCP_FINISHED_AC_RECOVERY_OR_FINALIZATION"
            if progress["final_summary_found"]
            else "MISOCP_RUNNING"
        )
    )
    return {
        "schema_version": "case30_13tap_b2_global_lb_checkpoint_v1",
        "status": "RUNNING",
        "stage": stage,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_wall_seconds": time.perf_counter() - started,
        "protocol_sha256": protocol_sha,
        "target_lower_bound": target,
        "solver_progress": progress,
        "threshold_classification": classify_b2_threshold(
            lower_bound=progress["best_bound"],
            relaxation_incumbent=progress["incumbent"],
            target=target,
        ),
        "spatial_nodes": "NOT_APPLICABLE_TO_B2",
        "certificate_status": (
            "GLOBAL_MISOCP_BOUND_PENDING"
            if not progress["final_summary_found"]
            else "GLOBAL_MISOCP_FINAL_SUMMARY_AVAILABLE"
        ),
        "cartesian_tap_vectors_materialized": False,
    }


def _monitor(
    stop_event: threading.Event,
    *,
    started: float,
    target: float,
    protocol_sha: str,
    interval_seconds: float,
) -> None:
    while not stop_event.is_set():
        _atomic_write(
            CHECKPOINT,
            _checkpoint_record(
                started=started,
                target=target,
                protocol_sha=protocol_sha,
            ),
        )
        stop_event.wait(interval_seconds)


def _result_record(
    *,
    registration: dict,
    registration_sha: str,
    study,
    scenario_set,
    benchmark,
    started: float,
    error: BaseException | None,
) -> dict:
    progress = _log_progress()
    target = float(registration["decision_threshold"]["target_lower_bound"])
    row = benchmark.rows[0] if benchmark is not None else None
    lower_bound = (
        float(row.lower_bound)
        if row is not None and math.isfinite(float(row.lower_bound))
        else progress["best_bound"]
    )
    relaxation_incumbent = progress["incumbent"]
    classification = classify_b2_threshold(
        lower_bound=lower_bound,
        relaxation_incumbent=relaxation_incumbent,
        target=target,
    )
    expected_factor = registration["consumed_development_factor"]
    missing_incumbent_after_final_bound = (
        error is not None
        and type(error).__name__ == "ValueError"
        and "no admissible incumbent" in str(error)
        and progress["final_summary_found"]
        and progress["best_bound"] is not None
    )
    identity_checks = {
        "scenario_fingerprint_matches": (
            scenario_set.fingerprint
            == expected_factor["optimizer_scenario_set_fingerprint"]
        ),
        "scenario_factor_hash_matches": (
            scenario_set.scenarios[0].factor_sha256
            == expected_factor["factor_sha256"]
        ),
        "factorized_selector_width_26": (
            study.selector_layout.width == 26
            and (
                row is None
                or (
                    row.selector_encoding
                    == "factorized_per_pst_one_hot"
                    and row.selector_binary_count == 26
                )
            )
        ),
        "cartesian_product_not_materialized": (
            study.tap_vector_count == 169
            and (
                row is None
                or (
                    not row.active_path_materialized_tap_vectors
                    and not row.active_path_uses_exhaustive_truth
                    and row.cartesian_tap_vector_count == 169
                )
            )
        ),
        "solver_final_summary_available": progress[
            "final_summary_found"
        ],
        "runtime_state_supports_bound_certificate": (
            error is None or missing_incumbent_after_final_bound
        ),
    }
    classification_is_decisive = classification != (
        "PARTIAL_B2_THRESHOLD_INTERVAL_UNRESOLVED"
    )
    status = (
        classification
        if classification_is_decisive and all(identity_checks.values())
        else "PARTIAL_B2_THRESHOLD_INTERVAL_UNRESOLVED"
    )
    return {
        "schema_version": "case30_13tap_b2_global_lb_diagnostic_v1",
        "status": status,
        "claim_scope": (
            "same-factor DEVELOPMENT B2 global relaxation diagnostic only; "
            "not S-star, FORMAL, case closure, or project completion"
        ),
        "protocol": {
            "path": str(REGISTRATION.relative_to(ROOT)),
            "sha256": registration_sha,
        },
        "information_firewall": registration["information_firewall"],
        "decision_threshold": registration["decision_threshold"],
        "solver_progress": progress,
        "b2_relaxation_interval": {
            "lower_bound": lower_bound,
            "upper_bound": relaxation_incumbent,
            "target": target,
            "classification": classification,
        },
        "benchmark": (
            benchmark.to_record() if benchmark is not None else None
        ),
        "identity_checks": identity_checks,
        "solver_log": {
            "path": str(SOLVER_LOG.relative_to(ROOT)),
            "sha256": _sha256(SOLVER_LOG) if SOLVER_LOG.exists() else None,
        },
        "runtime_error": (
            None
            if error is None
            else {
                "type": type(error).__name__,
                "message": str(error),
            }
        ),
        "bound_only_certificate": {
            "used": benchmark is None and missing_incumbent_after_final_bound,
            "ac_incumbent_available": benchmark is not None,
            "interpretation": (
                "A final Gurobi global best bound may answer the registered "
                "threshold question without a discrete incumbent or AC "
                "recovery; it is not a complete B2 comparator result."
            ),
        },
        "elapsed_wall_seconds": time.perf_counter() - started,
        "formal_case_closed": False,
        "case_complete": False,
        "project_complete": False,
    }


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_safe(item) for item in value]
    return value


def main() -> int:
    if OUTPUT.exists() or SOLVER_LOG.exists():
        raise FileExistsError(
            "refusing to overwrite case30 B2 diagnostic artifacts"
        )
    registration, registration_sha = _load_registration()
    study, scenario_set = _build_scenario(registration)
    budget = registration["solver_budget"]
    threshold = registration["decision_threshold"]
    target = float(threshold["target_lower_bound"])
    started = time.perf_counter()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        kwargs={
            "stop_event": stop_event,
            "started": started,
            "target": target,
            "protocol_sha": registration_sha,
            "interval_seconds": float(
                registration["checkpoint_interval_seconds"]
            ),
        },
        daemon=True,
        name="case30-b2-global-lb-monitor",
    )
    monitor.start()
    benchmark = None
    error: BaseException | None = None
    try:
        benchmark = run_pglib_publication_benchmark(
            study,
            methods=("B2",),
            load_scenario_set=scenario_set,
            total_variation_radius=0.0,
            direct_use_pobbt=True,
            direct_pobbt_time_limit_seconds=float(
                budget["pobbt_time_limit_seconds"]
            ),
            direct_time_limit_seconds=float(
                budget["misocp_time_limit_seconds"]
            ),
            direct_ac_time_limit_seconds=float(
                budget["ac_recovery_time_limit_seconds"]
            ),
            direct_solver_log_path=str(SOLVER_LOG),
            direct_best_bound_stop=float(
                threshold["solver_best_bound_stop"]
            ),
            direct_relative_gap_tolerance=float(
                budget["relative_gap_tolerance"]
            ),
            comparison_core_budget=int(budget["threads"]),
            require_nonzero_truth=False,
            run_configuration={
                "campaign": "DEVELOPMENT_B2_GLOBAL_LB_DIAGNOSTIC",
                "protocol_sha256": registration_sha,
                "input_scope": (
                    "protocol_source_factor_public_case_no_M_state"
                ),
                "m_result_opened": "false",
                "m_tap_cut_bound_or_state_injected": "false",
                "old_upper_bound_used_as_cutoff": "false",
                "warm_start_used": "false",
                "formal_14p70_holdout_opened": "false",
                "cartesian_tap_vectors_materialized": "false",
            },
        )
    except BaseException as exc:
        error = exc
    finally:
        stop_event.set()
        monitor.join(timeout=5.0)

    record = _result_record(
        registration=registration,
        registration_sha=registration_sha,
        study=study,
        scenario_set=scenario_set,
        benchmark=benchmark,
        started=started,
        error=error,
    )
    _atomic_write(OUTPUT, record)
    OUTPUT.with_suffix(".sha256").write_text(
        f"{_sha256(OUTPUT)}  {OUTPUT.name}\n",
        encoding="utf-8",
    )
    _atomic_write(CHECKPOINT, {
        "schema_version": "case30_13tap_b2_global_lb_checkpoint_v1",
        "status": "FINISHED",
        "output_sha256": _sha256(OUTPUT),
        "solver_log_sha256": (
            _sha256(SOLVER_LOG) if SOLVER_LOG.exists() else None
        ),
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    print(json.dumps({
        "status": record["status"],
        "interval": record["b2_relaxation_interval"],
        "elapsed_wall_seconds": record["elapsed_wall_seconds"],
        "runtime_error": record["runtime_error"],
    }, indent=2, sort_keys=True, allow_nan=False))
    if isinstance(error, KeyboardInterrupt):
        return 130
    return 0 if record["status"].startswith(("PASS_", "NO_GO_")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
