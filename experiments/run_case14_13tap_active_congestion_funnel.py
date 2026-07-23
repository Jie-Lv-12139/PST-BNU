#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_ac_sensitivity_support import parallel_ac_diagnostics
from case14_dc_congestion_support import (
    solve_dc_opf,
    total_preserving_transfer,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_active_congestion_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_active_congestion_funnel_training_v1.json"
)
def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _ratio(case, factors) -> float:
    positive = [
        float(factors[index])
        for index, bus in enumerate(case.buses)
        if bus.pd_mw > 0.0
    ]
    return max(positive) / min(positive)


def _tap_from_shifts(shifts) -> tuple[int, ...]:
    return tuple(
        max(-6, min(6, int(round(float(shift) / 2.5))))
        for _branch, shift in shifts
    )


def _inward(tap: tuple[int, ...], fraction: float) -> tuple[int, ...]:
    return tuple(int(round(fraction * value)) for value in tap)


def _physical(record: dict) -> bool:
    return record["physical_status"] == "PASS" and record["objective"] is not None


def _zero_infeasible(record: dict) -> bool:
    return (
        record["solver_status"] == "INFEASIBLE"
        and record["objective"] is None
        and record["worker_error"] is None
    )


def _maximum_loading(case, record: dict) -> float | None:
    if not record["branch_from_mva"] or not record["branch_to_mva"]:
        return None
    ratios = [
        max(
            abs(float(record["branch_from_mva"][index])),
            abs(float(record["branch_to_mva"][index])),
        ) / branch.rate_a_mva
        for index, branch in enumerate(case.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    ]
    return max(ratios, default=0.0)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 active-congestion DC-to-AC training funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite active-congestion funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_DC_AC_FUNNEL":
        raise ValueError("case14 active-congestion registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    case = load_case14_network()
    grid = registration["dc_grid"]
    placements = tuple(
        tuple(int(value) for value in row)
        for row in registration["placements"]
    )
    started = time.perf_counter()
    raw_candidates = []
    profile_count = 0
    placement_solve_count = 0
    for recipient_buses in grid["recipient_bus_sets"]:
        for transfer_share in grid["transfer_shares"]:
            base = total_preserving_transfer(
                case,
                recipient_buses=recipient_buses,
                transfer_share=float(transfer_share),
            )
            for load_scale in grid["load_scales"]:
                profile_count += 1
                factors = tuple(float(load_scale) * value for value in base)
                zero = solve_dc_opf(case, factors)
                for branches in placements:
                    placement_solve_count += 1
                    continuous = solve_dc_opf(
                        case,
                        factors,
                        phase_bounds_deg={
                            index: (-15.0, 15.0) for index in branches
                        },
                    )
                    if zero.status != "INFEASIBLE" or continuous.status != "OPTIMAL":
                        continue
                    tap = _tap_from_shifts(continuous.pst_shift_deg)
                    fixed = solve_dc_opf(
                        case,
                        factors,
                        phase_bounds_deg={
                            index: (2.5 * value, 2.5 * value)
                            for index, value in zip(branches, tap)
                        },
                    )
                    if fixed.status != "OPTIMAL" or max(map(abs, tap)) < 4:
                        continue
                    raw_candidates.append({
                        "recipient_buses": list(recipient_buses),
                        "transfer_share": float(transfer_share),
                        "load_scale": float(load_scale),
                        "bus_load_multipliers": list(factors),
                        "positive_load_multiplier_ratio": _ratio(case, factors),
                        "pst_branch_indices": list(branches),
                        "far_tap_vector": list(tap),
                        "fixed_dc_maximum_loading_ratio": (
                            fixed.maximum_loading_ratio
                        ),
                    })

    retained = []
    for load_scale in grid["load_scales"]:
        for branches in placements:
            eligible = [
                row for row in raw_candidates
                if math.isclose(
                    row["load_scale"],
                    float(load_scale),
                    rel_tol=0.0,
                    abs_tol=1e-12,
                )
                and tuple(row["pst_branch_indices"]) == branches
            ]
            if not eligible:
                continue
            retained.append(min(
                eligible,
                key=lambda row: (
                    row["positive_load_multiplier_ratio"],
                    row["fixed_dc_maximum_loading_ratio"],
                    row["transfer_share"],
                    tuple(row["recipient_buses"]),
                ),
            ))
    if len(retained) > int(registration["ac_gate"]["maximum_candidates"]):
        raise ValueError("retained active-congestion candidate budget drifted")

    tasks = []
    task_keys = []
    for index, candidate in enumerate(retained):
        far = tuple(int(value) for value in candidate["far_tap_vector"])
        taps = {
            "zero": (0, 0, 0, 0),
            "inward_50": _inward(far, 0.5),
            "inward_75": _inward(far, 0.75),
            "far": far,
        }
        for role, tap in taps.items():
            task_keys.append((index, role))
            tasks.append((
                f"active_congestion_{index}_{role}",
                tuple(candidate["bus_load_multipliers"]),
                tuple(candidate["pst_branch_indices"]),
                tap,
                float(registration["ac_gate"]["time_limit_seconds"]),
                float(registration["ac_gate"]["relative_gap_tolerance"]),
            ))
    ac_results = parallel_ac_diagnostics(tasks, workers=int(args.workers))
    if len(ac_results) != len(task_keys):
        raise ValueError("active-congestion AC result count drifted")
    by_candidate = [{} for _row in retained]
    for (index, role), result in zip(task_keys, ac_results):
        by_candidate[index][role] = result

    candidate_records = []
    for candidate, ac_by_role in zip(retained, by_candidate):
        inward_count = sum(
            _physical(ac_by_role[role])
            for role in ("inward_50", "inward_75")
        )
        far_loading = _maximum_loading(case, ac_by_role["far"])
        passed = (
            _zero_infeasible(ac_by_role["zero"])
            and _physical(ac_by_role["far"])
            and inward_count >= int(registration["ac_gate"]["minimum_inward_feasible"])
            and far_loading is not None
            and far_loading >= float(
                registration["ac_gate"]["minimum_far_loading_ratio"]
            )
        )
        candidate_records.append(
            candidate
            | {
                "ac_by_role": ac_by_role,
                "inward_feasible_count": inward_count,
                "far_ac_maximum_loading_ratio": far_loading,
                "ac_gate_pass": passed,
            }
        )

    eligible = [row for row in candidate_records if row["ac_gate_pass"]]
    selected = min(
        eligible,
        key=lambda row: (
            row["positive_load_multiplier_ratio"],
            -row["inward_feasible_count"],
            -row["load_scale"],
            tuple(row["pst_branch_indices"]),
        ),
        default=None,
    )
    result = {
        "schema_version": "case14_13tap_active_congestion_funnel_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_AC_RESTORATION_CANDIDATE"
            if selected is not None else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "dc_profile_count": profile_count,
        "dc_placement_solve_count": placement_solve_count,
        "dc_restoration_candidate_count": len(raw_candidates),
        "retained_candidate_count": len(retained),
        "ac_call_count": len(tasks),
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in ac_results
        ),
        "candidate_records": candidate_records,
        "selected_candidate": selected,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "retained_candidate_count": len(retained),
        "ac_call_count": len(tasks),
        "worker_failure_count": result["worker_failure_count"],
        "selected_candidate": (
            {
                key: selected[key]
                for key in (
                    "recipient_buses",
                    "transfer_share",
                    "load_scale",
                    "positive_load_multiplier_ratio",
                    "pst_branch_indices",
                    "far_tap_vector",
                    "inward_feasible_count",
                    "far_ac_maximum_loading_ratio",
                )
            }
            if selected is not None else None
        ),
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
