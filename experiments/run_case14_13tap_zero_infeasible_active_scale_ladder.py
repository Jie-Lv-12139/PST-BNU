#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from case14_independent_pq_ac_support import parallel_independent_pq_ac
from run_case14_13tap_zero_infeasible_active_p_endpoint import (
    _unique_candidates,
)
from run_case14_13tap_zero_infeasible_active_p_funnel import (
    _inward,
    _maximum_loading,
    _physical,
    _zero_infeasible,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_scale_ladder_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_active_scale_ladder_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scaled_active(candidate: dict, active_scale: float) -> tuple[float, ...]:
    ratio = float(active_scale) / float(candidate["load_scale"])
    return tuple(
        ratio * float(value)
        for value in candidate["active_load_multipliers"]
    )


def _task(
    name,
    candidate,
    active_scale,
    tap,
    gate,
):
    active = _scaled_active(candidate, active_scale)
    return (
        name,
        active,
        (1.0,) * len(active),
        tuple(candidate["pst_branch_indices"]),
        tuple(tap),
        float(gate["time_limit_seconds"]),
        float(gate["relative_gap_tolerance"]),
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 zero/far original-AC active-scale ladder."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite active-scale ladder: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_AC_SCALE_LADDER":
        raise ValueError("case14 active-scale registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    source_path = ROOT / registration["source_result"]["path"]
    if _sha256(source_path) != registration["source_result"]["sha256"]:
        raise ValueError("case14 active-scale source result drifted")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source["status"] != "NO_GO":
        raise ValueError("active-scale ladder requires frozen endpoint NO_GO")
    candidates = _unique_candidates(source)
    if len(candidates) != int(registration["candidate_count"]):
        raise ValueError("active-scale candidate count drifted")

    gate = registration["ac_gate"]
    scales = tuple(float(value) for value in registration["active_scales"])
    started = time.perf_counter()
    stage1_tasks = []
    stage1_keys = []
    for candidate_index, candidate in enumerate(candidates):
        far = tuple(int(value) for value in candidate["far_tap_vector"])
        for active_scale in scales:
            for role, tap in (("zero", (0, 0, 0, 0)), ("far", far)):
                stage1_keys.append((candidate_index, active_scale, role))
                stage1_tasks.append(_task(
                    f"active_scale_{candidate_index}_{active_scale:.2f}_{role}",
                    candidate,
                    active_scale,
                    tap,
                    gate,
                ))
    stage1_results = parallel_independent_pq_ac(
        stage1_tasks,
        workers=int(args.workers),
    )
    if len(stage1_results) != len(stage1_keys):
        raise ValueError("active-scale stage-1 result count drifted")
    worker_failures = sum(
        row["worker_error"] is not None for row in stage1_results
    )
    stage1: dict[tuple[int, float], dict[str, dict]] = {}
    for key, result in zip(stage1_keys, stage1_results):
        candidate_index, active_scale, role = key
        stage1.setdefault((candidate_index, active_scale), {})[role] = result

    restoration_rows = []
    if worker_failures == 0:
        for candidate_index, candidate in enumerate(candidates):
            eligible = [
                active_scale
                for active_scale in scales
                if _zero_infeasible(stage1[(candidate_index, active_scale)]["zero"])
                and _physical(stage1[(candidate_index, active_scale)]["far"])
            ]
            if eligible:
                restoration_rows.append((
                    candidate_index,
                    max(eligible),
                    candidate,
                ))

    stage2_tasks = []
    stage2_keys = []
    for candidate_index, active_scale, candidate in restoration_rows:
        far = tuple(int(value) for value in candidate["far_tap_vector"])
        for role, tap in (
            ("inward_50", _inward(far, 0.5)),
            ("inward_75", _inward(far, 0.75)),
        ):
            stage2_keys.append((candidate_index, active_scale, role))
            stage2_tasks.append(_task(
                f"active_scale_{candidate_index}_{active_scale:.2f}_{role}",
                candidate,
                active_scale,
                tap,
                gate,
            ))
    stage2_results = parallel_independent_pq_ac(
        stage2_tasks,
        workers=int(args.workers),
    )
    if len(stage2_results) != len(stage2_keys):
        raise ValueError("active-scale stage-2 result count drifted")
    worker_failures += sum(
        row["worker_error"] is not None for row in stage2_results
    )
    stage2: dict[tuple[int, float], dict[str, dict]] = {}
    for key, result in zip(stage2_keys, stage2_results):
        candidate_index, active_scale, role = key
        stage2.setdefault((candidate_index, active_scale), {})[role] = result

    case = load_case14_network()
    candidate_records = []
    for candidate_index, candidate in enumerate(candidates):
        scale_rows = []
        for active_scale in scales:
            ac_by_role = stage1[(candidate_index, active_scale)]
            scale_rows.append({
                "active_scale": active_scale,
                "zero": ac_by_role["zero"],
                "far": ac_by_role["far"],
                "zero_infeasible_far_physical": (
                    _zero_infeasible(ac_by_role["zero"])
                    and _physical(ac_by_role["far"])
                ),
            })
        selected_scale = next(
            (
                row[1]
                for row in restoration_rows
                if row[0] == candidate_index
            ),
            None,
        )
        inward_by_role = (
            stage2[(candidate_index, selected_scale)]
            if selected_scale is not None
            else {}
        )
        inward = [
            row
            for row in inward_by_role.values()
            if _physical(row)
        ]
        best_inward = min(
            (float(row["objective"]) for row in inward),
            default=None,
        )
        far = (
            stage1[(candidate_index, selected_scale)]["far"]
            if selected_scale is not None
            else None
        )
        advantage = (
            (best_inward - float(far["objective"])) / best_inward
            if best_inward is not None and far is not None and _physical(far)
            else None
        )
        far_loading = (
            _maximum_loading(case, far) if far is not None else None
        )
        passed = (
            selected_scale is not None
            and len(inward) >= int(gate["minimum_inward_feasible"])
            and far_loading is not None
            and far_loading >= float(gate["minimum_far_loading_ratio"])
            and advantage is not None
            and advantage >= float(gate["minimum_far_over_inward_advantage"])
        )
        candidate_records.append({
            **candidate,
            "scale_rows": scale_rows,
            "selected_restoration_scale": selected_scale,
            "inward_by_role": inward_by_role,
            "inward_feasible_count": len(inward),
            "best_inward_objective": best_inward,
            "far_over_best_inward_advantage": advantage,
            "far_maximum_loading_ratio": far_loading,
            "passed": passed,
        })

    passing = [row for row in candidate_records if row["passed"]]
    selected = max(
        passing,
        key=lambda row: (
            row["selected_restoration_scale"],
            -row["positive_active_multiplier_ratio"],
            row["far_over_best_inward_advantage"],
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
            "case14_13tap_zero_infeasible_active_scale_ladder_training_v1"
        ),
        "status": status,
        "zero_tap_feasibility_required": False,
        "reactive_load_policy": "fixed_original_q_eta_0",
        "active_scales": list(scales),
        "candidate_count": len(candidates),
        "stage1_ac_call_count": len(stage1_results),
        "stage2_ac_call_count": len(stage2_results),
        "worker_failure_count": worker_failures,
        "candidate_records": candidate_records,
        "selected_candidate": selected,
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
        "candidate_count": len(candidates),
        "stage1_ac_call_count": len(stage1_results),
        "stage2_ac_call_count": len(stage2_results),
        "worker_failure_count": worker_failures,
        "selected_candidate": selected,
    }, indent=2, default=str))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
