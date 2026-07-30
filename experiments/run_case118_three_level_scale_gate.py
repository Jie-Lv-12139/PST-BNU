#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE,
    KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
    build_matpower_root_bounds,
)
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_perspective import (
    SOLVED_STATUSES,
    build_matpower_perspective_root_floor,
)
from pst_decomp.matpower_perspective_solver import PerspectiveSolverFailure


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/case118_three_level_scale_gate_preregistration.json"
)
PROFILE = ROOT / "experiments/case118_three_level_scale_gate_profile_v1.json"
DEFAULT_OUTPUT = (
    ROOT
    / "results/experiments/case118_three_level_scale_gate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _load_inputs() -> tuple[dict[str, object], dict[str, object]]:
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_SCALE_GATE":
        raise ValueError("case118 scale-gate registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case118 scale-gate source drifted: {path}")

    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    firewall = profile["information_firewall"]
    if not (
        profile["status"] == "FROZEN_FACTOR_ONLY_SCALE_GATE_PROFILE"
        and firewall["factor_only"]
        and firewall["contains_case_identity_domain_and_placement_only"]
        and not firewall["contains_screened_tap_truth"]
        and not firewall["contains_screened_objective"]
        and not firewall["contains_screened_bound"]
        and not firewall["contains_ac_state"]
        and not firewall["contains_master_incumbent"]
    ):
        raise ValueError("case118 scale-gate profile firewall drifted")
    return registration, profile


def _study(profile: dict[str, object]) -> MatpowerPSTCase:
    network = load_pglib_case(ROOT / str(profile["source_path"]))
    if (
        network.name != profile["case"]
        or network.dataset_version != profile["dataset_version"]
        or network.source_sha256 != profile["source_sha256"]
    ):
        raise ValueError("case118 scale-gate network identity drifted")
    branches = tuple(int(value) for value in profile["pst_branch_indices"])
    domains = tuple(
        tuple(int(value) for value in domain)
        for domain in profile["tap_domains"]
    )
    steps = tuple(float(value) for value in profile["tap_step_degrees"])
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, domain, step)
            for branch, domain, step in zip(branches, domains, steps)
        ),
    )
    if study.tap_vector_count != profile["cartesian_size_metadata_only"]:
        raise ValueError("case118 scale-gate tap metadata drifted")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case118 scale gate requires zero direct tap cost")
    if not set(branches).issubset(cycle_branch_indices(network)):
        raise ValueError("every case118 scale-gate PST must lie on a cycle")
    return study


def _finite_or_none(value: float) -> float | None:
    return float(value) if math.isfinite(float(value)) else None


def _solve_ac_task(task: tuple[object, ...]) -> dict[str, object]:
    (
        profile,
        label,
        tap,
        time_limit,
        gap_tolerance,
        threads,
    ) = task
    study = _study(profile)
    try:
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(gap_tolerance),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(threads),
            ),
        )
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "label": label,
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": 0.0,
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }

    objective = _finite_or_none(result.objective)
    lower_bound = _finite_or_none(result.lower_bound)
    relative_gap = _finite_or_none(result.relative_gap)
    residual = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = (
        objective is not None
        and residual is not None
        and violation is not None
        and residual <= 1e-6
        and violation <= 1e-6
    )
    return {
        "label": label,
        "tap_vector": list(tap),
        "solver_status": result.status,
        "physical_status": "PASS" if physical else "PARTIAL",
        "objective": objective,
        "lower_bound": lower_bound,
        "relative_gap": relative_gap,
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "max_power_balance_residual_mva": residual,
        "max_limit_violation": violation,
        "worker_error": None,
    }


def _run_ac_screen(
    registration: dict[str, object],
    profile: dict[str, object],
) -> tuple[dict[str, object], ...]:
    ac = registration["ac_screen"]
    tasks = tuple(
        (
            profile,
            candidate["label"],
            tuple(int(value) for value in candidate["tap_vector"]),
            ac["time_limit_seconds_per_tap"],
            ac["relative_gap_tolerance"],
            ac["threads_per_worker"],
        )
        for candidate in ac["candidates"]
    )
    with ProcessPoolExecutor(
        max_workers=min(int(ac["parallel_workers"]), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, tasks))


def _failure_record(
    exc: PerspectiveSolverFailure,
    wall_seconds: float,
) -> dict[str, object]:
    cause = exc.__cause__
    return {
        "status": "SOLVER_FAILURE",
        "wall_seconds": wall_seconds,
        "failure_type": type(exc).__name__,
        "failure_message": str(exc),
        "cause_type": type(cause).__name__ if cause is not None else None,
        "cause_message": str(cause) if cause is not None else None,
    }


def _dual_gap_is_acceptable(cut) -> bool:
    return (
        cut.dual_objective_gap <= KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE
        or cut.dual_relative_gap <= KOCUK_DUAL_RELATIVE_GAP_TOLERANCE
    )


def _floor_record(floor, wall_seconds: float) -> dict[str, object]:
    accepted = tuple(_dual_gap_is_acceptable(cut) for cut in floor.cuts)
    relative_gaps = tuple(float(cut.dual_relative_gap) for cut in floor.cuts)
    anchor_dominance = tuple(
        float(cut.value(cut.anchor) - cut.primal_objective)
        for cut in floor.cuts
    )
    scales = tuple(float(cut.dual_scale) for cut in floor.cuts)
    return {
        "legacy_status": floor.status,
        "wall_seconds": wall_seconds,
        "floor_value": float(floor.floor_value),
        "anchor_count": int(floor.anchor_count),
        "cut_count": int(floor.cut_count),
        "selector_width": int(floor.selector_width),
        "selector_block_sizes": list(floor.selector_block_sizes),
        "max_dual_objective_gap": max(
            (float(cut.dual_objective_gap) for cut in floor.cuts),
            default=float("inf"),
        ),
        "max_dual_relative_gap": max(relative_gaps, default=float("inf")),
        "max_anchor_dual_dominance_relative": max(
            (
                dominance / scale
                for dominance, scale in zip(anchor_dominance, scales)
            ),
            default=float("inf"),
        ),
        "scale_acceptable_cut_count": sum(accepted),
        "scale_rejected_cut_count": len(accepted) - sum(accepted),
        "solver_statuses": sorted({
            str(cut.solver_status) for cut in floor.cuts
        }),
        "numerical_profiles": sorted({
            str(cut.numerical_profile) for cut in floor.cuts
        }),
    }


def _run_root_gate(
    study: MatpowerPSTCase,
    registration: dict[str, object],
) -> dict[str, object]:
    algorithm = registration["root_gate"]
    started = time.perf_counter()
    try:
        floor = build_matpower_perspective_root_floor(
            study,
            bounds=build_matpower_root_bounds(study),
            core_weight=float(algorithm["core_weight"]),
            anchor_interaction_order=int(
                algorithm["anchor_interaction_order"]
            ),
        )
        return _floor_record(floor, time.perf_counter() - started)
    except PerspectiveSolverFailure as exc:
        return _failure_record(exc, time.perf_counter() - started)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Preregistered case118 four-PST three-level scale gate."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case118 scale-gate result: {output}"
        )

    registration, profile = _load_inputs()
    study = _study(profile)
    floor = _run_root_gate(study, registration)
    ac_started = time.perf_counter()
    ac_rows = _run_ac_screen(registration, profile)
    ac_wall = time.perf_counter() - ac_started

    structure = registration["root_gate"]["structural_gate"]
    structural_pass = (
        "status" not in floor
        and floor["anchor_count"] == structure["expected_anchor_count"]
        and floor["cut_count"] == structure["expected_cut_count"]
        and floor["selector_width"] == structure["expected_selector_width"]
        and floor["selector_block_sizes"]
        == structure["expected_selector_block_sizes"]
        and floor["anchor_count"] < structure["full_tap_product_size"]
    )
    scale_dual_pass = (
        "max_dual_relative_gap" in floor
        and math.isfinite(float(floor["floor_value"]))
        and floor["scale_rejected_cut_count"] == 0
        and float(floor["max_anchor_dual_dominance_relative"])
        <= float(
            registration["root_gate"][
                "maximum_anchor_dual_dominance_relative"
            ]
        )
        and set(floor["solver_statuses"]).issubset(SOLVED_STATUSES)
    )

    zero = next(row for row in ac_rows if row["label"] == "zero")
    physical_nonzero = tuple(
        row
        for row in ac_rows
        if row["label"] != "zero"
        and row["physical_status"] == "PASS"
        and row["objective"] is not None
    )
    best = min(
        physical_nonzero,
        key=lambda row: float(row["objective"]),
        default=None,
    )
    observed_improvement = (
        (float(zero["objective"]) - float(best["objective"]))
        / float(zero["objective"])
        if zero["physical_status"] == "PASS"
        and zero["objective"] is not None
        and best is not None
        else None
    )
    root_to_best_gap = (
        max(
            0.0,
            (float(best["objective"]) - float(floor["floor_value"]))
            / max(1.0, abs(float(best["objective"]))),
        )
        if best is not None
        and "floor_value" in floor
        and math.isfinite(float(floor["floor_value"]))
        else None
    )
    worker_failures = sum(row["worker_error"] is not None for row in ac_rows)
    gates = registration["decision_thresholds"]
    checks = {
        "factorized_root_structure": structural_pass,
        "scale_aware_root_duals": scale_dual_pass,
        "all_psts_on_cycles": True,
        "zero_direct_tap_cost": True,
        "zero_tap_original_ac_physical": zero["physical_status"] == "PASS",
        "nonzero_original_ac_candidate_physical": best is not None,
        "nonzero_candidate_improves_zero": (
            observed_improvement is not None
            and observed_improvement
            >= float(gates["minimum_observed_relative_improvement"])
        ),
        "root_to_best_ac_gap": (
            root_to_best_gap is not None
            and root_to_best_gap
            <= float(gates["maximum_root_to_best_ac_relative_gap"])
        ),
        "root_is_a_lower_bound_at_best_candidate": (
            best is not None
            and "floor_value" in floor
            and float(floor["floor_value"])
            <= float(best["objective"]) + float(gates["bound_order_tolerance"])
        ),
        "zero_worker_failures": worker_failures == 0,
        "no_cartesian_expansion": (
            structure["expected_anchor_count"]
            < structure["full_tap_product_size"]
        ),
    }
    passed = all(checks.values())
    result = {
        "schema_version": "case118_three_level_scale_gate_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_FORMAL_M_PREREGISTRATION" if passed else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "profile_path": str(PROFILE.relative_to(ROOT)),
        "profile_sha256": _sha256(PROFILE),
        "root_floor": floor,
        "root_structural_pass": structural_pass,
        "root_scale_aware_dual_pass": scale_dual_pass,
        "ac_rows": list(ac_rows),
        "ac_wall_seconds": ac_wall,
        "best_nonzero_ac_candidate": best,
        "observed_relative_improvement": observed_improvement,
        "root_to_best_ac_relative_gap": root_to_best_gap,
        "checks": checks,
        "fixed_tap_ac_calls": len(ac_rows),
        "master_calls": 0,
        "cartesian_tap_vectors_evaluated": 0,
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "information_firewall": registration["information_firewall"],
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, result)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "root_floor": floor,
        "best_nonzero_ac_candidate": best,
        "observed_relative_improvement": observed_improvement,
        "root_to_best_ac_relative_gap": root_to_best_gap,
        "checks": checks,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
