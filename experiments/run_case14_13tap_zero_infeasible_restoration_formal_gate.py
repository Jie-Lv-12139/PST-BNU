#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from experiments.case14_ac_sensitivity_support import parallel_ac_diagnostics
from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas_v2 import (
    _production_rank_root_master_taps,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    ZERO,
    _exact_infeasible,
    _maximum_loading,
    _physical,
    _root_record,
)
from experiments.run_case14_13tap_zero_infeasible_root_placement_screen import (
    _finite_lower_bound,
    _relative_advantage,
    _strict_root,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    Case14PressureProfile,
    build_case14_study,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_formal_gate_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_restoration_formal_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Run the frozen original-AC and production order-one root "
            "admission gate on the fresh factor-only case14 restoration row."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite formal restoration gate: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FORMAL_GATE":
        raise ValueError("case14 formal restoration registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered formal restoration source drifted: "
                f"{source['path']}"
            )

    scenario_spec = registration["formal_scenario"]
    scenario = json.loads(
        (ROOT / scenario_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        scenario["status"] != "FROZEN_FACTOR_ONLY_BEFORE_FORMAL_AC"
        or scenario["factor_sha256"] != scenario_spec["factor_sha256"]
        or scenario["pst_branch_indices"]
        != registration["pst"]["branch_indices"]
        or scenario["information_firewall"]["contains_tap_truth"]
    ):
        raise ValueError("case14 formal restoration scenario identity drifted")
    factors = tuple(
        float(value) for value in scenario["bus_load_multipliers"]
    )
    profile = Case14PressureProfile(
        name=str(scenario["scenario_name"]),
        load_scale=float(scenario["load_scale"]),
        bus_load_multipliers=factors,
        source="frozen_formal_factor_only",
    )
    if profile.factor_sha256 != scenario["factor_sha256"]:
        raise ValueError("case14 formal restoration factor hash drifted")

    branches = tuple(
        int(value) for value in registration["pst"]["branch_indices"]
    )
    study = apply_bus_load_multipliers(
        build_case14_study(branches),
        factors,
    )
    started = time.perf_counter()
    floor, root_record = _root_record(study, registration)
    root_gate = registration["root_order_stage"]
    strict_root = floor is not None and _strict_root(root_record, root_gate)
    ranked_taps: tuple[tuple[int, ...], ...] = ()
    ac_rows: tuple[dict[str, object], ...] = ()
    if strict_root:
        ranked_taps = _production_rank_root_master_taps(
            study,
            floor,
            int(root_gate["ranked_tap_count"]),
        )
        solver = registration["original_ac_stage"]
        tasks = tuple(
            (
                str(scenario["scenario_name"]),
                factors,
                branches,
                tap,
                float(solver["time_limit_seconds"]),
                float(solver["relative_gap_tolerance"]),
            )
            for tap in (ZERO, *ranked_taps)
        )
        ac_rows = parallel_ac_diagnostics(
            tasks,
            min(int(args.workers), int(solver["workers"])),
        )

    by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in ac_rows
    }
    solver = registration["original_ac_stage"]
    gap_tolerance = float(solver["relative_gap_tolerance"])
    physical_ranked = tuple(
        tap
        for tap in ranked_taps
        if _physical(by_tap[tap], gap_tolerance)
    )
    far_index = int(registration["decision_gate"]["far_tap_minimum_index"])
    physical_far = tuple(
        tap
        for tap in physical_ranked
        if max(abs(value) for value in tap) >= far_index
    )
    first_physical_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked_taps)
            if tap in physical_ranked
        ),
        None,
    )
    first_physical_far_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked_taps)
            if tap in physical_far
        ),
        None,
    )
    best_far = (
        min(
            physical_far,
            key=lambda tap: float(by_tap[tap]["objective"]),
        )
        if physical_far
        else None
    )
    best_far_objective = (
        None if best_far is None else float(by_tap[best_far]["objective"])
    )
    best_far_loading = (
        _maximum_loading(study.network, by_tap[best_far])
        if best_far is not None
        else None
    )
    zero_row = by_tap.get(ZERO)
    zero_feasible = (
        zero_row is not None and _physical(zero_row, gap_tolerance)
    )
    zero_exact_infeasible = (
        zero_row is not None and _exact_infeasible(zero_row)
    )
    zero_advantage = _relative_advantage(
        (
            float(zero_row["objective"])
            if zero_feasible and zero_row is not None
            else None
        ),
        best_far_objective,
    )
    zero_lower_bound = (
        _finite_lower_bound(zero_row) if zero_row is not None else None
    )
    conservative_zero_margin = (
        float(zero_lower_bound) - float(best_far_objective)
        if zero_lower_bound is not None and best_far_objective is not None
        else None
    )
    decision = registration["decision_gate"]
    zero_feasible_value_mode = (
        zero_feasible
        and zero_advantage is not None
        and zero_advantage >= float(decision["minimum_far_over_zero_advantage"])
        and conservative_zero_margin is not None
        and conservative_zero_margin > 0.0
    )
    zero_infeasible_restoration_mode = (
        zero_exact_infeasible and best_far is not None
    )
    claim_mode = (
        "ZERO_FEASIBLE_VALUE"
        if zero_feasible_value_mode
        else (
            "ZERO_INFEASIBLE_FEASIBILITY_RESTORATION"
            if zero_infeasible_restoration_mode
            else "NONE"
        )
    )
    unresolved = tuple(
        row
        for row in ac_rows
        if not _physical(row, gap_tolerance) and not _exact_infeasible(row)
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    checks = {
        "strict_root": strict_root,
        "root_rank_count_exact": (
            len(ranked_taps) == int(root_gate["ranked_tap_count"])
        ),
        "zero_resolved_as_feasible_or_exact_infeasible": (
            zero_feasible or zero_exact_infeasible
        ),
        "admissible_claim_mode": claim_mode != "NONE",
        "first_physical_rank_within_limit": (
            first_physical_rank is not None
            and first_physical_rank
            <= int(decision["maximum_first_physical_rank"])
        ),
        "first_physical_far_rank_within_limit": (
            first_physical_far_rank is not None
            and first_physical_far_rank
            <= int(decision["maximum_first_physical_far_rank"])
        ),
        "physical_ranked_breadth": (
            len(physical_ranked)
            >= int(decision["minimum_physical_ranked_taps"])
        ),
        "physical_far_breadth": (
            len(physical_far)
            >= int(decision["minimum_physical_far_taps"])
        ),
        "far_loading_material": (
            best_far_loading is not None
            and best_far_loading
            >= float(decision["minimum_far_loading_ratio"])
        ),
        "all_original_ac_outcomes_resolved": len(unresolved) == 0,
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": registration["pst"]["direct_tap_cost"] == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_restoration_formal_gate_v1"
        ),
        "status": (
            "PASS_FORMAL_RESTORATION_GATE"
            if passed
            else "PARTIAL_FORMAL_RESTORATION_GATE_NO_GO"
        ),
        "decision": (
            "GO_PREREGISTER_DETERMINISTIC_M"
            if passed
            else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "formal_scenario": scenario_spec,
        "pst": registration["pst"],
        "root": root_record,
        "root_ranked_taps": [list(tap) for tap in ranked_taps],
        "original_ac_rows": list(ac_rows),
        "physical_root_ranked_taps": [
            list(tap) for tap in physical_ranked
        ],
        "physical_far_taps": [list(tap) for tap in physical_far],
        "first_physical_rank": first_physical_rank,
        "first_physical_far_rank": first_physical_far_rank,
        "best_far_tap": None if best_far is None else list(best_far),
        "best_far_objective": best_far_objective,
        "best_far_maximum_loading_ratio": best_far_loading,
        "zero_status": (
            "PHYSICAL"
            if zero_feasible
            else ("EXACT_INFEASIBLE" if zero_exact_infeasible else "UNRESOLVED")
        ),
        "claim_mode": claim_mode,
        "far_over_zero_observed_advantage": zero_advantage,
        "conservative_zero_lower_minus_far_upper": conservative_zero_margin,
        "unresolved_original_ac_count": len(unresolved),
        "worker_failure_count": worker_failures,
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "A PASS authorizes only a separately preregistered deterministic "
            "M run on the frozen factor and placement. M may receive the "
            "factor row, placement, tap domain, and unchanged settings only; "
            "it may not receive any gate tap, rank, objective, bound, state, "
            "cut, or dual row."
        ),
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, result)
    print(
        json.dumps(
            {
                "output": str(output.relative_to(ROOT)),
                "status": result["status"],
                "decision": result["decision"],
                "zero_status": result["zero_status"],
                "claim_mode": result["claim_mode"],
                "first_physical_far_rank": result["first_physical_far_rank"],
                "physical_far_count": len(physical_far),
                "best_far_tap": result["best_far_tap"],
                "checks": checks,
                "wall_seconds": result["wall_seconds"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
