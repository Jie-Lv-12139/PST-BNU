#!/usr/bin/env python3
from __future__ import annotations

import json
import time
from pathlib import Path

from case14_ac_sensitivity_support import parallel_ac_diagnostics
from case14_dc_congestion_support import solve_dc_opf, total_preserving_transfer
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network
from run_case14_13tap_active_boundary_funnel import _ac_metrics
from run_case14_13tap_active_congestion_funnel import (
    _inward,
    _physical,
    _ratio,
    _sha256,
    _zero_infeasible,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_low_q_corridor_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_low_q_corridor_ac_training_v1.json"
)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 low-reactive local-corridor AC funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite low-Q corridor funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_LOW_Q_CORRIDOR_AC":
        raise ValueError("case14 low-Q corridor registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    case = load_case14_network()
    branches = tuple(registration["pst_branch_indices"])
    far_tap = tuple(registration["far_tap_vector"])
    started = time.perf_counter()
    candidates = []
    for profile in registration["profiles"]:
        base = total_preserving_transfer(
            case,
            recipient_buses=profile["recipient_buses"],
            transfer_share=float(profile["transfer_share"]),
        )
        factors = tuple(float(profile["load_scale"]) * value for value in base)
        zero_dc = solve_dc_opf(case, factors)
        far_dc = solve_dc_opf(
            case,
            factors,
            phase_bounds_deg={
                index: (2.5 * value, 2.5 * value)
                for index, value in zip(branches, far_tap)
            },
        )
        if zero_dc.status != "OPTIMAL" or far_dc.status != "OPTIMAL":
            raise ValueError(f"registered DC profile is not feasible: {profile['name']}")
        relief = zero_dc.maximum_loading_ratio - far_dc.maximum_loading_ratio
        if (
            zero_dc.maximum_loading_ratio
            < float(registration["dc_gate"]["minimum_zero_loading_ratio"])
            or relief < float(registration["dc_gate"]["minimum_loading_relief"])
        ):
            raise ValueError(f"registered DC profile lost its gate: {profile['name']}")
        candidates.append({
            "name": profile["name"],
            "role": profile["role"],
            "recipient_buses": list(profile["recipient_buses"]),
            "transfer_share": float(profile["transfer_share"]),
            "load_scale": float(profile["load_scale"]),
            "bus_load_multipliers": list(factors),
            "positive_load_multiplier_ratio": _ratio(case, factors),
            "pst_branch_indices": list(branches),
            "far_tap_vector": list(far_tap),
            "zero_dc_maximum_loading_ratio": zero_dc.maximum_loading_ratio,
            "far_dc_maximum_loading_ratio": far_dc.maximum_loading_ratio,
            "dc_loading_relief": relief,
        })

    tasks = []
    task_keys = []
    for index, candidate in enumerate(candidates):
        taps = {
            "zero": (0, 0, 0, 0),
            "inward_50": _inward(far_tap, 0.5),
            "inward_75": _inward(far_tap, 0.75),
            "far": far_tap,
        }
        for role, tap in taps.items():
            task_keys.append((index, role))
            tasks.append((
                f"low_q_{candidate['name']}_{role}",
                tuple(candidate["bus_load_multipliers"]),
                branches,
                tap,
                float(registration["ac_gate"]["time_limit_seconds"]),
                float(registration["ac_gate"]["relative_gap_tolerance"]),
            ))
    ac_results = parallel_ac_diagnostics(tasks, workers=int(args.workers))
    by_candidate = [{} for _row in candidates]
    for (index, role), result in zip(task_keys, ac_results):
        by_candidate[index][role] = result

    gate = registration["ac_gate"]
    records = []
    for candidate, ac_by_role in zip(candidates, by_candidate):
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
        records.append(candidate | metrics | {
            "ac_by_role": ac_by_role,
            "inward_feasible_count": inward_count,
            "ac_gate_mode": mode,
            "ac_gate_pass": (
                mode is not None
                and inward_count >= int(gate["minimum_inward_feasible"])
            ),
        })

    eligible = [row for row in records if row["ac_gate_pass"]]
    selected = min(
        eligible,
        key=lambda row: (
            0 if row["ac_gate_mode"] == "ECONOMIC" else 1,
            -(
                row["far_advantage_over_zero"]
                if row["far_advantage_over_zero"] is not None else 0.0
            ),
            row["positive_load_multiplier_ratio"],
            0 if row["role"] == "BOUNDARY" else 1,
        ),
        default=None,
    )
    result = {
        "schema_version": "case14_13tap_low_q_corridor_ac_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_LOW_Q_AC_CANDIDATE" if selected is not None else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profile_count": len(candidates),
        "ac_call_count": len(tasks),
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in ac_results
        ),
        "candidate_records": records,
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
        "profile_count": len(candidates),
        "ac_call_count": len(tasks),
        "worker_failure_count": result["worker_failure_count"],
        "selected_name": selected["name"] if selected is not None else None,
        "selected_mode": (
            selected["ac_gate_mode"] if selected is not None else None
        ),
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
