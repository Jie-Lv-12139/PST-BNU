#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _build_study,
    _solve_ac_task,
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
    / "experiments/case30_13tap_spatial_sensitivity_m_preflight_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_spatial_sensitivity_m_preflight_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 sensitivity M preflight is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 M preflight input drifted: {item['path']}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 sensitivity M preflight runner drifted")
    source = json.loads(
        (ROOT / registration["training_factor"]["source_artifact_path"]).read_text(
            encoding="utf-8"
        )
    )
    if source["screen_result"] != "GO_M_PREFLIGHT_PREREGISTRATION":
        raise ValueError("case30 sensitivity source is not GO")
    return registration, source, hashlib.sha256(raw).hexdigest()


def _scenario_set(physical, registration, source):
    selected = source["ac_funnel"]["selected_probe"]
    if selected["recipient_bus_id"] != 2 or selected["total_load_share"] != 0.2:
        raise ValueError("case30 selected spatial pressure drifted")
    factors = tuple(selected["factor_record"]["bus_load_multipliers"])
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(registration["training_factor"]["scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_spatial_sensitivity_m_preflight_v1",
        generator_configuration={
            "source_artifact_sha256": registration["training_factor"][
                "source_artifact_sha256"
            ],
            "recipient_bus_id": 2,
            "total_load_share": 0.2,
            "shift_mw": 56.68,
            "selection_scope": "TRAIN_M_preflight_only",
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != registration["training_factor"]["factor_sha256"]:
        raise ValueError("case30 M preflight factor drifted")
    if scenario_set.fingerprint != registration["training_factor"][
        "scenario_set_fingerprint"
    ]:
        raise ValueError("case30 M preflight scenario set drifted")
    return study, scenario_set, factors


def _run_m(study, scenario_set, registration, registration_sha):
    config = registration["m_configuration"]
    return run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=False,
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
        branching_certificate_wall_fraction=0.0,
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
            "claim_scope": "TRAIN_SPATIAL_SENSITIVITY_M_PREFLIGHT_ONLY",
            "preregistration_sha256": registration_sha,
            "formal_master_reads_train_tap": "false",
            "formal_master_reads_train_bound": "false",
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
        "partition_reference_rounds": families.get("partition_reference_round", 0),
        "partition_reference_failures": families.get("partition_reference_failure", 0),
        "partition_reference_selection_failures": families.get(
            "partition_reference_selection_failure", 0
        ),
        "leaf_parametric_time_limits": families.get(
            "leaf_parametric_time_limit", 0
        ),
        "fractional_rows": families.get(
            "partition_fractional_reanchor_master", 0
        ),
        "baseline_rows": families.get("partition_baseline_master", 0),
        "pareto_rows": families.get("partition_pareto_master", 0),
        "combined_access_fraction": row.full_oracle_and_reference_tap_fraction,
        "scenario_worker_failures": row.scenario_parallel_worker_failure_count,
        "master_model_build_count": row.master_model_build_count,
        "master_logical_solve_count": row.master_logical_solve_count,
        "master_reoptimization_count": row.master_reoptimization_count,
        "perspective_obbt_workers_effective": row.perspective_obbt_workers_effective,
    }


def _formal_factor(physical, train_factors, registration):
    source = physical.scenarios.scenarios[
        int(registration["formal_holdout"]["source_profile_index"])
    ]
    weight = float(registration["formal_holdout"]["shrink_weight"])
    factors = tuple(
        float(base) + weight * (float(train) - float(base))
        for base, train in zip(source.bus_load_multipliers, train_factors)
    )
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TEST",
        scenario_names=(registration["formal_holdout"]["scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_spatial_sensitivity_formal_holdout_v1",
        generator_configuration={
            "source_train_factor_sha256": registration["training_factor"][
                "factor_sha256"
            ],
            "shrink_weight": weight,
            "recipient_bus_id": 2,
            "formal_total_load_share": 0.196,
            "formal_shift_mw": 55.5464,
            "selection_scope": "FORMAL_TEST_not_executed",
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != registration["formal_holdout"]["factor_sha256"]:
        raise ValueError("case30 formal holdout factor drifted")
    if scenario_set.fingerprint != registration["formal_holdout"][
        "scenario_set_fingerprint"
    ]:
        raise ValueError("case30 formal holdout scenario set drifted")
    return {
        "pst_branch_indices": list(PAIR),
        "scenario_name": scenario.name,
        "factor_sha256": scenario.factor_sha256,
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "bus_load_multipliers": list(scenario.bus_load_multipliers),
        "status": "FIXED_INPUT_NOT_EXECUTED",
    }


def _render(record):
    row = record["benchmark"]["rows"][0]
    return "\n".join((
        "# Case30 Spatial-Sensitivity M Preflight",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Tap: `{row['tap_vector']}`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Original AC: `{record['scientific_checks']['selected_tap_original_ac']}`",
        "",
        "This is TRAIN M preflight evidence only. It does not execute the",
        "formal holdout or claim final Kocuk-Luo closure.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 sensitivity M preflight")
    registration, source, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    study, scenario_set, factors = _scenario_set(
        physical,
        registration,
        source,
    )
    started = time.perf_counter()
    benchmark = _run_m(study, scenario_set, registration, registration_sha)
    row, = benchmark.rows
    zero_ac = _ac_audit(factors, (0, 0), registration, "post_m_zero")
    selected_ac = _ac_audit(
        factors,
        row.tap_vector,
        registration,
        "post_m_selected",
    )
    diagnostics = _diagnostics(row)
    improvement = None
    if (
        zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
    ):
        improvement = (
            float(zero_ac["objective"]) - float(selected_ac["objective"])
        ) / abs(float(zero_ac["objective"]))
    gates = registration["scientific_acceptance"]
    ac_tolerance = float(
        registration["post_m_ac_audit"]["relative_gap_tolerance"]
    )
    passed = (
        row.status == "PASS"
        and row.strict_luo_status == "PASS"
        and row.integrated_kocuk_luo_status == "PASS"
        and row.gap_percent <= 100.0 * float(
            registration["m_configuration"]["relative_gap_tolerance"]
        ) + 1e-6
        and max(abs(value) for value in row.tap_vector)
        >= int(gates["far_tap_minimum_index"])
        and diagnostics["partition_reference_rounds"]
        == int(registration["m_configuration"]["partition_reference_max_rounds"])
        and diagnostics["partition_reference_failures"] == 0
        and diagnostics["partition_reference_selection_failures"] == 0
        and diagnostics["leaf_parametric_time_limits"] == 0
        and diagnostics["fractional_rows"] > 0
        and diagnostics["scenario_worker_failures"] == 0
        and diagnostics["combined_access_fraction"]
        <= float(gates["maximum_combined_access_fraction"])
        and diagnostics["master_model_build_count"] == 1
        and diagnostics["perspective_obbt_workers_effective"]
        == int(registration["m_configuration"]["core_budget"])
        and zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
        and float(zero_ac["relative_gap"]) <= ac_tolerance * 1.01
        and float(selected_ac["relative_gap"]) <= ac_tolerance * 1.01
        and improvement is not None
        and improvement >= float(gates["minimum_relative_improvement"])
        and improvement > row.gap_percent / 100.0
    )
    formal = (
        _formal_factor(physical, factors, registration) if passed else None
    )
    record = {
        "schema_version": "case30_13tap_spatial_sensitivity_m_preflight_v1",
        "status": "TRAINING_M_PREFLIGHT_NOT_FORMAL_CLOSURE",
        "screen_result": (
            "GO_FORMAL_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_scope": "TRAIN_UNCHANGED_V4_M_PREFLIGHT_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "benchmark": benchmark.to_record(),
        "diagnostics": diagnostics,
        "post_m_ac_audit": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_checks": {
            "far_tap": (
                "PASS" if max(abs(value) for value in row.tap_vector)
                >= int(gates["far_tap_minimum_index"]) else "PARTIAL"
            ),
            "selected_tap_original_ac": selected_ac["physical_status"],
            "zero_tap_original_ac": zero_ac["physical_status"],
            "zero_to_selected_ac_improvement": improvement,
            "benefit_exceeds_certified_gap": (
                improvement is not None
                and improvement > row.gap_percent / 100.0
            ),
        },
        "selected_formal_input": formal,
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
        "screen_result": record["screen_result"],
        "tap_vector": list(row.tap_vector),
        "gap_percent": row.gap_percent,
        "strict_luo_status": row.strict_luo_status,
        "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
        "combined_access_fraction": diagnostics["combined_access_fraction"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
