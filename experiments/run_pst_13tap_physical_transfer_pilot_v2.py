#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import statistics
from dataclasses import asdict

from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.matpower_luo_support import network_independent_cost_floor
from pst_decomp.pst_13tap_physical import ROOT, load_physical_go_gate
from pst_decomp.pst_13tap_physical_v2 import (
    build_physical_closure_v2_bundle,
)


OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_transfer_pilot_v2.json"
)
GO_GATE = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_transfer_pilot_v2_go_gate.json"
)
TRANSFER_SOURCE_PREFIX = "luo_bnu_cglp_m_partition_"


def _transfer_lift_rows(study, cuts, targets, touched):
    floor = network_independent_cost_floor(study)
    transfer = tuple(
        cut for cut in cuts if cut.source.startswith(TRANSFER_SOURCE_PREFIX)
    )
    base = tuple(
        cut for cut in cuts if not cut.source.startswith(TRANSFER_SOURCE_PREFIX)
    )
    rows = []
    for target in targets:
        tap = study.validate_tap_vector(target)
        selector = study.selector_layout.encode(tap)
        base_value = max(
            (cut.value(selector) for cut in base),
            default=floor,
        )
        full_value = max(
            base_value,
            max(
                (cut.value(selector) for cut in transfer),
                default=floor,
            ),
        )
        rows.append({
            "tap_vector": list(tap),
            "touched": tap in touched,
            "base_master_value": float(base_value),
            "full_transfer_value": float(full_value),
            "transfer_lift": float(max(0.0, full_value - base_value)),
        })
    return rows


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _render(record):
    metrics = record["transfer_metrics"]
    result = record["solver_result"]
    lines = [
        "# PST 13-Position Physical Transfer Pilot V2",
        "",
        f"Status: `{record['status']}`",
        f"Authorization: `{record['authorization']}`",
        f"Solver termination: `{result['termination_reason']}`",
        f"Strict Luo: `{result['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{result['integrated_kocuk_luo_status']}`",
        f"Pilot interval: `[{result['lower_bound']}, {result['upper_bound']}]`",
        f"Pilot gap: `{result['relative_gap_percent']}%`",
        f"Evaluated taps: `{result['evaluated_tap_vectors']}`",
        f"Reference taps: `{result['partition_reference_tap_vectors']}`",
        f"Combined touches: `{result['combined_distinct_taps']}/169`",
        f"Fractional/baseline/Pareto rows: `{result['fractional_rows']}` / "
        f"`{result['baseline_rows']}` / `{result['pareto_rows']}`",
        f"Unvisited target count: `{metrics['unvisited_target_count']}`",
        f"Positive lift fraction: `{metrics['positive_lift_fraction']}`",
        f"Median unvisited lift: `{metrics['median_unvisited_lift']}`",
        f"Maximum unvisited lift: `{metrics['maximum_unvisited_lift']}`",
        "",
        "## Gate Checks",
        "",
    ]
    lines.extend(
        f"- {name}: `{passed}`"
        for name, passed in sorted(record["checks"].items())
    )
    lines.extend([
        "",
        "This pilot is a bounded transfer-activation gate. It is not physical",
        "closure and it does not authorize B2 or final benefit claims.",
    ])
    return "\n".join(lines) + "\n"


def main() -> int:
    if OUTPUT.exists() or GO_GATE.exists():
        raise FileExistsError("refusing to overwrite physical transfer pilot V2")
    bundle = build_physical_closure_v2_bundle()
    physical = bundle.physical
    original_gate, original_gate_path, original_gate_sha256 = (
        load_physical_go_gate(physical)
    )
    config = bundle.registration["transfer_activation_pilot"]
    theory = bundle.registration["theory_correction"]
    radius = float(
        physical.registration["scenarios"]["ambiguity_set"]["radius"]
    )
    result = solve_matpower_luo_decomposition(
        physical.study,
        method="M",
        load_scenario_set=physical.scenarios,
        total_variation_radius=radius,
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        max_iterations=int(config["max_iterations"]),
        max_wall_seconds=float(config["max_wall_seconds"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        scenario_parallel_workers=int(config["scenario_parallel_workers"]),
        scenario_parallel_backend="spawn_process",
        ac_solver_threads_per_worker=int(config["ac_solver_threads_per_worker"]),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            theory["perspective_obbt_wall_fraction"]
        ),
        spatial_continuation_wall_fraction=0.25,
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode=str(theory["partition_transfer_mode"]),
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            theory["leaf_parametric_wall_fraction"]
        ),
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        perspective_anchor_interaction_order=int(
            theory["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            theory["fractional_reanchor_interaction_order"]
        ),
        require_branching_certificate=bool(
            config["require_branching_certificate"]
        ),
    )
    touched = frozenset(
        result.evaluated_tap_vectors + result.partition_reference_tap_vectors
    )
    target_rows = _transfer_lift_rows(
        physical.study,
        result.cuts,
        config["target_taps"],
        touched,
    )
    unvisited_lifts = tuple(
        row["transfer_lift"] for row in target_rows if not row["touched"]
    )
    positive_count = sum(value > 1e-6 for value in unvisited_lifts)
    positive_fraction = (
        positive_count / len(unvisited_lifts) if unvisited_lifts else 0.0
    )
    median_lift = statistics.median(unvisited_lifts) if unvisited_lifts else 0.0
    maximum_lift = max(unvisited_lifts, default=0.0)
    development = bundle.registration["development_evidence"]
    gates = config["go_gates"]
    checks = {
        "strict_luo_pass": result.strict_luo_status
        == gates["strict_luo_status"],
        "integrated_kocuk_luo_pass": result.integrated_kocuk_luo_status
        == gates["integrated_kocuk_luo_status"],
        "partition_reference_failures_zero": (
            result.partition_reference_failure_count
            == gates["partition_reference_failures"]
        ),
        "partition_selection_failures_zero": (
            result.partition_reference_selection_failure_count
            == gates["partition_reference_selection_failures"]
        ),
        "partition_selection_fallbacks_zero": (
            result.partition_reference_selection_fallback_count
            == gates["partition_reference_selection_fallbacks"]
        ),
        "leaf_solver_failures_zero": result.leaf_parametric_solver_failure_count
        == gates["leaf_parametric_solver_failures"],
        "leaf_certificate_failures_zero": (
            result.leaf_parametric_certificate_failure_count
            == gates["leaf_parametric_certificate_failures"]
        ),
        "leaf_time_limits_zero": result.leaf_parametric_time_limit_count
        == gates["leaf_parametric_time_limits"],
        "worker_failures_zero": result.scenario_parallel_worker_failure_count
        == gates["scenario_worker_failures"],
        "fractional_family_exact": (
            result.partition_fractional_reanchor_master_cut_count
            == gates["fractional_reanchor_master_cuts_exact"]
        ),
        "baseline_family_present": result.partition_baseline_master_cut_count
        >= gates["partition_baseline_master_cuts_minimum"],
        "pareto_family_present": result.partition_pareto_master_cut_count
        >= gates["partition_pareto_master_cuts_minimum"],
        "combined_access_bounded": (
            result.full_oracle_and_reference_distinct_tap_count
            <= gates["combined_distinct_taps_maximum"]
        ),
        "pilot_gap_bounded": result.relative_gap
        <= gates["pilot_relative_gap_maximum"],
        "pilot_lb_reaches_v1_fraction": result.lower_bound
        >= (
            gates["pilot_lower_bound_fraction_of_v1_minimum"]
            * development["lower_bound"]
        ),
        "unvisited_target_count_sufficient": len(unvisited_lifts)
        >= gates["unvisited_target_count_minimum"],
        "positive_transfer_coverage": positive_fraction
        >= gates["positive_transfer_lift_fraction_minimum"],
        "median_transfer_lift": median_lift
        >= gates["median_positive_transfer_lift_minimum"],
        "maximum_transfer_lift": maximum_lift
        >= gates["maximum_transfer_lift_minimum"],
        "no_cartesian_materialization": (
            not result.active_path_materialized_tap_vectors
        ),
        "no_exhaustive_truth": not result.active_path_uses_exhaustive_truth,
    }
    authorization = "GO" if all(checks.values()) else "NO_GO"
    record = {
        "schema_version": "pst_13tap_physical_transfer_pilot_v2",
        "status": (
            "PASS_TRANSFER_ACTIVATION_PILOT"
            if authorization == "GO"
            else "PARTIAL_TRANSFER_ACTIVATION_PILOT"
        ),
        "authorization": authorization,
        "claim_scope": "BOUNDED_TRANSFER_ACTIVATION_ONLY",
        "preregistration_path": str(
            bundle.registration_path.relative_to(ROOT)
        ),
        "preregistration_sha256": bundle.registration_sha256,
        "base_physical_preregistration_sha256": (
            physical.registration_sha256
        ),
        "original_physical_go_gate_path": str(
            original_gate_path.relative_to(ROOT)
        ),
        "original_physical_go_gate_sha256": original_gate_sha256,
        "original_physical_go_authorization": original_gate["authorization"],
        "input_firewall": {
            "prescreen_artifact_opened": False,
            "comparator_artifact_opened": False,
            "exhaustive_truth_opened": False,
            "v1_development_evidence_opened": True,
            "v1_information_used": "frozen_aggregate_failure_metrics_only",
        },
        "solver_configuration": {
            **{
                key: value
                for key, value in config.items()
                if key not in {"target_taps", "go_gates"}
            },
            **theory,
        },
        "solver_result": {
            "status": result.status,
            "termination_reason": result.termination_reason,
            "strict_luo_status": result.strict_luo_status,
            "integrated_kocuk_luo_status": (
                result.integrated_kocuk_luo_status
            ),
            "best_tap_vector": (
                list(result.best_tap_vector)
                if result.best_tap_vector is not None else None
            ),
            "lower_bound": _finite_or_none(result.lower_bound),
            "upper_bound": _finite_or_none(result.upper_bound),
            "relative_gap": _finite_or_none(result.relative_gap),
            "relative_gap_percent": _finite_or_none(100.0 * result.relative_gap),
            "iterations": [asdict(row) for row in result.iterations],
            "evaluated_tap_vectors": [
                list(tap) for tap in result.evaluated_tap_vectors
            ],
            "partition_reference_tap_vectors": [
                list(tap) for tap in result.partition_reference_tap_vectors
            ],
            "combined_distinct_taps": (
                result.full_oracle_and_reference_distinct_tap_count
            ),
            "fractional_rows": (
                result.partition_fractional_reanchor_master_cut_count
            ),
            "baseline_rows": result.partition_baseline_master_cut_count,
            "pareto_rows": result.partition_pareto_master_cut_count,
            "partition_reference_failures": (
                result.partition_reference_failure_count
            ),
            "partition_selection_failures": (
                result.partition_reference_selection_failure_count
            ),
            "partition_selection_fallbacks": (
                result.partition_reference_selection_fallback_count
            ),
            "partition_failure_reasons": list(
                result.partition_reference_failure_reasons
            ),
            "leaf_solver_failures": (
                result.leaf_parametric_solver_failure_count
            ),
            "leaf_certificate_failures": (
                result.leaf_parametric_certificate_failure_count
            ),
            "leaf_time_limits": result.leaf_parametric_time_limit_count,
            "worker_failures": result.scenario_parallel_worker_failure_count,
            "wall_seconds": result.wall_seconds,
            "active_path_materialized_tap_vectors": (
                result.active_path_materialized_tap_vectors
            ),
            "active_path_uses_exhaustive_truth": (
                result.active_path_uses_exhaustive_truth
            ),
        },
        "transfer_metrics": {
            "target_count": len(target_rows),
            "unvisited_target_count": len(unvisited_lifts),
            "positive_unvisited_count": positive_count,
            "positive_lift_fraction": positive_fraction,
            "median_unvisited_lift": median_lift,
            "maximum_unvisited_lift": maximum_lift,
            "target_rows": target_rows,
        },
        "checks": checks,
    }
    record = _json_safe(record)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    raw = (
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")
    OUTPUT.write_bytes(raw)
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    artifact_sha256 = hashlib.sha256(raw).hexdigest()
    gate = {
        "schema_version": "pst_13tap_physical_transfer_go_gate_v2",
        "authorization": authorization,
        "preregistration_sha256": bundle.registration_sha256,
        "base_physical_preregistration_sha256": (
            physical.registration_sha256
        ),
        "scenario_set_fingerprint": physical.scenarios.fingerprint,
        "pilot_artifact_sha256": artifact_sha256,
    }
    GO_GATE.write_text(
        json.dumps(gate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "gate": str(GO_GATE.relative_to(ROOT)),
        "authorization": authorization,
        "checks": checks,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if authorization == "GO" else 2


if __name__ == "__main__":
    raise SystemExit(main())
