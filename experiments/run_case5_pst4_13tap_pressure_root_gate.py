#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import highspy

from case14_dc_congestion_support import solve_dc_opf
from case5_13tap_ac_support import build_case5_13tap_study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_kocuk import (
    KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE,
    KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
    build_matpower_root_bounds,
)
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    MatpowerMasterCut,
    solve_factorized_master,
)
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case5_pst4_13tap_pressure_root_gate_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case5_pst4_13tap_pressure_root_gate_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_GATE":
        raise ValueError("case5 pressure-root gate is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case5 pressure-root input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case5 pressure-root runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _study(branches, factors):
    return apply_bus_load_multipliers(
        build_case5_13tap_study(branches),
        factors,
    )


def _profiles(registration, base_study):
    buses = base_study.network.buses
    positive = tuple(bus for bus in buses if bus.pd_mw > 0.0)
    if tuple(bus.bus_id for bus in positive) != (2, 3, 4):
        raise ValueError("case5 positive-load bus identity drifted")
    base_total = sum(float(bus.pd_mw) for bus in positive)
    records = []
    for scale in registration["profile_grid"]["total_load_scales"]:
        for share_name, shares in registration["profile_grid"]["load_shares"]:
            if abs(sum(float(value) for value in shares) - 1.0) > 1e-12:
                raise ValueError("case5 load shares must sum to one")
            desired = tuple(
                base_total * float(scale) * float(value) for value in shares
            )
            desired_by_bus = dict(zip((2, 3, 4), desired))
            factors = tuple(
                (
                    desired_by_bus[bus.bus_id] / float(bus.pd_mw)
                    if bus.pd_mw > 0.0
                    else 1.0
                )
                for bus in buses
            )
            records.append({
                "name": f"scale{float(scale):.3f}_{share_name}",
                "total_load_scale": float(scale),
                "load_share_name": str(share_name),
                "load_shares_bus2_bus3_bus4": [float(value) for value in shares],
                "bus_load_multipliers": list(factors),
            })
    return tuple(records)


def _nearest_tap(degrees):
    magnitude = int(math.floor(abs(float(degrees)) / 2.5 + 0.5))
    return max(-6, min(6, magnitude if degrees >= 0.0 else -magnitude))


def _dc_record(base_study, branches, profile):
    factors = tuple(float(value) for value in profile["bus_load_multipliers"])
    network = base_study.network
    zero = solve_dc_opf(network, factors)
    continuous = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={int(branch): (-15.0, 15.0) for branch in branches},
    )
    if continuous.status != "OPTIMAL":
        return {
            **profile,
            "zero_status": zero.status,
            "continuous_status": continuous.status,
            "discrete_status": "NOT_RUN",
            "retained": False,
        }
    shifts = dict(continuous.pst_shift_deg)
    tap = tuple(_nearest_tap(shifts[int(branch)]) for branch in branches)
    discrete = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            int(branch): (2.5 * value, 2.5 * value)
            for branch, value in zip(branches, tap)
        },
    )
    improvement = (
        None
        if zero.status != "OPTIMAL" or discrete.status != "OPTIMAL"
        else (float(zero.objective) - float(discrete.objective))
        / abs(float(zero.objective))
    )
    gate = _DC_GATE
    retained = bool(
        discrete.status == "OPTIMAL"
        and max(abs(value) for value in tap) >= gate["minimum_far_tap_index"]
        and sum(value != 0 for value in tap) >= gate["minimum_nonzero_pst_count"]
        and (
            zero.status == "INFEASIBLE"
            or (
                improvement is not None
                and improvement >= gate["minimum_relative_improvement"]
            )
        )
    )
    return {
        **profile,
        "zero_status": zero.status,
        "zero_objective": zero.objective,
        "continuous_status": continuous.status,
        "continuous_objective": continuous.objective,
        "continuous_phase_shifts_deg": [
            float(shifts[int(branch)]) for branch in branches
        ],
        "discrete_status": discrete.status,
        "discrete_objective": discrete.objective,
        "discrete_tap_vector": list(tap),
        "discrete_relative_improvement": improvement,
        "maximum_loading_ratio": discrete.maximum_loading_ratio,
        "retained": retained,
    }


def _dc_priority(row):
    zero_infeasible = row["zero_status"] == "INFEASIBLE"
    improvement = row["discrete_relative_improvement"]
    return (
        0 if zero_infeasible else 1,
        float(improvement) if improvement is not None else -float("inf"),
        max(abs(value) for value in row["discrete_tap_vector"]),
        row["name"],
    )


def _toward_zero(tap, steps=1):
    return tuple(
        value - min(abs(value), int(steps)) * (1 if value > 0 else -1)
        if value != 0
        else 0
        for value in tap
    )


def _inward_half(tap):
    return tuple(
        (1 if value > 0 else -1) * int(math.floor(0.5 * abs(value) + 0.5))
        if value != 0
        else 0
        for value in tap
    )


def _neighborhood(tap):
    rows = [ZERO, tap, _inward_half(tap), _toward_zero(tap)]
    for index, value in enumerate(tap):
        if value == 0:
            continue
        candidate = list(tap)
        candidate[index] -= 1 if value > 0 else -1
        rows.append(tuple(candidate))
    return tuple(dict.fromkeys(rows))


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _solve_ac_task(task):
    name, factors, branches, tap, time_limit, relative_gap = task
    try:
        result = solve_fixed_tap_acopf(
            _study(branches, factors),
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "name": name,
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": 0.0,
            "physical_status": "PARTIAL",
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
    physical = bool(
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= 1e-6
        and violation <= 1e-6
    )
    return {
        "name": name,
        "tap_vector": list(tap),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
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


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, ordered))


def _physical(row):
    return bool(row["physical_status"] == "PASS" and row["objective"] is not None)


def _exact_infeasible(row):
    return bool(
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def _maximum_loading(study, row):
    if not _physical(row):
        return None
    return max(
        max(
            abs(float(row["branch_from_mva"][index])),
            abs(float(row["branch_to_mva"][index])),
        )
        / branch.rate_a_mva
        for index, branch in enumerate(study.network.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )


def _maximum_flow_change(left, right):
    if not _physical(left) or not _physical(right):
        return None
    return max(
        abs(float(candidate) - float(baseline))
        for baseline, candidate in zip(
            (*left["branch_from_mva"], *left["branch_to_mva"]),
            (*right["branch_from_mva"], *right["branch_to_mva"]),
        )
    )


def _dual_acceptable(cut):
    return bool(
        float(cut.dual_objective_gap)
        <= KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE
        or float(cut.dual_relative_gap)
        <= KOCUK_DUAL_RELATIVE_GAP_TOLERANCE
    )


def _canonical_selector_affine(cut, block_sizes):
    coefficients = list(float(value) for value in cut.coefficients)
    constant = float(cut.constant)
    start = 0
    for size in block_sizes:
        stop = start + int(size)
        shift = min(coefficients[start:stop])
        constant += shift
        for index in range(start, stop):
            coefficients[index] -= shift
        start = stop
    return tuple(coefficients), constant


def _master_cuts(floor, scenario):
    rows = []
    for cut in floor.cuts:
        coefficients, constant = _canonical_selector_affine(
            cut,
            floor.selector_block_sizes,
        )
        rows.append(MatpowerMasterCut(
            coefficients=coefficients,
            constant=constant,
            source="training_order1_perspective_root",
            selected_tap_vector=None,
            scenario_names=(scenario,),
            probabilities=(1.0,),
            cglp_certificate_count=0,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=0,
            missing_dual_row_count=0,
        ))
    return tuple(rows)


def _root_rank(study, profile_name, root_gate):
    started = time.perf_counter()
    floor = build_matpower_perspective_root_floor(
        study,
        bounds=build_matpower_root_bounds(study),
        core_weight=float(root_gate["core_weight"]),
        anchor_interaction_order=int(root_gate["anchor_interaction_order"]),
    )
    accepted = tuple(_dual_acceptable(cut) for cut in floor.cuts)
    dominance = tuple(
        float(cut.value(cut.anchor) - cut.primal_objective)
        / float(cut.dual_scale)
        for cut in floor.cuts
    )
    strict = bool(
        floor.anchor_count == int(root_gate["expected_anchor_count"])
        and floor.cut_count == int(root_gate["expected_cut_count"])
        and floor.selector_width == int(root_gate["expected_selector_width"])
        and list(floor.selector_block_sizes)
        == list(root_gate["expected_selector_block_sizes"])
        and all(accepted)
        and max(dominance, default=float("inf"))
        <= float(root_gate["maximum_anchor_dual_dominance_relative"])
        and {str(cut.solver_status) for cut in floor.cuts}.issubset(
            SOLVED_STATUSES
        )
    )
    ranked = []
    if strict:
        cuts = _master_cuts(floor, profile_name)
        excluded = [ZERO]
        workspace = FactorizedMasterWorkspace(study, float(floor.floor_value))
        status = workspace._model.setOptionValue("small_matrix_value", 1e-12)
        if status != highspy.HighsStatus.kOk:
            raise ValueError("could not lower HiGHS small-matrix threshold")
        for _ in range(int(root_gate["ranked_tap_count"])):
            solution = solve_factorized_master(
                study,
                cuts,
                float(floor.floor_value),
                excluded_tap_vectors=tuple(excluded),
                workspace=workspace,
            )
            if solution.status != "optimal":
                raise ValueError("case5 root-rank master became infeasible")
            tap = tuple(int(value) for value in solution.selected_tap_vector)
            ranked.append(tap)
            excluded.append(tap)
    return {
        "strict_root_pass": strict,
        "floor_status": str(floor.status),
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "scale_rejected_cut_count": len(accepted) - sum(accepted),
        "max_dual_objective_gap": max(
            (float(cut.dual_objective_gap) for cut in floor.cuts),
            default=float("inf"),
        ),
        "max_dual_relative_gap": max(
            (float(cut.dual_relative_gap) for cut in floor.cuts),
            default=float("inf"),
        ),
        "max_anchor_dual_dominance_relative": max(
            dominance,
            default=float("inf"),
        ),
        "ranked_taps": [list(tap) for tap in ranked],
        "wall_seconds": time.perf_counter() - started,
    }


_DC_GATE = {}


def main() -> int:
    global _DC_GATE
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite case5 pressure gate: {OUTPUT}")
    branches = tuple(int(value) for value in registration["pst_branch_indices"])
    base_study = build_case5_13tap_study(branches)
    _DC_GATE = registration["dc_stage"]
    started = time.perf_counter()

    profiles = _profiles(registration, base_study)
    dc_records = tuple(
        _dc_record(base_study, branches, profile) for profile in profiles
    )
    retained_dc = sorted(
        (row for row in dc_records if row["retained"]),
        key=_dc_priority,
        reverse=True,
    )[: int(registration["dc_stage"]["maximum_ac_profiles"])]

    ac_gate = registration["original_ac_stage"]
    ac_tasks = []
    ac_keys = []
    for profile in retained_dc:
        factors = tuple(float(value) for value in profile["bus_load_multipliers"])
        far = tuple(int(value) for value in profile["discrete_tap_vector"])
        for tap in _neighborhood(far):
            ac_keys.append((profile["name"], tap))
            ac_tasks.append((
                f"{profile['name']}_{'_'.join(map(str, tap))}",
                factors,
                branches,
                tap,
                float(ac_gate["time_limit_seconds"]),
                float(ac_gate["relative_gap_tolerance"]),
            ))
    ac_rows = _parallel(ac_tasks, ac_gate["workers"])
    ac_by_key = dict(zip(ac_keys, ac_rows))
    worker_failures = sum(row["worker_error"] is not None for row in ac_rows)

    physical_records = []
    for profile in retained_dc:
        factors = tuple(float(value) for value in profile["bus_load_multipliers"])
        far = tuple(int(value) for value in profile["discrete_tap_vector"])
        taps = _neighborhood(far)
        rows = {tap: ac_by_key[(profile["name"], tap)] for tap in taps}
        zero = rows[ZERO]
        far_row = rows[far]
        neighboring = tuple(
            tap for tap in taps if tap not in {ZERO, far} and _physical(rows[tap])
        )
        improvement = (
            (float(zero["objective"]) - float(far_row["objective"]))
            / abs(float(zero["objective"]))
            if _physical(zero) and _physical(far_row)
            else None
        )
        study = _study(branches, factors)
        loading = _maximum_loading(study, far_row)
        flow_change = _maximum_flow_change(zero, far_row)
        mode_pass = bool(
            _exact_infeasible(zero)
            or (
                improvement is not None
                and improvement
                >= float(ac_gate["minimum_relative_improvement"])
            )
        )
        passed = bool(
            _physical(far_row)
            and mode_pass
            and max(abs(value) for value in far)
            >= int(ac_gate["minimum_far_tap_index"])
            and sum(value != 0 for value in far)
            >= int(ac_gate["minimum_nonzero_pst_count"])
            and len(neighboring)
            >= int(ac_gate["minimum_physical_neighbor_count"])
            and loading is not None
            and loading >= float(ac_gate["minimum_loading_ratio"])
            and (
                _exact_infeasible(zero)
                or (
                    flow_change is not None
                    and flow_change >= float(ac_gate["minimum_flow_change_mva"])
                )
            )
        )
        physical_records.append({
            "profile": profile,
            "zero_row": zero,
            "far_tap_vector": list(far),
            "far_row": far_row,
            "neighbor_rows": [rows[tap] for tap in taps if tap not in {ZERO, far}],
            "physical_neighbor_count": len(neighboring),
            "relative_improvement_over_zero": improvement,
            "zero_exact_infeasible": _exact_infeasible(zero),
            "far_maximum_loading_ratio": loading,
            "maximum_flow_change_mva": flow_change,
            "physical_gate_pass": passed,
        })

    admitted = sorted(
        (row for row in physical_records if row["physical_gate_pass"]),
        key=lambda row: (
            0 if row["zero_exact_infeasible"] else 1,
            (
                row["relative_improvement_over_zero"]
                if row["relative_improvement_over_zero"] is not None
                else -float("inf")
            ),
            row["physical_neighbor_count"],
            row["profile"]["name"],
        ),
        reverse=True,
    )[: int(registration["root_order_stage"]["maximum_profiles"])]

    root_records = []
    root_tasks = []
    root_task_keys = []
    root_gate = registration["root_order_stage"]
    for admitted_row in admitted:
        profile = admitted_row["profile"]
        factors = tuple(float(value) for value in profile["bus_load_multipliers"])
        root = _root_rank(
            _study(branches, factors),
            profile["name"],
            root_gate,
        )
        root_records.append({
            "profile": profile,
            "physical_admission": admitted_row,
            "root": root,
        })
        if root["strict_root_pass"]:
            for tap_values in root["ranked_taps"]:
                tap = tuple(int(value) for value in tap_values)
                root_task_keys.append((profile["name"], tap))
                root_tasks.append((
                    f"{profile['name']}_root_{'_'.join(map(str, tap))}",
                    factors,
                    branches,
                    tap,
                    float(root_gate["ac_time_limit_seconds"]),
                    float(root_gate["ac_relative_gap_tolerance"]),
                ))
    root_ac_rows = _parallel(root_tasks, root_gate["workers"])
    root_ac_by_key = dict(zip(root_task_keys, root_ac_rows))
    worker_failures += sum(
        row["worker_error"] is not None for row in root_ac_rows
    )

    gate = registration["decision_gate"]
    completed_roots = []
    for record in root_records:
        profile = record["profile"]
        root = record["root"]
        ranked = tuple(
            tuple(int(value) for value in tap) for tap in root["ranked_taps"]
        )
        rows = tuple(root_ac_by_key[(profile["name"], tap)] for tap in ranked)
        physical = tuple(
            (index + 1, tap, row)
            for index, (tap, row) in enumerate(zip(ranked, rows))
            if _physical(row)
        )
        far = tuple(
            item for item in physical
            if max(abs(value) for value in item[1])
            >= int(gate["minimum_far_tap_index"])
            and sum(value != 0 for value in item[1])
            >= int(gate["minimum_nonzero_pst_count"])
        )
        best_far = min(far, key=lambda item: float(item[2]["objective"]), default=None)
        zero = record["physical_admission"]["zero_row"]
        improvement = (
            None
            if best_far is None or not _physical(zero)
            else (float(zero["objective"]) - float(best_far[2]["objective"]))
            / abs(float(zero["objective"]))
        )
        root_gap = (
            None
            if best_far is None
            else (float(best_far[2]["objective"]) - float(root["floor_value"]))
            / abs(float(best_far[2]["objective"]))
        )
        checks = {
            "strict_order1_root": bool(root["strict_root_pass"]),
            "first_physical_rank_early": bool(
                physical and physical[0][0] <= int(gate["maximum_first_physical_rank"])
            ),
            "physical_root_breadth": len(physical)
            >= int(gate["minimum_physical_root_candidate_count"]),
            "physical_far_root_breadth": len(far)
            >= int(gate["minimum_physical_far_root_candidate_count"]),
            "far_value_or_restoration": bool(
                best_far is not None
                and (
                    record["physical_admission"]["zero_exact_infeasible"]
                    or (
                        improvement is not None
                        and improvement >= float(gate["minimum_relative_improvement"])
                    )
                )
            ),
            "initial_root_width": bool(
                root_gap is not None
                and root_gap <= float(gate["maximum_initial_root_gap"])
            ),
        }
        completed_roots.append({
            **record,
            "root_ranked_ac_rows": list(rows),
            "physical_root_candidate_count": len(physical),
            "physical_far_root_candidate_count": len(far),
            "first_physical_rank": physical[0][0] if physical else None,
            "best_far_root_tap": None if best_far is None else list(best_far[1]),
            "best_far_root_objective": None if best_far is None else best_far[2]["objective"],
            "best_far_root_improvement_over_zero": improvement,
            "initial_root_gap_against_best_far": root_gap,
            "checks": checks,
            "root_gate_pass": all(checks.values()),
        })

    passing = tuple(row for row in completed_roots if row["root_gate_pass"])
    selected = min(
        passing,
        key=lambda row: (
            float(row["initial_root_gap_against_best_far"]),
            int(row["first_physical_rank"]),
            -float(row["best_far_root_improvement_over_zero"] or 1.0),
            row["profile"]["name"],
        ),
        default=None,
    )
    passed = bool(selected is not None and worker_failures == 0)
    payload = {
        "schema_version": "case5_pst4_13tap_pressure_root_gate_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_SEPARATE_FACTOR_ONLY_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "pst_branch_indices": list(branches),
        "tap_domain": registration["tap_domain"],
        "dc_profile_count": len(dc_records),
        "dc_records": list(dc_records),
        "retained_dc_profile_count": len(retained_dc),
        "physical_records": physical_records,
        "physical_admission_count": len(admitted),
        "root_records": completed_roots,
        "selected_candidate": selected,
        "worker_failure_count": worker_failures,
        "original_ac_call_count": len(ac_rows) + len(root_ac_rows),
        "root_call_count": len(root_records),
        "cartesian_tap_vectors_materialized": 0,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": payload["screen_result"],
        "dc_retained": len(retained_dc),
        "physical_admission_count": len(admitted),
        "root_profile_count": len(completed_roots),
        "selected_profile": None if selected is None else selected["profile"]["name"],
        "selected_best_far_tap": None if selected is None else selected["best_far_root_tap"],
        "selected_improvement": None if selected is None else selected["best_far_root_improvement_over_zero"],
        "selected_root_gap": None if selected is None else selected["initial_root_gap_against_best_far"],
        "worker_failure_count": worker_failures,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
