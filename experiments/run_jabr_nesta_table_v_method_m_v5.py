#!/usr/bin/env python3
"""Continue one open Jabr Table-V Method-M certificate under frozen v5 rules."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import time
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_joint_root import (
    rank_jabr_joint_selector_taps,
    solve_jabr_joint_misocp,
    solve_jabr_joint_root_cycle_sdp_loop,
)
from pst_decomp.jabr_public_case import (
    JABR_ACTIVE_FLOW_VARIANT,
    apply_jabr_configuration,
    build_jabr_selector_study,
    build_zero_pst_study,
    configuration_from_selector_tap,
    configuration_record,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)
from pst_decomp.matpower_spatial_bnb import (
    solve_matpower_fixed_tap_root_certificate,
    solve_matpower_fixed_tap_spatial_bnb,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments/jabr_nesta_table_v_method_m_v5_certificate_continuation_preregistration.json"
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"
CASE_FILES = {
    "case5_pjm": "nesta_case5_pjm",
    "case29_edin": "nesta_case29_edin",
    "case30_fsr": "nesta_case30_fsr",
    "case39_epri": "nesta_case39_epri",
}
AC_FEASIBLE_STATUSES = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}
GLOBAL_AC_BOUND_STATUSES = AC_FEASIBLE_STATUSES | {
    "TIME_LIMIT_NO_SOLUTION",
    "BOUND_TARGET_REACHED_NO_SOLUTION",
}


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, choices=tuple(CASE_FILES))
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _gap(upper: float, lower: float) -> float:
    if not (math.isfinite(upper) and math.isfinite(lower)):
        return float("inf")
    return max(0.0, upper - lower) / max(abs(upper), 1.0)


def _safety(value: float) -> float:
    return 1e-6 + 1e-7 * max(1.0, abs(float(value)))


def _ac_feasible(record: dict | None) -> bool:
    return bool(
        record
        and record.get("status") in AC_FEASIBLE_STATUSES
        and isinstance(record.get("objective"), (int, float))
        and math.isfinite(float(record["objective"]))
        and float(record.get("max_power_balance_residual_mva", float("inf"))) <= 1e-6
        and float(record.get("max_limit_violation", float("inf"))) <= 1e-6
    )


def _audited_ac_lower_bound(record: dict | None) -> float:
    if not record or record.get("status") not in GLOBAL_AC_BOUND_STATUSES:
        return float("-inf")
    value = record.get("lower_bound")
    if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return float("-inf")
    return float(value) - _safety(float(value))


def _fixed_root_record(network, controls, tap: tuple[int, ...], budget: float) -> tuple[dict, object]:
    configuration = configuration_from_selector_tap(tap, network, controls)
    study = build_zero_pst_study(
        apply_jabr_configuration(network, controls, configuration)
    )
    root = solve_matpower_fixed_tap_root_certificate(
        study,
        (0,),
        use_kocuk_callback_policy=True,
        max_wall_seconds=budget,
        thermal_limit_model="active_power",
        solver_name="CLARABEL",
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=1,
    )
    return {
        "status": root.status,
        "solver_status": root.solver_status,
        "certified_lower_bound": root.lower_bound,
        "maximum_constraint_violation": root.root_node.max_constraint_violation,
        "lower_bound_source": root.root_node.lower_bound_source,
        "lower_bound_safety_margin": root.root_node.lower_bound_safety_margin,
        "dual_objective_gap": root.root_node.dual_objective_gap,
        "cycle_sdp_cut_count": root.cycle_sdp_cut_count,
        "obbt_problem_count": root.obbt_problem_count,
        "wall_seconds": root.wall_seconds,
    }, study


def _spatial_record(study, max_nodes: int, budget: float) -> dict:
    result = solve_matpower_fixed_tap_spatial_bnb(
        study,
        (0,),
        relative_gap_tolerance=1e-5,
        angle_tolerance=0.0,
        max_nodes=max_nodes,
        min_solved_nodes=1,
        use_kocuk_callback_policy=True,
        ac_time_limit_seconds=min(300.0, budget),
        solver_name="CLARABEL",
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=1,
        max_wall_seconds=budget,
        thermal_limit_model="active_power",
    )
    return {
        "status": result.status,
        "upper_bound": result.upper_bound,
        "certified_lower_bound": result.lower_bound,
        "relative_gap": result.relative_gap,
        "solved_nodes": result.solved_nodes,
        "leaf_count": len(result.leaves),
        "coverage": asdict(result.coverage),
        "missing_dual_leaf_count": result.missing_dual_leaf_count,
        "maximum_leaf_constraint_violation": max(
            (leaf.node.max_constraint_violation for leaf in result.leaves),
            default=float("inf"),
        ),
        "wall_seconds": result.wall_seconds,
    }


def _partition_bound(case: str, visit: dict, root: dict) -> tuple[float, str]:
    ac_bound = _audited_ac_lower_bound(visit.get("original_ac"))
    root_bound = (
        float(root["certified_lower_bound"])
        if root.get("maximum_constraint_violation", float("inf")) <= 1e-5
        and isinstance(root.get("certified_lower_bound"), (int, float))
        else float("-inf")
    )
    if case == "case5_pjm" and math.isfinite(ac_bound):
        return ac_bound, "independent_original_ac_global_bound"
    if root_bound >= ac_bound:
        return root_bound, "scaled_fixed_kocuk_audited_dual"
    return ac_bound, "independent_original_ac_global_bound"


def main() -> int:
    args = _args()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite formal v5 evidence")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    manifest = ROOT / registration["source_manifest"]["path"]
    if _sha256(manifest) != registration["source_manifest"]["sha256"]:
        raise ValueError("v5 source manifest drifted")
    for source in json.loads(manifest.read_text(encoding="utf-8"))["files"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"v5 source drifted: {source['path']}")
    parent_path = ROOT / registration["frozen_parent_results"][args.case]
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    parent_method = parent["method_m"]
    key = CASE_FILES[args.case]
    network, controls = load_jabr_inputs(
        ROOT / f"data/nesta/v0.7.0/{key}.m",
        CONTROLS,
        MANIFEST,
        case_key=key,
    )
    selector_study = build_jabr_selector_study(network, controls)
    case_rule = registration["cases"][args.case]
    budgets = registration["budgets"]
    started = time.perf_counter()
    incumbent = parent_method.get("incumbent")
    upper = (
        float(incumbent["original_ac"]["objective"])
        if incumbent is not None else float("inf")
    )
    excluded: list[tuple[int, ...]] = []
    partitions = []
    visits = []

    for parent_visit in parent_method["visits"]:
        if not parent_visit.get("selector_tap") or parent_visit.get("original_ac") is None:
            continue
        tap = tuple(int(value) for value in parent_visit["selector_tap"])
        root_record, study = _fixed_root_record(
            network,
            controls,
            tap,
            float(budgets["fixed_root_seconds_per_configuration"]),
        )
        bound, source = _partition_bound(args.case, parent_visit, root_record)
        spatial = None
        if (
            args.case == "case30_fsr"
            and math.isfinite(upper)
            and _gap(upper, bound) > registration["algorithm"]["closure_tolerance_relative"]
        ):
            spatial = _spatial_record(
                study,
                int(case_rule["spatial_max_nodes"]),
                float(budgets["spatial_seconds_per_partition"]),
            )
            if (
                spatial["coverage"]["status"] == "PASS"
                and spatial["missing_dual_leaf_count"] == 0
                and spatial["maximum_leaf_constraint_violation"] <= 1e-5
                and spatial["certified_lower_bound"] > bound
            ):
                bound = float(spatial["certified_lower_bound"])
                source = "coverage_certified_fixed_spatial_bnb"
        partitions.append({
            "selector_tap": tap,
            "certified_lower_bound": bound,
            "source": source,
            "scaled_fixed_root": root_record,
            "spatial": spatial,
            "original_ac": parent_visit.get("original_ac"),
            "origin": "v4_revalidation",
        })
        excluded.append(tap)

    def partition_floor() -> float:
        return min(
            (float(row["certified_lower_bound"]) for row in partitions),
            default=float("inf"),
        )

    final_remaining_bound = float("-inf")
    termination = "MAXIMUM_NEW_CANDIDATES"
    tolerance = float(registration["algorithm"]["closure_tolerance_relative"])

    for iteration in range(int(case_rule["maximum_new_candidates"]) + 1):
        root, cuts = solve_jabr_joint_root_cycle_sdp_loop(
            network,
            controls,
            time_limit_seconds=float(budgets["joint_root_seconds_per_iteration"]),
            max_cut_rounds=8,
            cut_tolerance=1e-7,
            excluded_selector_taps=excluded,
        )
        ranked = rank_jabr_joint_selector_taps(
            selector_study,
            root.selector_values,
            excluded_selector_taps=excluded,
            maximum_candidates=8,
        ) if root.selector_values else ()
        master = solve_jabr_joint_misocp(
            network,
            controls,
            time_limit_seconds=float(budgets["misocp_seconds_per_iteration"]),
            relative_gap_tolerance=1e-5,
            threads=int(budgets["threads"]),
            excluded_selector_taps=excluded,
            cycle_sdp_cuts=cuts,
            mip_focus="bound" if iteration == 0 else "feasibility",
            initial_selector_tap=ranked[0] if ranked else None,
        )
        final_remaining_bound = max(
            float(root.certified_lower_bound),
            float(master.certified_best_bound),
        )
        global_lower = min(partition_floor(), final_remaining_bound)
        visit = {
            "iteration": iteration,
            "joint_root": asdict(root),
            "root_cycle_sdp_cut_count": len(cuts),
            "ranked_root_candidates": ranked,
            "misocp": asdict(master),
            "remaining_space_certified_lower_bound": final_remaining_bound,
            "global_lower_bound_before_candidate": global_lower,
        }
        if _gap(upper, global_lower) <= tolerance:
            termination = "PASS_GLOBAL_GAP_TOLERANCE"
            visits.append(visit)
            break
        if iteration >= int(case_rule["maximum_new_candidates"]):
            visits.append(visit)
            break
        candidate = next((tap for tap in ranked if tap not in excluded), None)
        candidate_source = "continuous_root_factorized_best_first"
        if candidate is None and master.selected_selector_tap:
            candidate = tuple(master.selected_selector_tap)
            candidate_source = "misocp_incumbent_fallback"
        if candidate is None:
            termination = "PARTIAL_NO_NEW_INTEGER_CANDIDATE"
            visits.append(visit)
            break
        root_record, study = _fixed_root_record(
            network,
            controls,
            candidate,
            float(budgets["fixed_root_seconds_per_configuration"]),
        )
        configuration = configuration_from_selector_tap(candidate, network, controls)
        _, ac = solve_jabr_configuration_original_ac(
            network,
            controls,
            configuration,
            time_limit_seconds=float(budgets["original_ac_seconds_per_new_configuration"]),
            relative_gap_tolerance=1e-8,
            threads=int(budgets["threads"]),
            model_variant=JABR_ACTIVE_FLOW_VARIANT,
        )
        ac_record = asdict(ac)
        if _ac_feasible(ac_record) and float(ac.objective) < upper:
            upper = float(ac.objective)
            incumbent = {
                "selector_tap": candidate,
                "configuration": configuration_record(configuration),
                "original_ac": ac_record,
                "source": candidate_source,
            }
        bound, source = _partition_bound(
            args.case,
            {"original_ac": ac_record},
            root_record,
        )
        partitions.append({
            "selector_tap": candidate,
            "certified_lower_bound": bound,
            "source": source,
            "scaled_fixed_root": root_record,
            "spatial": None,
            "original_ac": ac_record,
            "origin": candidate_source,
        })
        excluded.append(candidate)
        visit.update({
            "selected_candidate": candidate,
            "candidate_source": candidate_source,
            "candidate_configuration": configuration_record(configuration),
            "scaled_fixed_root": root_record,
            "original_ac": ac_record,
            "retained_partition_bound": bound,
            "retained_partition_bound_source": source,
        })
        visits.append(visit)

    global_lower = min(partition_floor(), final_remaining_bound)
    relative_gap = _gap(upper, global_lower)
    certificate = (
        "PASS_GLOBAL_GAP_TOLERANCE"
        if relative_gap <= tolerance
        else "PARTIAL_OPEN_INTERVAL"
    )
    if certificate.startswith("PASS"):
        termination = certificate
    record = {
        "schema_version": "jabr_nesta_table_v_method_m_v5_certificate_continuation_v1",
        "status": (
            "PASS_METHOD_M_CERTIFICATE_CONTINUATION"
            if certificate.startswith("PASS")
            else "PARTIAL_METHOD_M_CERTIFICATE_CONTINUATION"
        ),
        "case": args.case,
        "case_key": key,
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "certificate_status": certificate,
        "termination_reason": termination,
        "upper_bound": upper,
        "global_lower_bound": global_lower,
        "relative_gap": relative_gap,
        "incumbent": incumbent,
        "retained_partitions": partitions,
        "remaining_space_certified_lower_bound": final_remaining_bound,
        "visits": visits,
        "visited_configuration_count": len(partitions),
        "information_firewall": {
            "jabr_result_read": False,
            "enumeration_result_read": False,
            "only_parent_method_m_and_own_solver_states_used": True,
        },
        "provenance": {
            "preregistration": {
                "path": str(REGISTRATION.relative_to(ROOT)),
                "sha256": _sha256(REGISTRATION),
            },
            "source_manifest": {
                "path": str(manifest.relative_to(ROOT)),
                "sha256": _sha256(manifest),
            },
            "parent": {
                "path": str(parent_path.relative_to(ROOT)),
                "sha256": _sha256(parent_path),
            },
        },
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(
        "\n".join((
            f"# {args.case} Method M v5 certificate continuation",
            "",
            f"Status: **{record['status']}**",
            f"Certificate: {certificate}",
            f"AC upper bound: {upper}",
            f"Certified lower bound: {global_lower}",
            f"Relative gap: {100.0 * relative_gap}%",
            f"Visited configurations: {len(partitions)}",
            f"Termination: {termination}",
            f"JSON SHA-256: {digest}",
            "",
        )),
        encoding="utf-8",
    )
    print(json.dumps({
        "case": args.case,
        "status": record["status"],
        "certificate": certificate,
        "upper_bound": upper,
        "lower_bound": global_lower,
        "gap_percent": 100.0 * relative_gap,
        "visited": len(partitions),
        "output": str(output),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
