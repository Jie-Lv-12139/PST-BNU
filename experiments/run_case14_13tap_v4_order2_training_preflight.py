#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


REGISTRATION = (
    ROOT / "experiments" / "case14_13tap_v4_order2_training_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_v4_order2_training_preflight.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = REGISTRATION.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("status") != "PREREGISTERED_BEFORE_ORDER2_TRAINING_PREFLIGHT":
        raise ValueError("case14 order-two training protocol is not frozen")
    for source in record["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case14 order-two source drift: {source['path']}")
    return record, hashlib.sha256(raw).hexdigest()


def _training_factors(registration: dict[str, object]) -> tuple[float, ...]:
    source = ROOT / registration["training_scenario"]["source_artifact"]
    if _sha256(source) != registration["training_scenario"]["source_sha256"]:
        raise ValueError("case14 order-two training artifact drift")
    record = json.loads(source.read_text(encoding="utf-8"))
    alpha = float(registration["training_scenario"]["alpha"])
    rows = tuple(row for row in record["rows"] if float(row["alpha"]) == alpha)
    if len(rows) != 1:
        raise ValueError("case14 order-two training alpha is not unique")
    return tuple(float(value) for value in rows[0]["bus_load_multipliers"])


def _finite(value: float) -> float | None:
    return float(value) if math.isfinite(value) else None


def _complete(row, tolerance: float) -> bool:
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        and all(item.physical_status == "PASS" for item in row.scenario_rows)
    )


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 order-two preflight")
    registration, registration_sha = _load_registration()
    study = build_case14_study(registration["pst_branch_indices"])
    factors = _training_factors(registration)
    scenario = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(registration["training_scenario"]["name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case14_order2_training_midsegment_v1",
        generator_configuration={
            "source_artifact": registration["training_scenario"]["source_artifact"],
            "alpha": registration["training_scenario"]["alpha"],
            "formal_use": False,
        },
    )
    config = registration["algorithm"]
    benchmark = run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenario,
        total_variation_radius=0.0,
        require_branching_certificate=True,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(config["oracle_ac_time_limit_seconds"]),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(config["perspective_obbt_wall_fraction"]),
        perspective_anchor_interaction_order=int(config["perspective_anchor_interaction_order"]),
        fractional_reanchor_interaction_order=int(config["fractional_reanchor_interaction_order"]),
        spatial_continuation_wall_fraction=float(config["spatial_continuation_wall_fraction"]),
        branching_certificate_wall_fraction=float(config["branching_certificate_wall_fraction"]),
        partition_reference_max_rounds=int(config["partition_reference_max_rounds"]),
        partition_transfer_mode="full",
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(config["leaf_parametric_wall_fraction"]),
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": "CASE14_ORDER2_TRAINING_ONLY_NOT_FORMAL_EVIDENCE",
            "registration_sha256": registration_sha,
            "formal_scenarios_opened": "false",
            "training_truth_injected_into_master": "false",
            "interaction_order_change": "existing_pure_pobbt_and_fractional_reanchor_only",
        },
    )
    row, = benchmark.rows
    zero = (0, 0, 0, 0)
    audit_taps = tuple(dict.fromkeys((zero, row.tap_vector)))
    audit_tolerance = float(config["ac_audit_relative_gap_tolerance"])
    audit = run_pglib_robust_ac_audit(
        scenario.studies,
        tap_vectors=audit_taps,
        scenario_names=scenario.scenario_names,
        scenario_load_multipliers=scenario.aggregate_load_multipliers,
        nominal_probabilities=(1.0,),
        total_variation_radius=0.0,
        audit_kind="TRUTH",
        ac_time_limit_seconds=float(config["ac_audit_time_limit_seconds"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=audit_tolerance,
        physical_tolerance=1e-6,
        parallel_workers=min(2, int(config["comparison_core_budget"])),
        parallel_backend="spawn_process",
        solver_threads_per_worker=1,
    )
    zero_row = next(item for item in audit.tap_rows if item.tap_vector == zero)
    selected_row = next(
        item for item in audit.tap_rows if item.tap_vector == row.tap_vector
    )
    conservative_relative_improvement = (
        (zero_row.lower_bound - selected_row.upper_bound) / zero_row.lower_bound
        if math.isfinite(zero_row.lower_bound)
        and math.isfinite(selected_row.upper_bound)
        and zero_row.lower_bound > 0.0
        else None
    )
    checks = {
        "far_tap_selection": max(abs(value) for value in row.tap_vector) >= 4,
        "conservative_improvement_at_least_5_percent": (
            conservative_relative_improvement is not None
            and conservative_relative_improvement >= 0.05
        ),
        "original_ac": all(
            _complete(item, audit_tolerance) for item in audit.tap_rows
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": row.integrated_kocuk_luo_status == "PASS",
        "gap_at_most_2_percent": row.gap_percent <= 2.0 + 1e-9,
        "factorized_nonenumeration": (
            row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
        "scenario_worker_failures_zero": row.scenario_parallel_worker_failure_count == 0,
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case14_13tap_v4_order2_training_preflight_v1",
        "status": "PASS_ORDER2_TRAINING_GO" if passed else "PARTIAL_ORDER2_TRAINING_NO_GO",
        "claim_scope": "TRAINING_ONLY_NOT_FORMAL_EVIDENCE",
        "registration_sha256": registration_sha,
        "scenario_fingerprint": scenario.fingerprint,
        "benchmark": benchmark.to_record(),
        "fresh_original_ac_audit": audit.to_record(),
        "selected_tap_vector": list(row.tap_vector),
        "conservative_relative_improvement": conservative_relative_improvement,
        "checks": checks,
        "diagnostics": {
            "lower_bound": _finite(row.lower_bound),
            "upper_bound": _finite(row.upper_bound),
            "gap_percent": _finite(row.gap_percent),
            "combined_distinct_taps": row.full_oracle_and_reference_distinct_taps,
            "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        },
        "information_firewall": {
            "formal_scenarios_opened": False,
            "formal_truth_opened": False,
            "training_target_tap_injected_into_master": False,
            "cartesian_tap_domain_materialized": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        "# Case14 Order-Two Pure-Transfer Training Preflight\n\n"
        f"Status: `{record['status']}`\n\n"
        + render_pglib_publication_benchmark_report(benchmark),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "tap_vector": list(row.tap_vector),
        "lower_bound": _finite(row.lower_bound),
        "upper_bound": _finite(row.upper_bound),
        "gap_percent": _finite(row.gap_percent),
        "conservative_relative_improvement": conservative_relative_improvement,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
