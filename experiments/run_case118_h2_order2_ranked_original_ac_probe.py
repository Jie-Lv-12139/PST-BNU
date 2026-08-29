#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

from run_case118_h2_pressure_blind_strict_root import _pressure_study
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_h2_order2_ranked_original_ac_probe_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_h2_order2_ranked_original_ac_probe_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORDER2_RANKED_AC_PROBE":
        raise ValueError("case118 H2 order2-ranked AC probe is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H2 ranked-AC source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H2 ranked-AC runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _warm(record) -> MatpowerACOPFWarmStart:
    return MatpowerACOPFWarmStart(
        pg_mw=tuple(float(value) for value in record["pg_mw"]),
        qg_mvar=tuple(float(value) for value in record["qg_mvar"]),
        vm=tuple(float(value) for value in record["vm"]),
        va_deg=tuple(float(value) for value in record["va_deg"]),
    )


def _physical(record, tolerance: float) -> bool:
    return bool(
        record is not None
        and record["status"]
        in {
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
            "SOLUTION_LIMIT_WITH_SOLUTION",
        }
        and math.isfinite(float(record["objective"]))
        and float(record["max_power_balance_residual_mva"]) <= tolerance
        and float(record["max_limit_violation"]) <= tolerance
    )


def _solve_worker(task):
    registration, stage, root_rank, tap, warm, wall_seconds, gap, threads = task
    try:
        _, study = _pressure_study(registration)
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(wall_seconds),
            relative_gap_tolerance=float(gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(threads),
            ),
            warm_start=warm,
        )
        return {
            "stage": stage,
            "root_rank": int(root_rank),
            "tap_vector": list(tap),
            "result": asdict(result),
            "worker_error": None,
        }
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "stage": stage,
            "root_rank": int(root_rank),
            "tap_vector": list(tap),
            "result": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }


def _parallel(tasks, workers):
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_worker, ordered))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H2 ranked-AC probe")
    registration, registration_sha = _load_registration()
    root_path = ROOT / registration["order2_root"]["path"]
    root_payload = json.loads(root_path.read_text(encoding="utf-8"))
    if root_payload["status"] != "GO_BLIND_ORDER2_RANKING":
        raise ValueError("case118 H2 order2 root did not admit AC probing")
    limit = int(registration["selection"]["first_root_ranks"])
    ranked = tuple(
        tuple(int(value) for value in tap)
        for tap in root_payload["ranked_taps"][:limit]
    )
    if len(ranked) != limit or len(set(ranked)) != limit or ZERO in ranked:
        raise ValueError("case118 H2 AC rank selection drifted")
    base, study = _pressure_study(registration)
    if study.tap_vector_count != 28_561 or study.tap_cost(ZERO) != 0.0:
        raise ValueError("case118 H2 ranked-AC identity drifted")
    base_total = sum(float(bus.pd_mw) for bus in base.network.buses)
    pressure_total = sum(float(bus.pd_mw) for bus in study.network.buses)

    solver = registration["original_ac"]
    tolerance = float(registration["gate"]["physical_tolerance"])
    started = time.perf_counter()
    zero_result = solve_fixed_tap_acopf(
        study,
        ZERO,
        time_limit_seconds=float(solver["zero_wall_seconds"]),
        relative_gap_tolerance=float(solver["zero_relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            feasibility_focus=True,
            threads=int(solver["zero_threads"]),
        ),
    )
    zero_record = asdict(zero_result)
    zero_physical = _physical(zero_record, tolerance)
    feasibility_rows = ()
    polish_rows = ()
    polish_selection = ()
    if zero_physical:
        zero_warm = _warm(zero_record)
        feasibility_tasks = tuple(
            (
                registration,
                "feasibility",
                rank,
                tap,
                zero_warm,
                float(solver["feasibility_wall_seconds"]),
                float(solver["feasibility_relative_gap_tolerance"]),
                int(solver["feasibility_threads_per_worker"]),
            )
            for rank, tap in enumerate(ranked, start=1)
        )
        feasibility_rows = _parallel(
            feasibility_tasks,
            int(solver["feasibility_workers"]),
        )
        physical_feasibility = tuple(
            row for row in feasibility_rows if _physical(row["result"], tolerance)
        )
        polish_selection = tuple(sorted(
            physical_feasibility,
            key=lambda row: (
                float(row["result"]["objective"]),
                int(row["root_rank"]),
            ),
        )[: int(solver["maximum_polish_taps"])])
        polish_tasks = tuple(
            (
                registration,
                "polish",
                row["root_rank"],
                tuple(int(value) for value in row["tap_vector"]),
                _warm(row["result"]),
                float(solver["polish_wall_seconds"]),
                float(solver["polish_relative_gap_tolerance"]),
                int(solver["polish_threads_per_worker"]),
            )
            for row in polish_selection
        )
        polish_rows = _parallel(polish_tasks, int(solver["polish_workers"]))

    physical_feasibility = tuple(
        row for row in feasibility_rows if _physical(row["result"], tolerance)
    )
    physical_polish = tuple(
        row for row in polish_rows if _physical(row["result"], tolerance)
    )
    best = min(
        physical_polish,
        key=lambda row: (
            float(row["result"]["objective"]),
            int(row["root_rank"]),
        ),
        default=None,
    )
    improvement = (
        (float(zero_record["objective"]) - float(best["result"]["objective"]))
        / abs(float(zero_record["objective"]))
        if zero_physical and best is not None
        else None
    )
    root_floor = float(root_payload["root"]["floor_value"])
    root_gap = (
        (float(best["result"]["objective"]) - root_floor)
        / abs(float(best["result"]["objective"]))
        if best is not None
        else None
    )
    first_physical_rank = min(
        (int(row["root_rank"]) for row in physical_feasibility),
        default=None,
    )
    worker_failures = sum(
        row["worker_error"] is not None
        for row in (*feasibility_rows, *polish_rows)
    )
    gate = registration["gate"]
    checks = {
        "zero_original_ac_physical": zero_physical,
        "first_physical_candidate_early": (
            first_physical_rank is not None
            and first_physical_rank <= int(gate["maximum_first_physical_rank"])
        ),
        "physical_candidate_breadth": len(physical_feasibility)
        >= int(gate["minimum_physical_candidate_count"]),
        "polish_breadth": len(physical_polish)
        >= int(gate["minimum_physical_polish_count"]),
        "best_polished_far": bool(
            best is not None
            and max(abs(int(value)) for value in best["tap_vector"])
            >= int(gate["minimum_far_tap_index"])
        ),
        "material_polished_economic_value": (
            improvement is not None
            and improvement >= float(gate["minimum_ac_improvement_fraction"])
        ),
        "order2_root_interval_plausibly_closable": (
            root_gap is not None
            and root_gap <= float(gate["maximum_root_gap_fraction"])
        ),
        "total_active_load_preserved": abs(pressure_total - base_total)
        <= float(gate["maximum_total_load_residual_mw"]),
        "worker_failures_zero": worker_failures == 0,
        "all_first_40_ranks_submitted_without_tap_filtering": (
            len(feasibility_rows) == limit
        ),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = _json_safe({
        "schema_version": "case118_h2_order2_ranked_original_ac_probe_v1",
        "status": "GO_FORMAL_M_PREREGISTRATION" if passed else "PARTIAL_NO_GO",
        "claim_status": "ROOT_RANKED_ORIGINAL_AC_TRAINING_PROBE_NOT_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "frozen_pressure": registration["frozen_pressure"],
        "order2_root": registration["order2_root"],
        "selected_root_rank_count": limit,
        "root_floor": root_floor,
        "zero_result": zero_record,
        "feasibility_rows": list(feasibility_rows),
        "physical_feasibility_count": len(physical_feasibility),
        "first_physical_rank": first_physical_rank,
        "polish_selection": [
            {"root_rank": row["root_rank"], "tap_vector": row["tap_vector"]}
            for row in polish_selection
        ],
        "polish_rows": list(polish_rows),
        "best_polished_row": best,
        "best_polished_improvement_over_zero_fraction": improvement,
        "root_gap_against_best_polished_fraction": root_gap,
        "checks": checks,
        "worker_failure_count": worker_failures,
        "cartesian_tap_vectors_materialized": 0,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "checks": checks,
        "zero_objective": zero_record.get("objective"),
        "physical_feasibility_count": len(physical_feasibility),
        "best_polished_tap": None if best is None else best["tap_vector"],
        "best_polished_objective": (
            None if best is None else best["result"]["objective"]
        ),
        "best_polished_improvement_over_zero_fraction": improvement,
        "root_gap_against_best_polished_fraction": root_gap,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
