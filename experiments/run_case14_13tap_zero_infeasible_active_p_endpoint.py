#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from case14_independent_pq_ac_support import parallel_independent_pq_ac
from run_case14_13tap_zero_infeasible_active_p_funnel import (
    _inward,
    _maximum_loading,
    _physical,
    _reactive_factors,
    _zero_infeasible,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_endpoint_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_endpoint_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _unique_candidates(source: dict) -> tuple[dict, ...]:
    candidates = []
    seen = set()
    for row in source["candidate_records"]:
        key = (
            tuple(row["active_load_multipliers"]),
            tuple(row["pst_branch_indices"]),
            tuple(row["far_tap_vector"]),
        )
        if key in seen:
            continue
        seen.add(key)
        candidates.append({
            name: row[name]
            for name in (
                "recipient_buses",
                "transfer_share",
                "load_scale",
                "active_load_multipliers",
                "positive_active_multiplier_ratio",
                "pst_branch_indices",
                "far_tap_vector",
                "fixed_dc_maximum_loading_ratio",
            )
        })
    return tuple(candidates)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 active-P reactive-elasticity endpoint bracket."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite endpoint bracket: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_AC_ENDPOINT":
        raise ValueError("case14 active-P endpoint registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    source_path = ROOT / registration["source_result"]["path"]
    if _sha256(source_path) != registration["source_result"]["sha256"]:
        raise ValueError("case14 active-P source result drifted")
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source["status"] != "NO_GO":
        raise ValueError("endpoint bracket requires the frozen NO_GO source")
    candidates = _unique_candidates(source)
    if len(candidates) != registration["candidate_count"]:
        raise ValueError("active-P endpoint candidate count drifted")

    gate = registration["ac_gate"]
    tasks = []
    task_keys = []
    started = time.perf_counter()
    for candidate_index, candidate in enumerate(candidates):
        far = tuple(int(value) for value in candidate["far_tap_vector"])
        taps = {
            "zero": (0, 0, 0, 0),
            "inward_50": _inward(far, 0.5),
            "inward_75": _inward(far, 0.75),
            "far": far,
        }
        active = tuple(candidate["active_load_multipliers"])
        for elasticity in gate["reactive_elasticities"]:
            reactive = _reactive_factors(active, float(elasticity))
            for role, tap in taps.items():
                task_keys.append((candidate_index, float(elasticity), role))
                tasks.append((
                    f"active_p_endpoint_{candidate_index}_"
                    f"e{float(elasticity):.2f}_{role}",
                    active,
                    reactive,
                    tuple(candidate["pst_branch_indices"]),
                    tap,
                    float(gate["time_limit_seconds"]),
                    float(gate["relative_gap_tolerance"]),
                ))
    results = parallel_independent_pq_ac(tasks, workers=int(args.workers))
    if len(results) != len(task_keys):
        raise ValueError("active-P endpoint AC result count drifted")

    grouped: dict[tuple[int, float], dict[str, dict]] = {}
    for key, result in zip(task_keys, results):
        candidate_index, elasticity, role = key
        grouped.setdefault((candidate_index, elasticity), {})[role] = result

    case = load_case14_network()
    records = []
    for (candidate_index, elasticity), ac_by_role in grouped.items():
        candidate = candidates[candidate_index]
        inward = [
            ac_by_role[role]
            for role in ("inward_50", "inward_75")
            if _physical(ac_by_role[role])
        ]
        best_inward = min(
            (float(row["objective"]) for row in inward),
            default=None,
        )
        far_objective = ac_by_role["far"]["objective"]
        advantage = (
            (best_inward - float(far_objective)) / best_inward
            if best_inward is not None and _physical(ac_by_role["far"])
            else None
        )
        far_loading = _maximum_loading(case, ac_by_role["far"])
        passed = (
            _zero_infeasible(ac_by_role["zero"])
            and _physical(ac_by_role["far"])
            and len(inward) >= int(gate["minimum_inward_feasible"])
            and far_loading is not None
            and far_loading >= float(gate["minimum_far_loading_ratio"])
            and advantage is not None
            and advantage >= float(gate["minimum_far_over_inward_advantage"])
        )
        records.append({
            **candidate,
            "reactive_elasticity": elasticity,
            "reactive_load_multipliers": list(_reactive_factors(
                candidate["active_load_multipliers"],
                elasticity,
            )),
            "ac_by_role": ac_by_role,
            "inward_feasible_count": len(inward),
            "best_inward_objective": best_inward,
            "far_over_best_inward_advantage": advantage,
            "far_maximum_loading_ratio": far_loading,
            "passed": passed,
        })

    passing = [row for row in records if row["passed"]]
    selected = min(
        passing,
        key=lambda row: (
            -row["reactive_elasticity"],
            row["positive_active_multiplier_ratio"],
            -row["far_over_best_inward_advantage"],
            tuple(row["pst_branch_indices"]),
        ),
        default=None,
    )
    worker_failures = sum(row["worker_error"] is not None for row in results)
    status = (
        "GO_STRICT_ORDER2_ROOT"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": (
            "case14_13tap_zero_infeasible_active_p_endpoint_training_v1"
        ),
        "status": status,
        "zero_tap_feasibility_required": False,
        "candidate_count": len(candidates),
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "candidate_records": records,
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
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "selected_candidate": selected,
    }, indent=2, default=str))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
