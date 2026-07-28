#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_independent_pq_ac_support import parallel_independent_pq_ac
from run_case14_13tap_zero_infeasible_active_p_funnel import (
    _maximum_loading,
    _physical,
    _zero_infeasible,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_ac_directional_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_ac_directional_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _profile_key(row: dict) -> tuple:
    return (
        row["positive_active_multiplier_ratio"],
        tuple(row["recipient_buses"]),
        row["transfer_share"],
        tuple(row["active_load_multipliers"]),
    )


def _select_profile(source: dict) -> dict:
    unique = {}
    for row in source["candidate_records"]:
        key = tuple(float(value) for value in row["active_load_multipliers"])
        unique.setdefault(key, row)
    return min(unique.values(), key=_profile_key)


def _scaled_active(profile: dict, active_scale: float) -> tuple[float, ...]:
    ratio = float(active_scale) / float(profile["load_scale"])
    return tuple(
        ratio * float(value)
        for value in profile["active_load_multipliers"]
    )


def _placement_for_branch(
    branch_index: int,
    cycle_branches: tuple[int, ...],
) -> tuple[int, int, int, int]:
    fillers = tuple(
        value for value in cycle_branches if value != branch_index
    )[:3]
    return (branch_index, *fillers)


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


def _source_scale_row(profile: dict, active_scale: float) -> dict:
    rows = tuple(
        row
        for row in profile["scale_rows"]
        if math.isclose(
            float(row["active_scale"]),
            float(active_scale),
            rel_tol=0.0,
            abs_tol=1e-12,
        )
    )
    if len(rows) != 1:
        raise ValueError("source active-scale row is not unique")
    return rows[0]


def _rank_direction(row: dict) -> tuple:
    stress = row["stress_ac"]
    reference = row["reference_ac"]
    return (
        0 if _physical(stress) else 1,
        (
            float(stress["objective"])
            if _physical(stress)
            else math.inf
        ),
        (
            row["reference_maximum_loading_ratio"]
            if row["reference_maximum_loading_ratio"] is not None
            else math.inf
        ),
        (
            float(reference["objective"])
            if _physical(reference)
            else math.inf
        ),
        row["branch_index"],
        row["tap_sign"],
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 AC finite-difference PST direction screen."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite AC direction screen: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_AC_DIRECTION":
        raise ValueError("case14 AC direction registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    source_path = ROOT / registration["source_result"]["path"]
    if _sha256(source_path) != registration["source_result"]["sha256"]:
        raise ValueError("case14 AC direction source result drifted")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source["status"] != "NO_GO":
        raise ValueError("AC direction screen requires frozen scale NO_GO")
    profile = _select_profile(source)
    gate = registration["ac_gate"]
    cycle_branches = tuple(case14_cycle_branches())
    if len(cycle_branches) != int(registration["cycle_branch_count"]):
        raise ValueError("case14 cycle branch count drifted")

    started = time.perf_counter()
    boundary_tasks = []
    boundary_keys = []
    for active_scale in registration["boundary_scales"]:
        placement = tuple(registration["boundary_probe_placement"])
        boundary_keys.append(float(active_scale))
        boundary_tasks.append(_task(
            f"ac_direction_boundary_{float(active_scale):.4f}",
            profile,
            float(active_scale),
            placement,
            (0, 0, 0, 0),
            gate,
        ))
    boundary_results = parallel_independent_pq_ac(
        boundary_tasks,
        workers=int(args.workers),
    )
    boundary_by_scale = dict(zip(boundary_keys, boundary_results))
    source_stress = float(registration["source_infeasible_scale"])
    source_stress_row = _source_scale_row(profile, source_stress)
    if not _zero_infeasible(source_stress_row["zero"]):
        raise ValueError("registered source stress is not exact zero infeasible")
    infeasible_scales = [
        scale
        for scale, row in boundary_by_scale.items()
        if _zero_infeasible(row)
    ]
    infeasible_scales.append(source_stress)
    selected_stress = min(infeasible_scales)

    direction_tasks = []
    direction_keys = []
    reference_scale = float(registration["reference_scale"])
    for branch_index in cycle_branches:
        placement = _placement_for_branch(branch_index, cycle_branches)
        for sign in (-1, 1):
            tap = (sign, 0, 0, 0)
            for role, active_scale in (
                ("reference", reference_scale),
                ("stress", selected_stress),
            ):
                direction_keys.append((branch_index, sign, role))
                direction_tasks.append(_task(
                    f"ac_direction_b{branch_index}_s{sign}_{role}",
                    profile,
                    active_scale,
                    placement,
                    tap,
                    gate,
                ))
    direction_results = parallel_independent_pq_ac(
        direction_tasks,
        workers=int(args.workers),
    )
    if len(direction_results) != len(direction_keys):
        raise ValueError("AC direction result count drifted")
    by_direction: dict[tuple[int, int], dict[str, dict]] = {}
    for key, result in zip(direction_keys, direction_results):
        branch_index, sign, role = key
        by_direction.setdefault((branch_index, sign), {})[role] = result

    case = load_case14_network()
    direction_records = []
    for (branch_index, sign), by_role in by_direction.items():
        direction_records.append({
            "branch_index": branch_index,
            "tap_sign": sign,
            "placement": list(_placement_for_branch(
                branch_index,
                cycle_branches,
            )),
            "reference_ac": by_role["reference"],
            "stress_ac": by_role["stress"],
            "reference_maximum_loading_ratio": _maximum_loading(
                case,
                by_role["reference"],
            ),
            "stress_maximum_loading_ratio": _maximum_loading(
                case,
                by_role["stress"],
            ),
        })
    ranked = sorted(direction_records, key=_rank_direction)
    selected_directions = []
    seen_branches = set()
    for row in ranked:
        if row["branch_index"] in seen_branches:
            continue
        seen_branches.add(row["branch_index"])
        selected_directions.append(row)
        if len(selected_directions) == 4:
            break
    if len(selected_directions) != 4:
        raise ValueError("failed to select four distinct AC PST directions")
    selected_placement = tuple(
        int(row["branch_index"]) for row in selected_directions
    )
    selected_signs = tuple(
        int(row["tap_sign"]) for row in selected_directions
    )

    combination_tasks = []
    combination_keys = []
    for width in registration["combination_widths"]:
        for amplitude in registration["tap_amplitudes"]:
            tap = tuple(
                selected_signs[index] * int(amplitude)
                if index < int(width)
                else 0
                for index in range(4)
            )
            combination_keys.append((int(width), int(amplitude), tap))
            combination_tasks.append(_task(
                f"ac_direction_w{int(width)}_a{int(amplitude)}",
                profile,
                selected_stress,
                selected_placement,
                tap,
                gate,
            ))
    combination_results = parallel_independent_pq_ac(
        combination_tasks,
        workers=int(args.workers),
    )
    by_combination = {
        (width, amplitude): (tap, result)
        for (width, amplitude, tap), result in zip(
            combination_keys,
            combination_results,
        )
    }

    combination_records = []
    for (width, amplitude), (tap, result) in by_combination.items():
        inward_amplitudes = frozenset((
            int(round(0.5 * amplitude)),
            int(round(0.75 * amplitude)),
        ))
        inward = [
            by_combination[(width, inward_amplitude)][1]
            for inward_amplitude in inward_amplitudes
            if inward_amplitude >= 1
            and (width, inward_amplitude) in by_combination
            and _physical(by_combination[(width, inward_amplitude)][1])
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
        passed = (
            amplitude >= int(gate["minimum_far_tap_steps"])
            and _physical(result)
            and len(inward) >= int(gate["minimum_inward_feasible"])
            and loading is not None
            and loading >= float(gate["minimum_far_loading_ratio"])
            and advantage is not None
            and advantage >= float(gate["minimum_far_over_inward_advantage"])
        )
        combination_records.append({
            "width": width,
            "amplitude": amplitude,
            "tap_vector": list(tap),
            "ac": result,
            "inward_feasible_count": len(inward),
            "best_inward_objective": best_inward,
            "far_over_best_inward_advantage": advantage,
            "maximum_loading_ratio": loading,
            "passed": passed,
        })

    worker_failures = sum(
        row["worker_error"] is not None
        for row in (
            *boundary_results,
            *direction_results,
            *combination_results,
        )
    )
    passing = [row for row in combination_records if row["passed"]]
    selected = min(
        passing,
        key=lambda row: (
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
            "case14_13tap_zero_infeasible_ac_directional_training_v1"
        ),
        "status": status,
        "zero_tap_feasibility_required": False,
        "selected_profile": {
            key: profile[key]
            for key in (
                "recipient_buses",
                "transfer_share",
                "load_scale",
                "active_load_multipliers",
                "positive_active_multiplier_ratio",
            )
        },
        "reference_scale": reference_scale,
        "selected_zero_infeasible_scale": selected_stress,
        "boundary_results": {
            str(scale): row
            for scale, row in boundary_by_scale.items()
        },
        "direction_records": direction_records,
        "selected_directions": selected_directions,
        "selected_placement": list(selected_placement),
        "selected_signs": list(selected_signs),
        "combination_records": combination_records,
        "selected_candidate": selected,
        "boundary_ac_call_count": len(boundary_results),
        "direction_ac_call_count": len(direction_results),
        "combination_ac_call_count": len(combination_results),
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
        "selected_zero_infeasible_scale": selected_stress,
        "selected_placement": list(selected_placement),
        "selected_signs": list(selected_signs),
        "worker_failure_count": worker_failures,
        "selected_candidate": selected,
    }, indent=2, default=str))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
