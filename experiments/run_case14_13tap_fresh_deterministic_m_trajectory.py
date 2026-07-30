#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import run_case14_13tap_fresh_two_scenario_m_trajectory as base
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_fresh_deterministic_m_trajectory_preregistration.json"
)
FULL_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_deterministic_m_trajectory_benchmark_v1.json"
)
REPORT_OUTPUT = FULL_OUTPUT.with_suffix(".md")
GATE_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _load_inputs():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DETERMINISTIC_M_TRAJECTORY":
        raise ValueError("case14 deterministic M registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 deterministic M source drifted: {source['path']}"
            )

    inputs = registration["input_firewall"]
    go_path = ROOT / inputs["go_gate_path"]
    scenario_path = ROOT / inputs["scenario_artifact_path"]
    if (
        _sha256(go_path) != inputs["go_gate_sha256"]
        or _sha256(scenario_path) != inputs["scenario_artifact_sha256"]
    ):
        raise ValueError("case14 deterministic M input hash drifted")
    gate = json.loads(go_path.read_text(encoding="utf-8"))
    if (
        gate["authorization"] != "GO_M_PREREGISTRATION"
        or gate["information_release"] != "BOOLEAN_GO_AND_HASHES_ONLY"
    ):
        raise ValueError("case14 deterministic M is not authorized")
    artifact = json.loads(scenario_path.read_text(encoding="utf-8"))
    if artifact["information_firewall"] != {
        "contains_ac_state": False,
        "contains_master_bound": False,
        "contains_only_case_identity_and_load_factors": True,
        "contains_screened_objective": False,
        "contains_screened_tap_truth": False,
        "future_master_may_read": True,
    }:
        raise ValueError("case14 deterministic factor firewall drifted")

    scenario_record = registration["scenario"]
    selected_index = int(scenario_record["selected_predeclared_row_index"])
    if (
        selected_index != 1
        or artifact["scenario_names"][selected_index]
        != scenario_record["name"]
        or artifact["scenario_factor_sha256"][selected_index]
        != scenario_record["factor_sha256"]
    ):
        raise ValueError("case14 deterministic selected row drifted")

    branches = tuple(int(value) for value in artifact["pst_branch_indices"])
    study = build_case14_study(branches)
    network = registration["network"]
    if (
        study.network.source_sha256 != network["sha256"]
        or non_load_case_fingerprint(study.network)
        != network["non_load_fingerprint"]
        or study.selector_layout.block_sizes != (13, 13, 13, 13)
        or study.tap_vector_count != 28561
        or study.tap_cost((0, 0, 0, 0)) != 0.0
        or any(
            device.branch_index not in frozenset(case14_cycle_branches())
            for device in study.pst_devices
        )
    ):
        raise ValueError("case14 deterministic study identity drifted")

    scenarios = build_load_scenario_set_from_bus_factors(
        study,
        role="INTEGRATION",
        scenario_names=(scenario_record["name"],),
        bus_load_multiplier_rows=(
            artifact["bus_load_multiplier_rows"][selected_index],
        ),
        nominal_probabilities=(1.0,),
        generator_name="case14_predeclared_fresh_draw_deterministic_v1",
        generator_configuration={
            "source_scenario_artifact_sha256": (
                inputs["scenario_artifact_sha256"]
            ),
            "selected_predeclared_row_index": selected_index,
            "selection_frozen_before_original_ac": "true",
            "power_factor_rule": (
                "same_bus_multiplier_for_active_and_reactive_demand"
            ),
            "non_load_case_data": "unchanged",
        },
    )
    if (
        scenarios.scenarios[0].factor_sha256
        != scenario_record["deterministic_factor_sha256"]
    ):
        raise ValueError("case14 deterministic scenario hash drifted")
    return registration, study, scenarios, gate


def main() -> int:
    if FULL_OUTPUT.exists() or REPORT_OUTPUT.exists() or GATE_OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case14 deterministic M artifacts"
        )
    registration, study, scenarios, gate = _load_inputs()
    base.PREREGISTRATION = PREREGISTRATION
    result = base._run(registration, study, scenarios, gate)
    FULL_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    FULL_OUTPUT.write_text(result.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )

    if len(result.rows) != 1 or result.rows[0].method != "M":
        raise ValueError("case14 deterministic trajectory requires one M row")
    row = result.rows[0]
    cuts = row.cuts_by_family_dict
    thresholds = registration["decision_thresholds"]
    tap = tuple(row.tap_vector)
    finite_interval = (
        math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.lower_bound <= row.upper_bound
        and math.isfinite(row.gap_percent)
    )
    checks = {
        "case_and_domain_identity": (
            result.case == "pglib_opf_case14_ieee"
            and result.pst_count == 4
            and all(
                domain == tuple(range(-6, 7))
                for domain in result.tap_domains
            )
            and result.pst_on_cycle
        ),
        "zero_direct_tap_cost": result.direct_tap_cost == 0.0,
        "factorized_selector": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 52
            and row.cartesian_tap_vector_count == 28561
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
        "finite_ordered_interval": finite_interval,
        "trajectory_gap": (
            finite_interval
            and row.gap_percent
            <= float(thresholds["maximum_gap_percent"])
        ),
        "far_selected_tap": (
            bool(tap)
            and max(abs(value) for value in tap)
            >= int(thresholds["minimum_absolute_tap_index"])
        ),
        "strict_luo": row.strict_luo_status == "PASS",
        "integrated_kocuk_luo": (
            row.integrated_kocuk_luo_status == "PASS"
        ),
        "complete_cglp_created": cuts.get("cglp", 0) >= 1,
        "complete_dual_frontier": (
            row.dual_backed_leaves + row.certified_infeasible_leaves > 0
            and row.missing_dual_leaves == 0
        ),
        "original_ac_physical": (
            math.isfinite(row.ac_balance_residual)
            and row.ac_balance_residual <= 1e-6
            and math.isfinite(row.max_limit_violation)
            and row.max_limit_violation <= 1e-6
        ),
        "no_worker_failure": (
            row.scenario_parallel_worker_failure_count == 0
        ),
        "nonenumerative_access": (
            row.full_oracle_and_reference_tap_fraction
            <= float(thresholds["maximum_combined_access_fraction"])
        ),
        "persistent_master": row.master_model_build_count <= 1,
    }
    passed = all(checks.values())
    gate_record = {
        "schema_version": (
            "case14_13tap_fresh_deterministic_m_trajectory_gate_v1"
        ),
        "status": "PARTIAL_TRAINING_CAUSAL_ABLATION_NOT_CLOSURE",
        "screen_result": (
            "GO_FORMAL_DETERMINISTIC_M_PREREGISTRATION"
            if passed
            else "NO_GO"
        ),
        "checks": checks,
        "trajectory_summary": {
            "row_status": row.status,
            "tap_vector": list(tap),
            "lower_bound": row.lower_bound,
            "upper_bound": row.upper_bound,
            "gap_percent": row.gap_percent,
            "strict_luo_status": row.strict_luo_status,
            "integrated_kocuk_luo_status": (
                row.integrated_kocuk_luo_status
            ),
            "termination_reason": row.termination_reason,
            "wall_seconds": row.wall_seconds,
            "master_iterations": row.master_iterations,
            "scenario_oracle_calls": row.scenario_oracle_calls,
            "unique_tap_vectors_evaluated": (
                row.unique_tap_vectors_evaluated
            ),
            "combined_tap_access": (
                row.full_oracle_and_reference_distinct_taps
            ),
            "combined_tap_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
            "dual_backed_leaves": row.dual_backed_leaves,
            "certified_infeasible_leaves": (
                row.certified_infeasible_leaves
            ),
            "missing_dual_leaves": row.missing_dual_leaves,
            "cuts_by_family": cuts,
            "ac_balance_residual": row.ac_balance_residual,
            "max_limit_violation": row.max_limit_violation,
            "master_model_build_count": row.master_model_build_count,
        },
        "full_benchmark_path": str(FULL_OUTPUT.relative_to(ROOT)),
        "full_benchmark_sha256": _sha256(FULL_OUTPUT),
        "report_path": str(REPORT_OUTPUT.relative_to(ROOT)),
        "report_sha256": _sha256(REPORT_OUTPUT),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "input_firewall": registration["input_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    _write_json(GATE_OUTPUT, gate_record)
    print(
        json.dumps(
            {
                "gate_output": str(GATE_OUTPUT.relative_to(ROOT)),
                "screen_result": gate_record["screen_result"],
                "checks": checks,
                "trajectory_summary": gate_record["trajectory_summary"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
