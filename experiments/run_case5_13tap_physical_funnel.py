#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case5_13tap_ac_support import (
    build_case5_13tap_study,
    parallel_case5_ac,
)
from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT / "experiments" / "case5_13tap_physical_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case5_13tap_physical_funnel_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _physical(row: dict) -> bool:
    return row["physical_status"] == "PASS" and row["objective"] is not None


def _maximum_loading(study, row: dict) -> float | None:
    if not row["branch_from_mva"] or not row["branch_to_mva"]:
        return None
    return max(
        (
            max(
                abs(float(row["branch_from_mva"][index])),
                abs(float(row["branch_to_mva"][index])),
            )
            / branch.rate_a_mva
            for index, branch in enumerate(study.network.branches)
            if branch.status > 0 and branch.rate_a_mva > 0.0
        ),
        default=0.0,
    )


def _maximum_flow_change(zero: dict, row: dict) -> float | None:
    if not _physical(zero) or not _physical(row):
        return None
    return max(
        (
            abs(
                abs(float(row["branch_from_mva"][index]))
                - abs(float(zero["branch_from_mva"][index]))
            ),
            abs(
                abs(float(row["branch_to_mva"][index]))
                - abs(float(zero["branch_to_mva"][index]))
            ),
        )
        for index in range(len(zero["branch_from_mva"]))
    )


def _direction_tap(direction, amplitude: int) -> tuple[int, ...]:
    return tuple(int(value) * int(amplitude) for value in direction)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case5 four-PST 13-position original-AC physical funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite case5 physical funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_AC_FUNNEL":
        raise ValueError("case5 physical funnel registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    prior_path = ROOT / registration["prior_direction_source"]["path"]
    if _sha256(prior_path) != registration["prior_direction_source"]["sha256"]:
        raise ValueError("case5 prior direction source drifted")

    placement = tuple(int(value) for value in registration["placement"])
    directions = tuple(
        tuple(int(value) for value in row)
        for row in registration["directions"]
    )
    amplitudes = tuple(int(value) for value in registration["amplitudes"])
    gate = registration["ac_gate"]
    study = build_case5_13tap_study(placement)
    tasks = [(
        "case5_zero",
        placement,
        (0, 0, 0, 0),
        float(gate["time_limit_seconds"]),
        float(gate["relative_gap_tolerance"]),
    )]
    keys = [("zero", 0)]
    for direction_index, direction in enumerate(directions):
        for amplitude in amplitudes:
            tap = _direction_tap(direction, amplitude)
            keys.append((direction_index, amplitude))
            tasks.append((
                f"case5_d{direction_index}_a{amplitude}",
                placement,
                tap,
                float(gate["time_limit_seconds"]),
                float(gate["relative_gap_tolerance"]),
            ))
    started = time.perf_counter()
    results = parallel_case5_ac(tasks, workers=int(args.workers))
    if len(results) != len(keys):
        raise ValueError("case5 physical funnel result count drifted")
    by_key = dict(zip(keys, results))
    zero = by_key[("zero", 0)]

    records = []
    for direction_index, direction in enumerate(directions):
        for amplitude in amplitudes:
            row = by_key[(direction_index, amplitude)]
            inward_amplitudes = frozenset((
                int(round(0.5 * amplitude)),
                int(round(0.75 * amplitude)),
            ))
            inward = [
                by_key[(direction_index, inward_amplitude)]
                for inward_amplitude in inward_amplitudes
                if inward_amplitude >= 1
                and (direction_index, inward_amplitude) in by_key
                and _physical(by_key[(direction_index, inward_amplitude)])
            ]
            best_inward = min(
                (float(value["objective"]) for value in inward),
                default=None,
            )
            zero_improvement = (
                (float(zero["objective"]) - float(row["objective"]))
                / float(zero["objective"])
                if _physical(zero) and _physical(row)
                else None
            )
            inward_advantage = (
                (best_inward - float(row["objective"])) / best_inward
                if best_inward is not None and _physical(row)
                else None
            )
            loading = _maximum_loading(study, row)
            flow_change = _maximum_flow_change(zero, row)
            passed = (
                amplitude >= int(gate["minimum_far_tap_steps"])
                and _physical(zero)
                and _physical(row)
                and len(inward) >= int(gate["minimum_inward_feasible"])
                and zero_improvement is not None
                and zero_improvement >= float(
                    gate["minimum_zero_to_far_improvement"]
                )
                and inward_advantage is not None
                and inward_advantage >= float(
                    gate["minimum_far_over_inward_advantage"]
                )
                and loading is not None
                and loading >= float(gate["minimum_far_loading_ratio"])
                and flow_change is not None
                and flow_change >= float(gate["minimum_flow_change_mva"])
            )
            records.append({
                "direction_index": direction_index,
                "direction": list(direction),
                "amplitude": amplitude,
                "tap_vector": list(_direction_tap(direction, amplitude)),
                "ac": row,
                "zero_to_far_improvement": zero_improvement,
                "inward_feasible_count": len(inward),
                "best_inward_objective": best_inward,
                "far_over_best_inward_advantage": inward_advantage,
                "maximum_loading_ratio": loading,
                "maximum_absolute_flow_change_mva": flow_change,
                "passed": passed,
            })

    worker_failures = sum(
        row["worker_error"] is not None for row in results
    )
    passing = [row for row in records if row["passed"]]
    selected = min(
        passing,
        key=lambda row: (
            float(row["ac"]["objective"]),
            -row["zero_to_far_improvement"],
            -row["far_over_best_inward_advantage"],
            row["direction_index"],
            row["amplitude"],
        ),
        default=None,
    )
    status = (
        "GO_STRICT_ORDER2_ROOT"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case5_13tap_physical_funnel_training_v1",
        "status": status,
        "scientific_scope": "TRAINING_ONLY_BASE_CASE_ORIGINAL_AC",
        "tap_domain": {
            "pst_count": 4,
            "positions_per_pst": 13,
            "step_degrees": 2.5,
            "range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 28561,
            "cartesian_domain_expanded": False,
        },
        "placement": list(placement),
        "pst_on_cycle": True,
        "zero_ac": zero,
        "candidate_records": records,
        "selected_candidate": selected,
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "runtime_seconds": time.perf_counter() - started,
        "prior_direction_source": registration["prior_direction_source"],
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(artifact, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "output": str(output),
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "selected_candidate": selected,
    }, indent=2, default=str))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
