from __future__ import annotations

import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor

if __package__:
    from experiments.case14_independent_pq_ac_support import (
        build_case14_independent_pq_study,
    )
else:
    from case14_independent_pq_ac_support import (
        build_case14_independent_pq_study,
    )
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)


PHYSICAL_TOLERANCE = 1e-6


def solve_reactive_spatial_ac_task(task):
    (
        name,
        active_factors,
        reactive_factors,
        branches,
        tap,
        time_limit,
        gap_tolerance,
    ) = task
    started = time.perf_counter()
    try:
        study = build_case14_independent_pq_study(
            branches,
            active_factors,
            reactive_factors,
        )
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
            "profile_name": name,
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
        "profile_name": name,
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


def parallel_reactive_spatial_ac(tasks, workers: int):
    if not tasks:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(solve_reactive_spatial_ac_task, tasks))
