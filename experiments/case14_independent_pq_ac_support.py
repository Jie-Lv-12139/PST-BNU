from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

from pst_decomp.case14_congestion_protocol import build_case14_study
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)


PHYSICAL_TOLERANCE = 1e-6


def build_case14_independent_pq_study(
    branches,
    active_factors,
    reactive_factors,
):
    study = build_case14_study(branches)
    p = tuple(float(value) for value in active_factors)
    q = tuple(float(value) for value in reactive_factors)
    if len(p) != len(study.network.buses) or len(q) != len(p):
        raise ValueError("case14 independent P/Q factor width drifted")
    if any(not math.isfinite(value) or value <= 0.0 for value in p + q):
        raise ValueError("case14 independent P/Q factors must be positive")
    payload = {
        "base_source_sha256": study.network.source_sha256,
        "active_factors": p,
        "reactive_factors": q,
    }
    profile_sha256 = hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    network = replace(
        study.network,
        name=f"{study.network.name}_independent_pq_{profile_sha256[:12]}",
        buses=tuple(
            replace(
                bus,
                pd_mw=bus.pd_mw * p[index],
                qd_mvar=bus.qd_mvar * q[index],
            )
            for index, bus in enumerate(study.network.buses)
        ),
        source_path=f"{study.network.source_path}#independent-pq",
        source_sha256=profile_sha256,
    )
    return replace(study, network=network)


def solve_independent_pq_ac_task(task):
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


def parallel_independent_pq_ac(tasks, workers: int):
    if not tasks:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(solve_independent_pq_ac_task, tasks))
