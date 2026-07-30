#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
    _maximum_loading,
    _root_record,
)
from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    ZERO,
    _physical,
    _rank_root_taps,
    _sha256,
    build_bridge_study,
)
from experiments.run_pst_cycle_identifiability_audit import _cycle_projection
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_root_aligned_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_root_aligned_ac_training_v1.json"
)
PHYSICAL_TOLERANCE = 1e-6


def _factor_sha256(factors) -> str:
    raw = json.dumps(
        list(factors),
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def interpolate_factors(source, weight: float) -> tuple[float, ...]:
    source_tuple = tuple(float(value) for value in source)
    if float(weight) == 1.0:
        return source_tuple
    factors = tuple(
        1.0 + float(weight) * (value - 1.0) for value in source_tuple
    )
    if any(not math.isfinite(value) or value <= 0.0 for value in factors):
        raise ValueError("case14 root-aligned factors must remain positive")
    return factors


def _finite_or_none(value) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _solve_ac_task(task) -> dict[str, object]:
    label, factors, branches, tap, time_limit, relative_gap = task
    started = time.perf_counter()
    try:
        study = apply_bus_load_multipliers(
            build_bridge_study(tuple(branches)),
            factors,
        )
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "label": label,
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "pg_mw": [],
            "qg_mvar": [],
            "vm": [],
            "va_deg": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= PHYSICAL_TOLERANCE
        and violation <= PHYSICAL_TOLERANCE
    )
    return {
        "label": label,
        "tap_vector": list(tap),
        "solver_status": result.status,
        "physical_status": "PASS" if physical else "PARTIAL",
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "worker_error": None,
        "pg_mw": list(result.pg_mw),
        "qg_mvar": list(result.qg_mvar),
        "vm": list(result.vm),
        "va_deg": list(result.va_deg),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _parallel(tasks, workers: int) -> tuple[dict[str, object], ...]:
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, ordered))


def _strict_root(record, gate) -> bool:
    return (
        record.get("status") == "PASS"
        and record.get("anchor_count") == gate["expected_anchor_count"]
        and record.get("cut_count") == gate["expected_cut_count"]
        and record.get("selector_width") == gate["expected_selector_width"]
        and record.get("selector_block_sizes")
        == gate["expected_selector_block_sizes"]
        and float(record["max_dual_objective_gap"])
        <= float(gate["maximum_dual_objective_gap"])
    )


def _resolved(row, gap_tolerance: float) -> bool:
    return _physical(row, gap_tolerance) or _exact_infeasible(row)


def _tap_is_far_multi_active(tap, gate) -> bool:
    return (
        max(abs(int(value)) for value in tap)
        >= int(gate["far_tap_minimum_index"])
        and sum(int(value != 0) for value in tap)
        >= int(gate["minimum_active_devices"])
    )


def _operating_point(study, row) -> dict[str, object] | None:
    if row is None or row["physical_status"] != "PASS":
        return None
    active_demand = sum(bus.pd_mw for bus in study.network.buses)
    active_generation = sum(float(value) for value in row["pg_mw"])
    return {
        "objective": row["objective"],
        "lower_bound": row["lower_bound"],
        "relative_gap": row["relative_gap"],
        "active_generation_mw": active_generation,
        "active_demand_mw": active_demand,
        "active_loss_mw": active_generation - active_demand,
        "pg_mw": row["pg_mw"],
        "qg_mvar": row["qg_mvar"],
        "minimum_voltage_pu": min(float(value) for value in row["vm"]),
        "maximum_voltage_pu": max(float(value) for value in row["vm"]),
        "maximum_branch_loading_ratio": _maximum_loading(
            study.network,
            row,
        ),
    }


def _load_registered_inputs(registration):
    pressure_spec = registration["pressure_source"]
    pressure_path = ROOT / pressure_spec["path"]
    if _sha256(pressure_path) != pressure_spec["sha256"]:
        raise ValueError("case14 root-aligned pressure source drifted")
    pressure = json.loads(pressure_path.read_text(encoding="utf-8"))
    profile = pressure["selected_candidate"]["profile"]
    if (
        pressure["screen_result"] != "POSITIVE_CANDIDATE"
        or profile["factor_sha256"] != pressure_spec["factor_sha256"]
    ):
        raise ValueError("case14 root-aligned source profile drifted")

    placement_spec = registration["placement_source"]
    placement_path = ROOT / placement_spec["path"]
    if _sha256(placement_path) != placement_spec["sha256"]:
        raise ValueError("case14 root-aligned placement source drifted")
    placement = json.loads(placement_path.read_text(encoding="utf-8"))
    matching = tuple(
        row
        for row in placement["placement_records"]
        if row["pst_branch_indices"] == placement_spec["pst_branch_indices"]
    )
    if (
        len(matching) != 1
        or len(matching[0]["physical_root_ranked_taps"])
        != placement_spec["physical_root_ranked_count"]
        or len(matching[0]["physical_multi_active_far_taps"])
        != placement_spec["physical_multi_active_far_count"]
    ):
        raise ValueError("case14 root-aligned placement evidence drifted")
    return tuple(profile["bus_load_multipliers"])


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Strict order-one root and original-AC alignment gate for the "
            "full-rank case14 three-PST realistic-range design."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case14 root-aligned result: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ROOT_ALIGNED_AC_GATE":
        raise ValueError("case14 root-aligned registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 root-aligned source drifted: {source['path']}"
            )

    source_factors = _load_registered_inputs(registration)
    branches = tuple(registration["pst"]["branch_indices"])
    base_study = build_bridge_study(branches)
    projection = _cycle_projection(base_study.network, branches)
    singular = np.linalg.svd(projection, compute_uv=False)
    positive = tuple(float(value) for value in singular if value > 1e-9)
    rank = int(np.linalg.matrix_rank(projection, tol=1e-9))
    sigma = min(positive, default=0.0)
    if (
        rank != int(registration["pst"]["cycle_projection_rank"])
        or abs(
            sigma
            - float(
                registration["pst"][
                    "cycle_projection_minimum_singular_value"
                ]
            )
        )
        > 1e-12
    ):
        raise ValueError("case14 root-aligned placement topology drifted")

    root_gate = registration["root_order_stage"]
    ac_gate = registration["original_ac_stage"]
    decision = registration["decision_gate"]
    started = time.perf_counter()
    working = []
    tasks = []
    for index, profile in enumerate(
        registration["profile_continuation"]["profiles"],
        start=1,
    ):
        weight = float(profile["weight"])
        factors = interpolate_factors(source_factors, weight)
        if _factor_sha256(factors) != profile["factor_sha256"]:
            raise ValueError(
                f"case14 root-aligned factor drifted at weight {weight}"
            )
        study = apply_bus_load_multipliers(base_study, factors)
        floor, root = _root_record(study, registration)
        strict = floor is not None and _strict_root(root, root_gate)
        ranked = (
            _rank_root_taps(
                study,
                floor,
                int(root_gate["ranked_tap_count_per_strict_profile"]),
            )
            if strict
            else ()
        )
        label = f"case14_pst3_root_aligned_{index:02d}"
        for tap in (ZERO, *ranked):
            tasks.append((
                label,
                factors,
                branches,
                tap,
                float(ac_gate["time_limit_seconds"]),
                float(ac_gate["relative_gap_tolerance"]),
            ))
        working.append({
            "label": label,
            "profile": profile,
            "factors": factors,
            "study": study,
            "floor": floor,
            "root": root,
            "strict": strict,
            "ranked": ranked,
        })

    if len(working) > int(root_gate["maximum_root_count"]):
        raise ValueError("case14 root-aligned root budget drifted")
    if len(tasks) > int(ac_gate["maximum_total_calls"]):
        raise ValueError("case14 root-aligned AC budget drifted")
    ac_rows = _parallel(
        tuple(tasks),
        min(int(args.workers), int(ac_gate["workers"])),
    )
    by_label_tap = {
        (
            str(row["label"]),
            tuple(int(value) for value in row["tap_vector"]),
        ): row
        for row in ac_rows
    }

    gap_tolerance = float(ac_gate["relative_gap_tolerance"])
    candidate_records = []
    for item in working:
        label = item["label"]
        ranked = item["ranked"]
        zero = by_label_tap.get((label, ZERO))
        ranked_rows = tuple(
            by_label_tap[(label, tap)] for tap in ranked
        )
        physical_ranked = tuple(
            tap
            for tap, row in zip(ranked, ranked_rows)
            if _physical(row, gap_tolerance)
        )
        physical_far = tuple(
            tap
            for tap in physical_ranked
            if _tap_is_far_multi_active(tap, decision)
        )
        zero_physical = (
            zero is not None and _physical(zero, gap_tolerance)
        )
        zero_infeasible = (
            zero is not None and _exact_infeasible(zero)
        )
        best_far = min(
            physical_far,
            key=lambda tap: float(
                by_label_tap[(label, tap)]["objective"]
            ),
            default=None,
        )
        best_far_row = (
            None
            if best_far is None
            else by_label_tap[(label, best_far)]
        )
        benefit = (
            None
            if not zero_physical or best_far_row is None
            else (
                float(zero["objective"])
                - float(best_far_row["objective"])
            )
            / abs(float(zero["objective"]))
        )
        root_gap = (
            None
            if item["floor"] is None or best_far_row is None
            else max(
                0.0,
                (
                    float(best_far_row["objective"])
                    - float(item["floor"].floor_value)
                )
                / abs(float(best_far_row["objective"])),
            )
        )
        best_loading = (
            None
            if best_far_row is None
            else _maximum_loading(
                item["study"].network,
                best_far_row,
            )
        )
        first_physical_rank = next(
            (
                index
                for index, tap in enumerate(ranked, start=1)
                if tap in physical_ranked
            ),
            None,
        )
        unresolved = tuple(
            row
            for row in ((zero,) if zero is not None else ())
            + ranked_rows
            if not _resolved(row, gap_tolerance)
        )
        mode_pass = (
            (
                zero_physical
                and benefit is not None
                and benefit
                >= float(decision["minimum_zero_feasible_benefit"])
            )
            or (
                zero_infeasible
                and best_far is not None
                and bool(decision["allow_exact_zero_infeasible_restoration"])
            )
        )
        checks = {
            "strict_root": item["strict"],
            "zero_resolved": zero_physical or zero_infeasible,
            "all_ac_outcomes_resolved": len(unresolved) == 0,
            "physical_root_ranked_breadth": (
                len(physical_ranked)
                >= int(decision["minimum_physical_root_ranked_taps"])
            ),
            "physical_far_multi_active_breadth": (
                len(physical_far)
                >= int(decision["minimum_physical_far_multi_active_taps"])
            ),
            "early_physical_anchor": (
                first_physical_rank is not None
                and first_physical_rank
                <= int(decision["maximum_first_physical_rank"])
            ),
            "economic_or_restoration_signal": mode_pass,
            "material_loading": (
                best_loading is not None
                and best_loading
                >= float(decision["minimum_loading_ratio"])
            ),
            "root_floor_not_catastrophic": (
                root_gap is not None
                and root_gap
                <= float(decision["maximum_root_relative_gap"])
            ),
            "zero_direct_tap_cost": (
                item["study"].tap_cost(ZERO) == 0.0
            ),
            "cartesian_domain_not_materialized": True,
        }
        candidate_records.append({
            "profile_id": item["profile"]["profile_id"],
            "weight": item["profile"]["weight"],
            "factor_sha256": item["profile"]["factor_sha256"],
            "bus_load_multipliers": list(item["factors"]),
            "root": item["root"],
            "root_ranked_taps": [list(tap) for tap in ranked],
            "original_ac_rows": [zero, *ranked_rows] if zero else [],
            "zero_physical": zero_physical,
            "zero_exact_infeasible": zero_infeasible,
            "physical_root_ranked_taps": [
                list(tap) for tap in physical_ranked
            ],
            "physical_far_multi_active_taps": [
                list(tap) for tap in physical_far
            ],
            "first_physical_root_rank": first_physical_rank,
            "best_far_tap": (
                None if best_far is None else list(best_far)
            ),
            "best_far_benefit_over_zero": benefit,
            "best_far_root_relative_gap": root_gap,
            "best_far_maximum_loading_ratio": best_loading,
            "zero_operating_point": _operating_point(
                item["study"],
                zero if zero_physical else None,
            ),
            "best_far_operating_point": _operating_point(
                item["study"],
                best_far_row,
            ),
            "unresolved_taps": [
                row["tap_vector"] for row in unresolved
            ],
            "checks": checks,
            "candidate_pass": all(checks.values()),
        })

    passing = tuple(
        row for row in candidate_records if row["candidate_pass"]
    )
    selected = min(
        passing,
        key=lambda row: (
            0 if row["zero_exact_infeasible"] else 1,
            -float(row["best_far_benefit_over_zero"] or 0.0),
            float(row["best_far_root_relative_gap"]),
            int(row["first_physical_root_rank"]),
            -len(row["physical_root_ranked_taps"]),
            float(row["weight"]),
        ),
        default=None,
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    screen_result = (
        "GO_INDEPENDENT_FORMAL_FACTOR_PREREGISTRATION"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    result = {
        "schema_version": (
            "case14_pst3_13tap_root_aligned_ac_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": screen_result,
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "research_question": registration["research_question"],
        "scientific_rationale": registration["scientific_rationale"],
        "physical_scope": registration["physical_scope"],
        "pressure_source": registration["pressure_source"],
        "placement_source": registration["placement_source"],
        "pst": registration["pst"],
        "profile_continuation": registration["profile_continuation"],
        "candidate_records": candidate_records,
        "selected_training_candidate": (
            None
            if selected is None
            else {
                "profile_id": selected["profile_id"],
                "weight": selected["weight"],
                "factor_sha256": selected["factor_sha256"],
                "bus_load_multipliers": selected[
                    "bus_load_multipliers"
                ],
                "diagnostic_best_far_tap": selected["best_far_tap"],
                "diagnostic_best_far_tap_role": (
                    "TRAINING_ONLY_FORBIDDEN_FROM_FUTURE_MASTER"
                ),
                "zero_physical": selected["zero_physical"],
                "zero_exact_infeasible": selected[
                    "zero_exact_infeasible"
                ],
                "best_far_benefit_over_zero": selected[
                    "best_far_benefit_over_zero"
                ],
                "best_far_root_relative_gap": selected[
                    "best_far_root_relative_gap"
                ],
            }
        ),
        "cycle_projection_rank": rank,
        "cycle_projection_minimum_singular_value": sigma,
        "strict_root_count": sum(
            row["checks"]["strict_root"] for row in candidate_records
        ),
        "original_ac_call_count": len(ac_rows),
        "worker_failure_count": worker_failures,
        "cartesian_domain_materialized": False,
        "master_called": False,
        "b2_called": False,
        "formal_scenario_generated": False,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": screen_result,
        "strict_root_count": result["strict_root_count"],
        "original_ac_call_count": result["original_ac_call_count"],
        "worker_failure_count": worker_failures,
        "selected_training_candidate": result[
            "selected_training_candidate"
        ],
        "profile_summary": [
            {
                "profile_id": row["profile_id"],
                "root_status": row["root"]["status"],
                "zero_physical": row["zero_physical"],
                "zero_exact_infeasible": row[
                    "zero_exact_infeasible"
                ],
                "physical_ranked_count": len(
                    row["physical_root_ranked_taps"]
                ),
                "physical_far_count": len(
                    row["physical_far_multi_active_taps"]
                ),
                "benefit": row["best_far_benefit_over_zero"],
                "root_gap": row["best_far_root_relative_gap"],
                "pass": row["candidate_pass"],
            }
            for row in candidate_records
        ],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if screen_result.startswith("GO_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
