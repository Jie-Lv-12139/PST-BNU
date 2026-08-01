#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case57_13tap_continuation_training_v2 import (
    _branch_magnitudes,
    _row,
    _warm_start,
)
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_api_pst4_13tap_active_load_homotopy_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_api_pst4_13tap_active_load_homotopy_training_v1.json"
)
TYPICAL_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case118_ieee.m"
API_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case118_ieee__api.m"
TAPS = tuple(range(-6, 7))
STEP_DEGREES = 2.5


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case118 API active-load homotopy is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 homotopy input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 homotopy runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _network(alpha: float):
    typical = load_pglib_case(TYPICAL_PATH)
    api = load_pglib_case(API_PATH)
    if (
        typical.branches != api.branches
        or typical.generator_costs != api.generator_costs
        or len(typical.buses) != len(api.buses)
    ):
        raise ValueError("case118 official endpoints are not homotopy-compatible")
    buses = tuple(
        replace(
            api_bus,
            pd_mw=(
                (1.0 - float(alpha)) * typical_bus.pd_mw
                + float(alpha) * api_bus.pd_mw
            ),
        )
        for typical_bus, api_bus in zip(typical.buses, api.buses)
    )
    return replace(
        api,
        name=f"pglib_opf_case118_ieee__api_active_homotopy_{alpha:.2f}",
        buses=buses,
    )


def _study(alpha: float, branches) -> MatpowerPSTCase:
    study = MatpowerPSTCase(
        network=_network(alpha),
        pst_devices=tuple(
            PSTDevice(int(branch), TAPS, STEP_DEGREES)
            for branch in branches
        ),
    )
    if study.tap_vector_count != 28561:
        raise ValueError("case118 homotopy requires four PSTs by 13 positions")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case118 homotopy requires zero direct tap cost")
    return study


def _solve_task(task):
    label, alpha, branches, tap, warm, time_limit, relative_gap = task
    try:
        result = solve_fixed_tap_acopf(
            _study(alpha, branches),
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
            warm_start=warm,
        )
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "profile_name": label,
            "alpha": alpha,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": 0.0,
            "physical_status": "PARTIAL",
            "pg_mw": [],
            "qg_mvar": [],
            "vm": [],
            "va_deg": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    row = _row(label, branches, tap, result)
    row["alpha"] = float(alpha)
    return row


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _verify_dc_profile(profile, branches):
    alpha = float(profile["alpha"])
    network = _network(alpha)
    factors = (1.0,) * len(network.buses)
    zero = solve_dc_opf(network, factors)
    continuous = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={int(branch): (-15.0, 15.0) for branch in branches},
    )
    tap = tuple(int(value) for value in profile["far_tap_vector"])
    discrete = solve_dc_opf(
        network,
        factors,
        phase_bounds_deg={
            int(branch): (STEP_DEGREES * value, STEP_DEGREES * value)
            for branch, value in zip(branches, tap)
        },
    )
    if any(row.status != "OPTIMAL" for row in (zero, continuous, discrete)):
        raise ValueError(f"case118 homotopy DC profile {alpha} is not optimal")
    observed = {
        "zero_objective": float(zero.objective),
        "continuous_objective": float(continuous.objective),
        "continuous_phase_shifts_deg": [
            float(value) for _branch, value in continuous.pst_shift_deg
        ],
        "discrete_objective": float(discrete.objective),
        "discrete_relative_improvement": (
            float(zero.objective) - float(discrete.objective)
        ) / abs(float(zero.objective)),
    }
    expected = profile["dc_design_evidence"]
    scalar_keys = (
        "zero_objective",
        "continuous_objective",
        "discrete_objective",
        "discrete_relative_improvement",
    )
    for key in scalar_keys:
        if abs(observed[key] - float(expected[key])) > 1e-7:
            raise ValueError(f"case118 homotopy DC evidence drifted: {alpha} {key}")
    for actual, frozen in zip(
        observed["continuous_phase_shifts_deg"],
        expected["continuous_phase_shifts_deg"],
    ):
        if abs(actual - float(frozen)) > 1e-7:
            raise ValueError(f"case118 homotopy DC phase drifted: {alpha}")
    return observed


def _mechanism(zero, far, network):
    zero_flow = _branch_magnitudes(zero)
    far_flow = _branch_magnitudes(far)
    ratios = tuple(
        flow / branch.rate_a_mva
        for flow, branch in zip(zero_flow, network.branches)
        if branch.rate_a_mva > 0.0
    )
    flow_changes = tuple(
        float(candidate) - float(baseline)
        for baseline, candidate in zip(zero_flow, far_flow)
    )
    generation_changes = tuple(
        float(candidate) - float(baseline)
        for baseline, candidate in zip(zero["pg_mw"], far["pg_mw"])
    )
    return {
        "zero_maximum_loading_ratio": max(ratios, default=0.0),
        "maximum_branch_flow_change_mva": max(
            (abs(value) for value in flow_changes),
            default=0.0,
        ),
        "total_generation_redispatch_mw": 0.5 * sum(
            abs(value) for value in generation_changes
        ),
        "nontrivial_generation_change_count": sum(
            abs(value) >= 1.0 for value in generation_changes
        ),
    }


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists():
        raise FileExistsError(f"refusing to overwrite training result: {OUTPUT}")
    branches = tuple(int(value) for value in registration["pst"]["branch_indices"])
    if branches != (36, 50, 76, 154):
        raise ValueError("case118 homotopy placement drifted")
    profiles = tuple(registration["profiles"])
    dc_rows = tuple(_verify_dc_profile(profile, branches) for profile in profiles)
    solver = registration["solver"]
    started = time.perf_counter()

    zero_rows = _parallel(
        (
            (
                f"alpha_{float(profile['alpha']):.2f}_zero",
                float(profile["alpha"]),
                branches,
                (0, 0, 0, 0),
                None,
                solver["time_limit_seconds"],
                solver["relative_gap_tolerance"],
            )
            for profile in profiles
        ),
        solver["workers"],
    )
    zero_by_alpha = {float(row["alpha"]): row for row in zero_rows}
    candidate_tasks = []
    for profile in profiles:
        alpha = float(profile["alpha"])
        zero = zero_by_alpha[alpha]
        warm = _warm_start(zero)
        far = tuple(int(value) for value in profile["far_tap_vector"])
        inward = tuple(int(value) for value in profile["inward_tap_vector"])
        candidate_tasks.extend((
            (
                f"alpha_{alpha:.2f}_far",
                alpha,
                branches,
                far,
                warm,
                solver["time_limit_seconds"],
                solver["relative_gap_tolerance"],
            ),
            (
                f"alpha_{alpha:.2f}_inward",
                alpha,
                branches,
                inward,
                warm,
                solver["time_limit_seconds"],
                solver["relative_gap_tolerance"],
            ),
        ))
    candidate_rows = _parallel(candidate_tasks, solver["workers"])
    rows_by_key = {
        (float(row["alpha"]), row["profile_name"].rsplit("_", 1)[-1]): row
        for row in candidate_rows
    }

    records = []
    gates = registration["go_gate"]
    for profile, dc in zip(profiles, dc_rows):
        alpha = float(profile["alpha"])
        zero = zero_by_alpha[alpha]
        far = rows_by_key[(alpha, "far")]
        inward = rows_by_key[(alpha, "inward")]
        physical = all(
            row["physical_status"] == "PASS" for row in (zero, far, inward)
        )
        improvement = (
            None
            if not physical
            else (float(zero["objective"]) - float(far["objective"]))
            / abs(float(zero["objective"]))
        )
        mechanism = (
            None if not physical else _mechanism(zero, far, _network(alpha))
        )
        tap = tuple(int(value) for value in profile["far_tap_vector"])
        gate_pass = bool(
            physical
            and improvement is not None
            and improvement >= float(gates["minimum_relative_improvement"])
            and max(abs(value) for value in tap)
            >= int(gates["minimum_far_tap_index"])
            and sum(value != 0 for value in tap)
            >= int(gates["minimum_nonzero_pst_count"])
            and mechanism["maximum_branch_flow_change_mva"]
            >= float(gates["minimum_branch_flow_change_mva"])
            and mechanism["total_generation_redispatch_mw"]
            >= float(gates["minimum_generation_redispatch_mw"])
        )
        records.append({
            "alpha": alpha,
            "active_load_mw": _network(alpha).total_load_mw,
            "far_tap_vector": list(tap),
            "inward_tap_vector": list(profile["inward_tap_vector"]),
            "dc_design_evidence": dc,
            "zero": zero,
            "far": far,
            "inward": inward,
            "apparent_relative_improvement": improvement,
            "mechanism": mechanism,
            "gate_pass": gate_pass,
        })
    passing = tuple(row for row in records if row["gate_pass"])
    payload = {
        "schema_version": (
            "case118_api_pst4_13tap_active_load_homotopy_training_v1"
        ),
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_ROOT_ATLAS" if passing else "NO_GO",
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "network_policy": registration["network_policy"],
        "pst": registration["pst"],
        "profiles": records,
        "passing_alphas": [row["alpha"] for row in passing],
        "original_ac_call_count": len(zero_rows) + len(candidate_rows),
        "cartesian_tap_vectors_materialized": 0,
        "strict_root_call_count": 0,
        "master_call_count": 0,
        "runtime_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": payload["screen_result"],
        "passing_alphas": payload["passing_alphas"],
        "original_ac_call_count": payload["original_ac_call_count"],
        "runtime_seconds": payload["runtime_seconds"],
    }, indent=2, sort_keys=True))
    return 0 if passing else 2


if __name__ == "__main__":
    raise SystemExit(main())
