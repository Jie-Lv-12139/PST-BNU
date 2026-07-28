#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from case14_independent_pq_ac_support import parallel_independent_pq_ac
from run_case14_13tap_zero_infeasible_ac_directional_screen import (
    _maximum_loading,
    _physical,
    _scaled_active,
    _zero_infeasible,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_ac_threshold_ladder_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_ac_threshold_ladder_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _task(name, profile, active_scale, placement, tap, gate):
    active = _scaled_active(profile, active_scale)
    return (
        name,
        active,
        (1.0,) * len(active),
        tuple(placement),
        tuple(tap),
        float(gate["time_limit_seconds"]),
        float(gate["relative_gap_tolerance"]),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 fixed-direction fine AC threshold ladder."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite AC threshold ladder: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_AC_THRESHOLD":
        raise ValueError("case14 AC threshold registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    source_path = ROOT / registration["source_result"]["path"]
    if _sha256(source_path) != registration["source_result"]["sha256"]:
        raise ValueError("case14 AC threshold source result drifted")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source["status"] != "NO_GO":
        raise ValueError("AC threshold ladder requires directional NO_GO")

    profile = source["selected_profile"]
    placement = tuple(int(value) for value in source["selected_placement"])
    combinations = {
        (int(row["width"]), int(row["amplitude"])): tuple(
            int(value) for value in row["tap_vector"]
        )
        for row in source["combination_records"]
    }
    expected_count = int(registration["combination_count"])
    if len(combinations) != expected_count:
        raise ValueError("AC threshold combination count drifted")
    scales = tuple(float(value) for value in registration["active_scales"])
    gate = registration["ac_gate"]

    tasks = []
    task_keys = []
    started = time.perf_counter()
    for active_scale in scales:
        task_keys.append((active_scale, 0, 0))
        tasks.append(_task(
            f"ac_threshold_{active_scale:.4f}_zero",
            profile,
            active_scale,
            placement,
            (0, 0, 0, 0),
            gate,
        ))
        for (width, amplitude), tap in combinations.items():
            task_keys.append((active_scale, width, amplitude))
            tasks.append(_task(
                f"ac_threshold_{active_scale:.4f}_w{width}_a{amplitude}",
                profile,
                active_scale,
                placement,
                tap,
                gate,
            ))
    results = parallel_independent_pq_ac(tasks, workers=int(args.workers))
    if len(results) != len(task_keys):
        raise ValueError("AC threshold result count drifted")
    by_key = dict(zip(task_keys, results))

    case = load_case14_network()
    scale_records = []
    passing = []
    for active_scale in scales:
        zero = by_key[(active_scale, 0, 0)]
        combination_records = []
        for (width, amplitude), tap in combinations.items():
            result = by_key[(active_scale, width, amplitude)]
            inward_amplitudes = frozenset((
                int(round(0.5 * amplitude)),
                int(round(0.75 * amplitude)),
            ))
            inward = [
                by_key[(active_scale, width, inward_amplitude)]
                for inward_amplitude in inward_amplitudes
                if inward_amplitude >= 1
                and (width, inward_amplitude) in combinations
                and _physical(
                    by_key[(active_scale, width, inward_amplitude)]
                )
            ]
            best_inward = min(
                (float(row["objective"]) for row in inward),
                default=None,
            )
            advantage = (
                (best_inward - float(result["objective"])) / best_inward
                if best_inward is not None and _physical(result)
                else None
            )
            loading = _maximum_loading(case, result)
            restoration = _zero_infeasible(zero) and _physical(result)
            passed = (
                restoration
                and amplitude >= int(gate["minimum_far_tap_steps"])
                and len(inward) >= int(gate["minimum_inward_feasible"])
                and loading is not None
                and loading >= float(gate["minimum_far_loading_ratio"])
                and advantage is not None
                and advantage >= float(
                    gate["minimum_far_over_inward_advantage"]
                )
            )
            record = {
                "active_scale": active_scale,
                "width": width,
                "amplitude": amplitude,
                "tap_vector": list(tap),
                "ac": result,
                "zero_infeasible_far_physical": restoration,
                "inward_feasible_count": len(inward),
                "best_inward_objective": best_inward,
                "far_over_best_inward_advantage": advantage,
                "maximum_loading_ratio": loading,
                "passed": passed,
            }
            combination_records.append(record)
            if passed:
                passing.append(record)
        scale_records.append({
            "active_scale": active_scale,
            "zero_ac": zero,
            "combination_records": combination_records,
        })

    worker_failures = sum(
        row["worker_error"] is not None for row in results
    )
    selected = min(
        passing,
        key=lambda row: (
            -row["active_scale"],
            float(row["ac"]["objective"]),
            -row["far_over_best_inward_advantage"],
            row["width"],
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
        "schema_version": (
            "case14_13tap_zero_infeasible_ac_threshold_ladder_training_v1"
        ),
        "status": status,
        "zero_tap_feasibility_required": False,
        "selected_profile": profile,
        "selected_placement": list(placement),
        "selected_signs": source["selected_signs"],
        "active_scales": list(scales),
        "scale_records": scale_records,
        "selected_candidate": selected,
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "runtime_seconds": time.perf_counter() - started,
        "source_result": registration["source_result"],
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
