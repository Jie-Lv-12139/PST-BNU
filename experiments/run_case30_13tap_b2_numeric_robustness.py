#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from experiments.case30_b2_numeric_robustness_gate import (
    classify_numeric_robustness,
    parse_numeric_robustness,
)
from experiments.run_case30_13tap_b2_global_lb_diagnostic import (
    ROOT,
    _atomic_write,
    _build_scenario,
    _json_safe,
    _sha256,
)
from pst_decomp.pglib_publication_benchmark import (
    run_pglib_publication_benchmark,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_b2_numeric_robustness_"
    "preregistration.json"
)
REGISTRATION_HASH = REGISTRATION.with_suffix(".sha256")
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_b2_numeric_robustness_v1.json"
)
CHECKPOINT = OUTPUT.with_suffix(".checkpoint.json")
SOLVER_LOG = OUTPUT.with_suffix(".gurobi.log")


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    actual = hashlib.sha256(raw).hexdigest()
    recorded = REGISTRATION_HASH.read_text(encoding="utf-8").split()[0]
    if actual != recorded:
        raise ValueError("case30 B2 numeric protocol hash mismatch")
    if registration["status"] != (
        "FROZEN_BEFORE_B2_NUMERICAL_ROBUSTNESS_REPEAT"
    ):
        raise ValueError("case30 B2 numeric protocol is not frozen")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 B2 numeric runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 B2 numeric frozen input drifted: {item['path']}"
            )
    return registration, actual


def _log_audit() -> dict:
    if not SOLVER_LOG.exists():
        return parse_numeric_robustness("")
    return parse_numeric_robustness(
        SOLVER_LOG.read_text(encoding="utf-8", errors="replace")
    )


def _classification(
    registration: dict,
    *,
    lower_bound: float | None,
    relaxation_incumbent: float | None,
    audit: dict,
) -> str:
    numerical = registration["numerical_certificate_gate"]
    return classify_numeric_robustness(
        lower_bound=lower_bound,
        relaxation_incumbent=relaxation_incumbent,
        target=float(
            registration["decision_threshold"]["target_lower_bound"]
        ),
        final_summary_found=bool(audit["final_summary_found"]),
        fatal_numerical_markers=audit["fatal_numerical_markers"],
        maximum_logged_constraint_violation=audit[
            "maximum_logged_constraint_violation"
        ],
        maximum_allowed_constraint_violation=float(
            numerical["maximum_logged_incumbent_constraint_violation"]
        ),
    )


def _checkpoint_record(
    *,
    registration: dict,
    started: float,
    protocol_sha: str,
) -> dict:
    audit = _log_audit()
    stage = (
        "POBBT_OR_MODEL_BUILD_RUNNING"
        if not SOLVER_LOG.exists()
        else (
            "MISOCP_FINISHED_AC_RECOVERY_OR_FINALIZATION"
            if audit["final_summary_found"]
            else "MISOCP_RUNNING"
        )
    )
    return {
        "schema_version": (
            "case30_13tap_b2_numeric_robustness_checkpoint_v1"
        ),
        "status": "RUNNING",
        "stage": stage,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_wall_seconds": time.perf_counter() - started,
        "protocol_sha256": protocol_sha,
        "solver_audit": audit,
        "threshold_classification": _classification(
            registration,
            lower_bound=audit["best_bound"],
            relaxation_incumbent=audit["incumbent"],
            audit=audit,
        ),
        "certificate_status": (
            "NUMERIC_ROBUSTNESS_PENDING"
            if not audit["final_summary_found"]
            else "NUMERIC_ROBUSTNESS_FINAL_SUMMARY_AVAILABLE"
        ),
        "cartesian_tap_vectors_materialized": False,
    }


def _monitor(
    stop_event: threading.Event,
    *,
    registration: dict,
    started: float,
    protocol_sha: str,
    interval_seconds: float,
) -> None:
    while not stop_event.is_set():
        _atomic_write(
            CHECKPOINT,
            _checkpoint_record(
                registration=registration,
                started=started,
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
    audit = _log_audit()
    row = benchmark.rows[0] if benchmark is not None else None
    lower_bound = (
        float(row.lower_bound)
        if row is not None and math.isfinite(float(row.lower_bound))
        else audit["best_bound"]
    )
    relaxation_incumbent = audit["incumbent"]
    classification = _classification(
        registration,
        lower_bound=lower_bound,
        relaxation_incumbent=relaxation_incumbent,
        audit=audit,
    )
    expected_factor = registration["consumed_development_factor"]
    numerical = registration["numerical_certificate_gate"]
    violation = audit["maximum_logged_constraint_violation"]
    missing_incumbent_after_final_bound = (
        error is not None
        and type(error).__name__ == "ValueError"
        and "no admissible incumbent" in str(error)
        and audit["final_summary_found"]
        and audit["best_bound"] is not None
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
        "numeric_focus_3_logged": audit["numeric_focus"] == 3,
        "same_model_fingerprint": (
            audit["model_fingerprint"]
            == numerical["expected_model_fingerprint"]
        ),
        "solver_final_summary_available": audit[
            "final_summary_found"
        ],
        "no_fatal_numerical_marker": not audit[
            "fatal_numerical_markers"
        ],
        "incumbent_constraint_violation_within_gate": (
            violation is None
            or violation
            <= float(
                numerical[
                    "maximum_logged_incumbent_constraint_violation"
                ]
            )
        ),
        "runtime_state_supports_bound_certificate": (
            error is None or missing_incumbent_after_final_bound
        ),
    }
    decisive = classification.startswith(("PASS_", "NO_GO_"))
    status = (
        classification
        if decisive and all(identity_checks.values())
        else (
            classification
            if classification.startswith("PARTIAL_")
            else "PARTIAL_B2_NUMERICAL_ROBUSTNESS_NOT_CERTIFIED"
        )
    )
    return {
        "schema_version": "case30_13tap_b2_numeric_robustness_v1",
        "status": status,
        "claim_scope": (
            "same-factor DEVELOPMENT same-model NumericFocus=3 "
            "robustness repeat only; not S-star, FORMAL, case closure, "
            "or project completion"
        ),
        "protocol": {
            "path": str(REGISTRATION.relative_to(ROOT)),
            "sha256": registration_sha,
        },
        "information_firewall": registration["information_firewall"],
        "decision_threshold": registration["decision_threshold"],
        "numerical_certificate_gate": numerical,
        "solver_audit": audit,
        "b2_relaxation_interval": {
            "lower_bound": lower_bound,
            "upper_bound": relaxation_incumbent,
            "target": float(
                registration["decision_threshold"][
                    "target_lower_bound"
                ]
            ),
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
                "A corroborated final Gurobi global best bound may answer "
                "the registered threshold question without an incumbent; "
                "it remains distinct from a complete B2 comparator."
            ),
        },
        "elapsed_wall_seconds": time.perf_counter() - started,
        "formal_case_closed": False,
        "case_complete": False,
        "project_complete": False,
    }


def main() -> int:
    if OUTPUT.exists() or SOLVER_LOG.exists():
        raise FileExistsError(
            "refusing to overwrite case30 B2 numeric artifacts"
        )
    registration, registration_sha = _load_registration()
    study, scenario_set = _build_scenario(registration)
    budget = registration["solver_budget"]
    threshold = registration["decision_threshold"]
    started = time.perf_counter()
    stop_event = threading.Event()
    monitor = threading.Thread(
        target=_monitor,
        kwargs={
            "stop_event": stop_event,
            "registration": registration,
            "started": started,
            "protocol_sha": registration_sha,
            "interval_seconds": float(
                registration["checkpoint_interval_seconds"]
            ),
        },
        daemon=True,
        name="case30-b2-numeric-robustness-monitor",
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
            direct_numeric_focus=3,
            direct_relative_gap_tolerance=float(
                budget["relative_gap_tolerance"]
            ),
            comparison_core_budget=int(budget["threads"]),
            require_nonzero_truth=False,
            run_configuration={
                "campaign": (
                    "DEVELOPMENT_B2_NUMERICAL_ROBUSTNESS_REPEAT"
                ),
                "protocol_sha256": registration_sha,
                "input_scope": (
                    "protocol_source_factor_public_case_no_prior_result_state"
                ),
                "numeric_focus": "3",
                "prior_b2_result_opened": "false",
                "prior_b2_bound_used_as_cutoff": "false",
                "m_result_opened": "false",
                "m_tap_cut_bound_or_state_injected": "false",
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
        "schema_version": (
            "case30_13tap_b2_numeric_robustness_checkpoint_v1"
        ),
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
        "numerical_audit": {
            "maximum_logged_constraint_violation": record[
                "solver_audit"
            ]["maximum_logged_constraint_violation"],
            "fatal_numerical_markers": record["solver_audit"][
                "fatal_numerical_markers"
            ],
        },
        "elapsed_wall_seconds": record["elapsed_wall_seconds"],
        "runtime_error": record["runtime_error"],
    }, indent=2, sort_keys=True, allow_nan=False))
    if isinstance(error, KeyboardInterrupt):
        return 130
    return 0 if record["status"].startswith(("PASS_", "NO_GO_")) else 2


if __name__ == "__main__":
    raise SystemExit(main())
