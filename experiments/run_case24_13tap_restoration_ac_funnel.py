#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_publication_study import eligible_pst_branch_indices


ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "data/pglib/v23.07/pglib_opf_case24_ieee_rts.m"
PREREGISTRATION = (
    ROOT / "experiments/case24_13tap_restoration_ac_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results/experiments/case24_13tap_restoration_ac_training_v1.json"
)
TAP_VALUES = tuple(range(-6, 7))
STEP_DEG = 2.5
PHYSICAL_TOLERANCE = 1e-6


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the preregistered RTS-24 13-position AC restoration funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def _load_preregistration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC":
        raise ValueError("case24 restoration funnel is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    return registration, hashlib.sha256(raw).hexdigest()


def _reactive_factors(
    active_factors: tuple[float, ...],
    elasticity: float,
) -> tuple[float, ...]:
    return tuple(
        1.0 + float(elasticity) * (float(value) - 1.0)
        for value in active_factors
    )


def _build_study(
    branches: tuple[int, int],
    active_factors: tuple[float, ...],
    reactive_factors: tuple[float, ...],
) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    if len(active_factors) != len(network.buses):
        raise ValueError("case24 active-factor width drifted")
    if len(reactive_factors) != len(network.buses):
        raise ValueError("case24 reactive-factor width drifted")
    if any(
        not math.isfinite(value) or value <= 0.0
        for value in (*active_factors, *reactive_factors)
    ):
        raise ValueError("case24 load factors must be finite and positive")
    eligible = frozenset(eligible_pst_branch_indices(network))
    if len(frozenset(branches)) != 2 or any(
        branch not in eligible for branch in branches
    ):
        raise ValueError("case24 PST branches must be distinct and cycle eligible")

    payload = {
        "base_source_sha256": network.source_sha256,
        "active_factors": active_factors,
        "reactive_factors": reactive_factors,
    }
    profile_sha = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    profiled = replace(
        network,
        name=f"{network.name}_pq_{profile_sha[:12]}",
        buses=tuple(
            replace(
                bus,
                pd_mw=bus.pd_mw * active_factors[index],
                qd_mvar=bus.qd_mvar * reactive_factors[index],
            )
            for index, bus in enumerate(network.buses)
        ),
        source_path=f"{network.source_path}#case24-restoration-training",
        source_sha256=profile_sha,
    )
    study = MatpowerPSTCase(
        network=profiled,
        pst_devices=tuple(
            PSTDevice(branch, TAP_VALUES, STEP_DEG) for branch in branches
        ),
    )
    if study.tap_vector_count != 169 or study.tap_cost((0, 0)) != 0.0:
        raise ValueError("case24 tap domain or zero-cost convention drifted")
    return study


def _finite_or_none(value: float) -> float | None:
    number = float(value)
    return number if math.isfinite(number) else None


def _solve_task(task: tuple) -> dict[str, object]:
    (
        name,
        candidate_id,
        elasticity,
        amplitude,
        branches,
        tap,
        active_factors,
        reactive_factors,
        time_limit,
        relative_gap,
    ) = task
    started = time.perf_counter()
    try:
        study = _build_study(
            tuple(branches),
            tuple(active_factors),
            tuple(reactive_factors),
        )
        result = solve_fixed_tap_acopf(
            study,
            tuple(tap),
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "name": name,
            "candidate_id": candidate_id,
            "reactive_elasticity": elasticity,
            "amplitude": amplitude,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
            "physical_status": "PARTIAL",
            "worker_error": f"{type(exc).__name__}: {exc}",
            "pg_mw": [],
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
        "name": name,
        "candidate_id": candidate_id,
        "reactive_elasticity": elasticity,
        "amplitude": amplitude,
        "pst_branch_indices": list(branches),
        "tap_vector": list(tap),
        "solver_status": result.status,
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "physical_status": "PASS" if physical else "PARTIAL",
        "worker_error": None,
        "pg_mw": list(result.pg_mw),
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _parallel(tasks: tuple[tuple, ...], workers: int) -> tuple[dict[str, object], ...]:
    if not tasks:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        return tuple(pool.map(_solve_task, tasks))


def _physical(row: dict[str, object]) -> bool:
    return row["physical_status"] == "PASS" and row["objective"] is not None


def _exact_infeasible(row: dict[str, object]) -> bool:
    return (
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def _maximum_loading(network, row: dict[str, object]) -> float | None:
    if not row["branch_from_mva"] or not row["branch_to_mva"]:
        return None
    return max(
        (
            max(
                abs(float(row["branch_from_mva"][index])),
                abs(float(row["branch_to_mva"][index])),
            )
            / branch.rate_a_mva
            for index, branch in enumerate(network.branches)
            if branch.status > 0 and branch.rate_a_mva > 0.0
        ),
        default=0.0,
    )


def _adjudicate(
    zero: dict[str, object],
    path_rows: tuple[dict[str, object], ...],
    network,
    gate: dict[str, object],
) -> dict[str, object]:
    physical_rows = tuple(row for row in path_rows if _physical(row))
    near = tuple(
        row
        for row in physical_rows
        if max(abs(int(value)) for value in row["tap_vector"])
        < int(gate["far_tap_minimum_index"])
    )
    far = tuple(
        row
        for row in physical_rows
        if max(abs(int(value)) for value in row["tap_vector"])
        >= int(gate["far_tap_minimum_index"])
    )
    best_near = min(near, key=lambda row: float(row["objective"]), default=None)
    best_far = min(far, key=lambda row: float(row["objective"]), default=None)
    zero_physical = _physical(zero)
    zero_infeasible = _exact_infeasible(zero)
    zero_benefit = (
        (float(zero["objective"]) - float(best_far["objective"]))
        / abs(float(zero["objective"]))
        if zero_physical and best_far is not None
        else None
    )
    far_over_near = (
        (float(best_near["objective"]) - float(best_far["objective"]))
        / abs(float(best_near["objective"]))
        if best_near is not None and best_far is not None
        else None
    )
    far_loading = (
        _maximum_loading(network, best_far) if best_far is not None else None
    )
    zero_gate = (
        zero_infeasible
        or (
            zero_physical
            and zero_benefit is not None
            and zero_benefit >= float(gate["minimum_far_over_zero_benefit"])
        )
    )
    near_gate = (
        best_near is None
        or (
            far_over_near is not None
            and far_over_near >= float(gate["minimum_far_over_near_advantage"])
        )
    )
    passed = (
        best_far is not None
        and zero_gate
        and near_gate
        and far_loading is not None
        and far_loading >= float(gate["minimum_far_loading_ratio"])
    )
    return {
        "zero_status_mode": (
            "EXACT_INFEASIBLE"
            if zero_infeasible
            else "PHYSICAL"
            if zero_physical
            else "UNRESOLVED"
        ),
        "physical_near_count": len(near),
        "physical_far_count": len(far),
        "best_near": best_near,
        "best_far": best_far,
        "far_over_zero_benefit": zero_benefit,
        "far_over_best_near_advantage": far_over_near,
        "best_far_maximum_loading_ratio": far_loading,
        "passed": passed,
    }


def _render(record: dict[str, object]) -> str:
    selected = record["selected_candidate"]
    return "\n".join(
        (
            "# RTS-24 Two-PST 13-Position Restoration AC Funnel",
            "",
            f"Status: `{record['status']}`",
            f"Selected candidate: `{selected['candidate_id'] if selected else None}`",
            f"Reactive elasticity: `{selected['reactive_elasticity'] if selected else None}`",
            (
                "Selected far tap: "
                f"`{selected['best_far']['tap_vector'] if selected else None}`"
            ),
            "",
            "This is original-AC training evidence only. It is not a Kocuk-Luo",
            "closure, and no screened tap, objective, bound, or AC state may enter M.",
            "",
        )
    )


def main() -> int:
    args = _parse_args()
    if args.workers < 1:
        raise ValueError("workers must be positive")
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists() or output.with_suffix(".md").exists():
        raise FileExistsError(f"refusing to overwrite case24 AC funnel: {output}")

    registration, registration_sha = _load_preregistration()
    network = load_pglib_case(CASE_PATH)
    active = tuple(float(value) for value in registration["active_load_factors"])
    base_total = sum(bus.pd_mw for bus in network.buses)
    active_total = sum(
        bus.pd_mw * active[index] for index, bus in enumerate(network.buses)
    )
    expected_total = float(registration["active_total_load_mw"])
    if abs(active_total - expected_total) > 1e-9:
        raise ValueError("case24 active-load total drifted")
    if abs(expected_total / base_total - 1.15) > 1e-12:
        raise ValueError("case24 active-load scale drifted")

    candidates = tuple(registration["candidate_paths"])
    elasticities = tuple(
        float(value) for value in registration["reactive_elasticities"]
    )
    config = registration["solver"]
    tasks = []
    first_branches = tuple(candidates[0]["pst_branch_indices"])
    for elasticity in elasticities:
        reactive = _reactive_factors(active, elasticity)
        tasks.append(
            (
                f"zero_eta_{elasticity:.2f}",
                None,
                elasticity,
                0,
                first_branches,
                (0, 0),
                active,
                reactive,
                float(config["time_limit_seconds"]),
                float(config["relative_gap_tolerance"]),
            )
        )
        for candidate in candidates:
            branches = tuple(candidate["pst_branch_indices"])
            for amplitude, tap in enumerate(candidate["path_taps"], start=1):
                tasks.append(
                    (
                        f"{candidate['candidate_id']}_eta_{elasticity:.2f}_a{amplitude}",
                        candidate["candidate_id"],
                        elasticity,
                        amplitude,
                        branches,
                        tuple(tap),
                        active,
                        reactive,
                        float(config["time_limit_seconds"]),
                        float(config["relative_gap_tolerance"]),
                    )
                )

    started = time.perf_counter()
    rows = _parallel(tuple(tasks), int(args.workers))
    zero_by_eta = {
        float(row["reactive_elasticity"]): row
        for row in rows
        if row["candidate_id"] is None
    }
    records = []
    gate = registration["go_gate"]
    for candidate in candidates:
        for elasticity in elasticities:
            path_rows = tuple(
                row
                for row in rows
                if row["candidate_id"] == candidate["candidate_id"]
                and float(row["reactive_elasticity"]) == elasticity
            )
            if len(path_rows) != len(candidate["path_taps"]):
                raise ValueError("case24 path result count drifted")
            decision = _adjudicate(
                zero_by_eta[elasticity],
                path_rows,
                network,
                gate,
            )
            records.append(
                {
                    "candidate_id": candidate["candidate_id"],
                    "pst_branch_indices": candidate["pst_branch_indices"],
                    "reactive_elasticity": elasticity,
                    **decision,
                }
            )

    passing = tuple(row for row in records if row["passed"])
    selected = min(
        passing,
        key=lambda row: (
            row["zero_status_mode"] != "PHYSICAL",
            -float(row["reactive_elasticity"]),
            max(abs(int(value)) for value in row["best_far"]["tap_vector"]),
            -(
                row["far_over_zero_benefit"]
                if row["far_over_zero_benefit"] is not None
                else row["far_over_best_near_advantage"]
                if row["far_over_best_near_advantage"] is not None
                else 1.0
            ),
            row["candidate_id"],
        ),
        default=None,
    )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    status = (
        "GO_STRICT_ORDER2_ROOT"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case24_13tap_restoration_ac_training_v1",
        "status": status,
        "claim_scope": "ORIGINAL_AC_TRAINING_ONLY_NOT_KOCUK_LUO_CLOSURE",
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_sha256": network.source_sha256,
            "cycle_rank": network.cycle_rank,
        },
        "tap_domain": {
            "pst_count": 2,
            "positions_per_pst": 13,
            "step_degrees": STEP_DEG,
            "range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 169,
            "cartesian_domain_expanded": False,
        },
        "active_load_factors": list(active),
        "active_total_load_mw": active_total,
        "reactive_elasticities": list(elasticities),
        "candidate_records": records,
        "selected_candidate": selected,
        "zero_rows": list(zero_by_eta.values()),
        "all_ac_rows": list(rows),
        "ac_call_count": len(rows),
        "worker_failure_count": worker_failures,
        "wall_seconds": time.perf_counter() - started,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "information_firewall": registration["information_firewall"],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(artifact, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output.with_suffix(".md").write_text(_render(artifact), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": status,
                "output": str(output.relative_to(ROOT)),
                "ac_call_count": len(rows),
                "worker_failure_count": worker_failures,
                "selected_candidate": selected,
                "wall_seconds": artifact["wall_seconds"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
