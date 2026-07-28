from __future__ import annotations

import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.pglib_small_case_matrix import _CASE_PATHS


PHYSICAL_TOLERANCE = 1e-6
CASE5_TAPS = tuple(range(-6, 7))
CASE5_STEP_DEG = 2.5


def build_case5_13tap_study(branches) -> MatpowerPSTCase:
    placement = tuple(int(value) for value in branches)
    if len(placement) != 4 or len(set(placement)) != 4:
        raise ValueError("case5 realistic study requires four distinct PSTs")
    study = MatpowerPSTCase(
        network=load_pglib_case(_CASE_PATHS["case5"]),
        pst_devices=tuple(
            PSTDevice(branch_index, CASE5_TAPS, CASE5_STEP_DEG)
            for branch_index in placement
        ),
    )
    if study.tap_vector_count != 13**4:
        raise ValueError("case5 realistic tap-domain size drifted")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case5 PST direct tap cost must remain zero")
    return study


def solve_case5_ac_task(task):
    name, branches, tap, time_limit, gap_tolerance = task
    started = time.perf_counter()
    try:
        study = build_case5_13tap_study(branches)
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(gap_tolerance),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - solver boundary
        return {
            "name": name,
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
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
    finite = math.isfinite(result.objective)
    physical = (
        finite
        and result.max_power_balance_residual_mva <= PHYSICAL_TOLERANCE
        and result.max_limit_violation <= PHYSICAL_TOLERANCE
    )
    return {
        "name": name,
        "tap_vector": list(tap),
        "solver_status": result.status,
        "objective": result.objective if finite else None,
        "lower_bound": (
            result.lower_bound if math.isfinite(result.lower_bound) else None
        ),
        "relative_gap": (
            result.relative_gap if math.isfinite(result.relative_gap) else None
        ),
        "runtime_seconds": result.runtime_seconds,
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": None,
        "pg_mw": list(result.pg_mw),
        "qg_mvar": list(result.qg_mvar),
        "vm": list(result.vm),
        "va_deg": list(result.va_deg),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": (
            result.max_power_balance_residual_mva
            if math.isfinite(result.max_power_balance_residual_mva)
            else None
        ),
        "max_limit_violation": (
            result.max_limit_violation
            if math.isfinite(result.max_limit_violation)
            else None
        ),
    }


def parallel_case5_ac(tasks, workers: int):
    if not tasks:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(solve_case5_ac_task, tasks))
