#!/usr/bin/env python3
"""Additive remaining-space continuation for the two open large Table-V cases.

This continuation fixes two search-control issues diagnosed from the immutable v5
artifacts: a certified lower bound for a superset remains valid after another
configuration is excluded, and the relaxation's incumbent selector is the direct
argmin configuration to partition before factorized continuous-root roundings.
"""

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
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments/jabr_nesta_remaining_space_v5d_preregistration.json"
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"
CASES = {
    "case29_edin": {
        "key": "nesta_case29_edin",
        "parent": "results/experiments/jabr_nesta_table_v_case29_edin_method_m_v5.json",
    },
    "case39_epri": {
        "key": "nesta_case39_epri",
        "parent": "results/experiments/jabr_nesta_table_v_case39_epri_method_m_v5.json",
    },
}
AC_FEASIBLE = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}
AC_BOUND = AC_FEASIBLE | {
    "TIME_LIMIT_NO_SOLUTION",
    "BOUND_TARGET_REACHED_NO_SOLUTION",
}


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


def _ac_feasible(record: dict) -> bool:
    return bool(
        record.get("status") in AC_FEASIBLE
        and isinstance(record.get("objective"), (int, float))
        and math.isfinite(float(record["objective"]))
        and float(record.get("max_power_balance_residual_mva", float("inf"))) <= 1e-6
        and float(record.get("max_limit_violation", float("inf"))) <= 1e-6
    )


def _ac_bound(record: dict | None) -> float:
    if not record or record.get("status") not in AC_BOUND:
        return float("-inf")
    value = record.get("lower_bound")
    if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return float("-inf")
    return float(value) - _safety(float(value))


def _fixed_root(network, controls, tap: tuple[int, ...], budget: float):
    configuration = configuration_from_selector_tap(tap, network, controls)
    study = build_zero_pst_study(apply_jabr_configuration(network, controls, configuration))
    result = solve_matpower_fixed_tap_root_certificate(
        study,
        (0,),
        use_kocuk_callback_policy=True,
        max_wall_seconds=budget,
        thermal_limit_model="active_power",
        solver_name="CLARABEL",
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=1,
    )
    row = {
        "status": result.status,
        "solver_status": result.solver_status,
        "certified_lower_bound": result.lower_bound,
        "maximum_constraint_violation": result.root_node.max_constraint_violation,
        "lower_bound_source": result.root_node.lower_bound_source,
        "lower_bound_safety_margin": result.root_node.lower_bound_safety_margin,
        "cycle_sdp_cut_count": result.cycle_sdp_cut_count,
        "obbt_problem_count": result.obbt_problem_count,
        "wall_seconds": result.wall_seconds,
    }
    bound = (
        float(result.lower_bound)
        if result.root_node.max_constraint_violation <= 1e-5
        and math.isfinite(float(result.lower_bound))
        else float("-inf")
    )
    return configuration, row, bound


def _partition_floor(partitions: list[dict]) -> float:
    return min((float(row["certified_lower_bound"]) for row in partitions), default=float("inf"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, choices=tuple(CASES))
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite formal v5d evidence")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    expected = registration["frozen_sources"]
    for relative, digest in expected.items():
        if _sha256(ROOT / relative) != digest:
            raise ValueError(f"frozen v5d source drifted: {relative}")

    case = CASES[args.case]
    parent_path = ROOT / case["parent"]
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    if _sha256(parent_path) != registration["parents"][args.case]:
        raise ValueError("v5 parent drifted")
    network, controls = load_jabr_inputs(
        ROOT / f"data/nesta/v0.7.0/{case['key']}.m",
        CONTROLS,
        MANIFEST,
        case_key=case["key"],
    )
    selector_study = build_jabr_selector_study(network, controls)
    rule = registration["cases"][args.case]
    budget = registration["budgets"]
    tolerance = float(registration["closure_tolerance_relative"])
    started = time.perf_counter()

    incumbent = parent["incumbent"]
    upper = float(parent["upper_bound"])
    partitions = list(parent["retained_partitions"])
    excluded = [tuple(int(value) for value in row["selector_tap"]) for row in partitions]
    inherited_remaining = float(parent["remaining_space_certified_lower_bound"])
    visits: list[dict] = []
    termination = "MAXIMUM_NEW_PARTITIONS"

    for iteration in range(int(rule["maximum_new_partitions"]) + 1):
        root, cuts = solve_jabr_joint_root_cycle_sdp_loop(
            network,
            controls,
            time_limit_seconds=float(budget["joint_root_seconds"]),
            max_cut_rounds=8,
            cut_tolerance=1e-7,
            excluded_selector_taps=excluded,
        )
        ranked = rank_jabr_joint_selector_taps(
            selector_study,
            root.selector_values,
            excluded_selector_taps=excluded,
            maximum_candidates=16,
        ) if root.selector_values else ()
        master = solve_jabr_joint_misocp(
            network,
            controls,
            time_limit_seconds=float(budget["misocp_seconds"]),
            relative_gap_tolerance=1e-5,
            threads=1,
            excluded_selector_taps=excluded,
            cycle_sdp_cuts=cuts,
            mip_focus="bound",
            initial_selector_tap=ranked[0] if ranked else None,
        )
        fresh_remaining = max(
            float(root.certified_lower_bound),
            float(master.certified_best_bound),
        )
        if not math.isfinite(fresh_remaining):
            raise RuntimeError("no certified remaining-space lower bound")
        # The new domain is a subset of the previous remaining domain.  Both
        # lower bounds therefore remain valid; keep their maximum.
        inherited_remaining = max(inherited_remaining, fresh_remaining)
        global_lower = min(_partition_floor(partitions), inherited_remaining)
        visit = {
            "iteration": iteration,
            "joint_root": asdict(root),
            "root_cycle_sdp_cut_count": len(cuts),
            "ranked_root_candidates": ranked,
            "misocp": asdict(master),
            "fresh_remaining_space_bound": fresh_remaining,
            "inherited_remaining_space_bound": inherited_remaining,
            "global_lower_bound_before_partition": global_lower,
        }
        if _gap(upper, global_lower) <= tolerance:
            termination = "PASS_GLOBAL_GAP_TOLERANCE"
            visits.append(visit)
            break
        if iteration >= int(rule["maximum_new_partitions"]):
            visits.append(visit)
            break

        master_tap = (
            tuple(master.selected_selector_tap)
            if master.primal_numerically_valid and master.selected_selector_tap
            else None
        )
        if master_tap is not None and master_tap not in excluded:
            candidate = master_tap
            source = "misocp_relaxation_argmin"
        else:
            candidate = next((tap for tap in ranked if tap not in excluded), None)
            source = "continuous_root_factorized_best_first"
        if candidate is None:
            termination = "PARTIAL_NO_NEW_INTEGER_CANDIDATE"
            visits.append(visit)
            break

        configuration, fixed, fixed_bound = _fixed_root(
            network,
            controls,
            candidate,
            float(budget["fixed_root_seconds"]),
        )
        ac_record = None
        partition_bound = fixed_bound
        partition_source = "scaled_fixed_kocuk_audited_dual"
        # A partition whose relaxation already cannot improve the incumbent
        # needs no nonconvex AC solve.  This is a proof-based skip, not screening
        # with hidden truth.
        if fixed_bound < upper:
            _, ac = solve_jabr_configuration_original_ac(
                network,
                controls,
                configuration,
                time_limit_seconds=float(budget["original_ac_seconds"]),
                relative_gap_tolerance=1e-8,
                threads=1,
                model_variant=JABR_ACTIVE_FLOW_VARIANT,
            )
            ac_record = asdict(ac)
            audited = _ac_bound(ac_record)
            if audited > partition_bound:
                partition_bound = audited
                partition_source = "independent_original_ac_global_bound"
            if _ac_feasible(ac_record) and float(ac_record["objective"]) < upper:
                upper = float(ac_record["objective"])
                incumbent = {
                    "selector_tap": candidate,
                    "configuration": configuration_record(configuration),
                    "original_ac": ac_record,
                    "source": source,
                }
        partitions.append({
            "selector_tap": candidate,
            "certified_lower_bound": partition_bound,
            "source": partition_source,
            "scaled_fixed_root": fixed,
            "original_ac": ac_record,
            "origin": source,
            "ac_skip_reason": (
                "FIXED_RELAXATION_BOUND_DOMINATES_INCUMBENT"
                if ac_record is None else None
            ),
        })
        excluded.append(candidate)
        visit.update({
            "selected_candidate": candidate,
            "candidate_source": source,
            "candidate_configuration": configuration_record(configuration),
            "scaled_fixed_root": fixed,
            "original_ac": ac_record,
            "retained_partition_bound": partition_bound,
            "retained_partition_bound_source": partition_source,
        })
        visits.append(visit)

    global_lower = min(_partition_floor(partitions), inherited_remaining)
    relative_gap = _gap(upper, global_lower)
    certificate = (
        "PASS_GLOBAL_GAP_TOLERANCE"
        if relative_gap <= tolerance else "PARTIAL_OPEN_INTERVAL"
    )
    if certificate.startswith("PASS"):
        termination = certificate
    record = {
        "schema_version": "jabr_nesta_remaining_space_v5d_v1",
        "status": (
            "PASS_REMAINING_SPACE_CONTINUATION"
            if certificate.startswith("PASS") else "PARTIAL_REMAINING_SPACE_CONTINUATION"
        ),
        "case": args.case,
        "case_key": case["key"],
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "certificate_status": certificate,
        "termination_reason": termination,
        "upper_bound": upper,
        "global_lower_bound": global_lower,
        "relative_gap": relative_gap,
        "incumbent": incumbent,
        "retained_partitions": partitions,
        "remaining_space_certified_lower_bound": inherited_remaining,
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
            f"# {args.case} remaining-space continuation v5d",
            "",
            f"Status: **{record['status']}**",
            f"Certificate: {certificate}",
            f"AC upper bound: {upper}",
            f"Certified lower bound: {global_lower}",
            f"Relative gap: {100.0 * relative_gap}%",
            f"Retained partitions: {len(partitions)}",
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
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if certificate.startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
