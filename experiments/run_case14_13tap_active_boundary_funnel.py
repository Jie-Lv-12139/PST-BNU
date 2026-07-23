#!/usr/bin/env python3
from __future__ import annotations

import json
import math
import time
from pathlib import Path

from case14_ac_sensitivity_support import parallel_ac_diagnostics
from case14_dc_congestion_support import solve_dc_opf, total_preserving_transfer
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network
from run_case14_13tap_active_congestion_funnel import (
    _inward,
    _physical,
    _ratio,
    _sha256,
    _zero_infeasible,
)
PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_active_boundary_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_active_boundary_funnel_training_v1.json"
)
def _loading_vector(case, record: dict) -> tuple[float, ...]:
    if not record["branch_from_mva"] or not record["branch_to_mva"]:
        return ()
    return tuple(
        max(
            abs(float(record["branch_from_mva"][index])),
            abs(float(record["branch_to_mva"][index])),
        ) / branch.rate_a_mva
        if branch.status > 0 and branch.rate_a_mva > 0.0 else 0.0
        for index, branch in enumerate(case.branches)
    )


def _ac_metrics(case, zero: dict, far: dict) -> dict:
    zero_loading = _loading_vector(case, zero)
    far_loading = _loading_vector(case, far)
    if not zero_loading or not far_loading:
        return {
            "zero_maximum_loading_ratio": None,
            "far_maximum_loading_ratio": max(far_loading, default=None),
            "zero_peak_branch_index": None,
            "peak_branch_loading_relief": None,
            "far_advantage_over_zero": None,
        }
    peak = max(range(len(zero_loading)), key=zero_loading.__getitem__)
    advantage = (
        (float(zero["objective"]) - float(far["objective"]))
        / float(zero["objective"])
        if _physical(zero) and _physical(far) else None
    )
    return {
        "zero_maximum_loading_ratio": zero_loading[peak],
        "far_maximum_loading_ratio": max(far_loading),
        "zero_peak_branch_index": peak,
        "peak_branch_loading_relief": zero_loading[peak] - far_loading[peak],
        "far_advantage_over_zero": advantage,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 active-congestion interior-boundary AC funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite boundary funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_INTERIOR_BOUNDARY_FUNNEL":
        raise ValueError("case14 active-boundary registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    case = load_case14_network()
    grid = registration["dc_grid"]
    tap_library = tuple(
        (
            tuple(int(value) for value in row["pst_branch_indices"]),
            tuple(int(value) for value in row["tap_vector"]),
        )
        for row in registration["tap_library"]
    )
    started = time.perf_counter()
    raw_candidates = []
    profile_count = 0
    fixed_solve_count = 0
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
                if (
                    zero.status != "OPTIMAL"
                    or zero.maximum_loading_ratio
                    < float(grid["minimum_zero_loading_ratio"])
                ):
                    continue
                for branches, tap in tap_library:
                    fixed_solve_count += 1
                    far = solve_dc_opf(
                        case,
                        factors,
                        phase_bounds_deg={
                            index: (2.5 * value, 2.5 * value)
                            for index, value in zip(branches, tap)
                        },
                    )
                    if far.status != "OPTIMAL":
                        continue
                    relief = (
                        zero.maximum_loading_ratio
                        - far.maximum_loading_ratio
                    )
                    if relief < float(grid["minimum_dc_loading_relief"]):
                        continue
                    raw_candidates.append({
                        "recipient_buses": list(recipient_buses),
                        "transfer_share": float(transfer_share),
                        "load_scale": float(load_scale),
                        "bus_load_multipliers": list(factors),
                        "positive_load_multiplier_ratio": _ratio(case, factors),
                        "pst_branch_indices": list(branches),
                        "far_tap_vector": list(tap),
                        "zero_dc_maximum_loading_ratio": (
                            zero.maximum_loading_ratio
                        ),
                        "far_dc_maximum_loading_ratio": (
                            far.maximum_loading_ratio
                        ),
                        "dc_loading_relief": relief,
                    })

    retained = []
    placements = sorted({
        tuple(row["pst_branch_indices"]) for row in raw_candidates
    })
    for load_scale in grid["load_scales"]:
        for placement in placements:
            eligible = [
                row for row in raw_candidates
                if math.isclose(
                    row["load_scale"],
                    float(load_scale),
                    rel_tol=0.0,
                    abs_tol=1e-12,
                )
                and tuple(row["pst_branch_indices"]) == placement
            ]
            if eligible:
                retained.append(min(
                    eligible,
                    key=lambda row: (
                        row["positive_load_multiplier_ratio"],
                        -row["dc_loading_relief"],
                        row["transfer_share"],
                        tuple(row["far_tap_vector"]),
                    ),
                ))
    if len(retained) > int(registration["ac_gate"]["maximum_candidates"]):
        raise ValueError("active-boundary candidate budget drifted")

    tasks = []
    task_keys = []
    for index, candidate in enumerate(retained):
        far = tuple(candidate["far_tap_vector"])
        taps = {
            "zero": (0, 0, 0, 0),
            "inward_50": _inward(far, 0.5),
            "inward_75": _inward(far, 0.75),
            "far": far,
        }
        for role, tap in taps.items():
            task_keys.append((index, role))
            tasks.append((
                f"active_boundary_{index}_{role}",
                tuple(candidate["bus_load_multipliers"]),
                tuple(candidate["pst_branch_indices"]),
                tap,
                float(registration["ac_gate"]["time_limit_seconds"]),
                float(registration["ac_gate"]["relative_gap_tolerance"]),
            ))
    ac_results = parallel_ac_diagnostics(tasks, workers=int(args.workers))
    by_candidate = [{} for _row in retained]
    for (index, role), result in zip(task_keys, ac_results):
        by_candidate[index][role] = result

    candidate_records = []
    gate = registration["ac_gate"]
    for candidate, ac_by_role in zip(retained, by_candidate):
        inward_count = sum(
            _physical(ac_by_role[role])
            for role in ("inward_50", "inward_75")
        )
        metrics = _ac_metrics(case, ac_by_role["zero"], ac_by_role["far"])
        restoration = (
            _zero_infeasible(ac_by_role["zero"])
            and _physical(ac_by_role["far"])
            and metrics["far_maximum_loading_ratio"] is not None
            and metrics["far_maximum_loading_ratio"]
            >= float(gate["minimum_restoration_far_loading_ratio"])
        )
        economic = (
            _physical(ac_by_role["zero"])
            and _physical(ac_by_role["far"])
            and metrics["far_advantage_over_zero"] is not None
            and metrics["far_advantage_over_zero"]
            >= float(gate["minimum_economic_advantage"])
            and metrics["zero_maximum_loading_ratio"]
            >= float(gate["minimum_economic_zero_loading_ratio"])
            and metrics["peak_branch_loading_relief"]
            >= float(gate["minimum_ac_peak_branch_relief"])
        )
        mode = "ECONOMIC" if economic else "RESTORATION" if restoration else None
        candidate_records.append(candidate | metrics | {
            "ac_by_role": ac_by_role,
            "inward_feasible_count": inward_count,
            "ac_gate_mode": mode,
            "ac_gate_pass": (
                mode is not None
                and inward_count >= int(gate["minimum_inward_feasible"])
            ),
        })

    eligible = [row for row in candidate_records if row["ac_gate_pass"]]
    selected = min(
        eligible,
        key=lambda row: (
            0 if row["ac_gate_mode"] == "ECONOMIC" else 1,
            row["positive_load_multiplier_ratio"],
            -row["inward_feasible_count"],
            tuple(row["pst_branch_indices"]),
        ),
        default=None,
    )
    result = {
        "schema_version": "case14_13tap_active_boundary_funnel_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_AC_BOUNDARY_CANDIDATE" if selected is not None else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "dc_profile_count": profile_count,
        "dc_fixed_tap_solve_count": fixed_solve_count,
        "dc_boundary_candidate_count": len(raw_candidates),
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
        "selected_mode": (
            selected["ac_gate_mode"] if selected is not None else None
        ),
        "selected_ratio": (
            selected["positive_load_multiplier_ratio"]
            if selected is not None else None
        ),
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
