#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from case14_independent_pq_ac_support import parallel_independent_pq_ac
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    load_case14_network,
)
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    solve_factorized_master,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_q14_ac_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_q14_ac_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _zero_exact_infeasible(row: dict[str, object]) -> bool:
    return (
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def _physical(row: dict[str, object], gap_tolerance: float) -> bool:
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap_tolerance + 1e-6
        and row["worker_error"] is None
    )


def _early_master_taps(count: int) -> tuple[tuple[int, ...], ...]:
    study = build_case14_study((0, 1, 2, 7))
    workspace = FactorizedMasterWorkspace(study, 0.0)
    excluded: list[tuple[int, ...]] = []
    taps = []
    for _index in range(count):
        master = solve_factorized_master(
            study,
            (),
            0.0,
            excluded_tap_vectors=tuple(excluded),
            workspace=workspace,
        )
        if master.status != "optimal":
            raise ValueError("factorized early-master sequence became infeasible")
        taps.append(master.selected_tap_vector)
        excluded.append(master.selected_tap_vector)
    return tuple(taps)


def _maximum_loading(case, row: dict[str, object]) -> float | None:
    branch_from = row["branch_from_mva"]
    branch_to = row["branch_to_mva"]
    if not branch_from or not branch_to:
        return None
    return max(
        max(
            abs(float(branch_from[index])),
            abs(float(branch_to[index])),
        )
        / branch.rate_a_mva
        for index, branch in enumerate(case.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Run the frozen case14 Q14 zero-infeasible AC funnel."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite Q14 AC funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC":
        raise ValueError("case14 Q14 registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    branches = tuple(registration["pst"]["branch_indices"])
    far_tap = tuple(registration["stage1"]["far_tap_vector"])
    p_factors = (1.0,) * 14
    solver = registration["solver"]
    gap_tolerance = float(solver["relative_gap_tolerance"])
    tasks = []
    keys = []
    for q14_factor in registration["stage1"]["q14_factors"]:
        q_factors = tuple(
            float(q14_factor) if index == 13 else 1.0
            for index in range(14)
        )
        for role, tap in (("zero", ZERO), ("far", far_tap)):
            keys.append((float(q14_factor), role, tap))
            tasks.append((
                f"q14_{float(q14_factor):.2f}_{role}",
                p_factors,
                q_factors,
                branches,
                tap,
                float(solver["time_limit_seconds"]),
                gap_tolerance,
            ))

    started = time.perf_counter()
    stage1_rows = parallel_independent_pq_ac(
        tuple(tasks),
        workers=int(args.workers),
    )
    if len(stage1_rows) != len(keys):
        raise ValueError("case14 Q14 stage-one result count drifted")
    by_key = {key: row for key, row in zip(keys, stage1_rows)}
    stage1_records = []
    for q14_factor in registration["stage1"]["q14_factors"]:
        factor = float(q14_factor)
        zero = by_key[(factor, "zero", ZERO)]
        far = by_key[(factor, "far", far_tap)]
        loading = _maximum_loading(load_case14_network(), far)
        stage1_records.append({
            "q14_factor": factor,
            "zero_ac": zero,
            "far_ac": far,
            "far_maximum_loading_ratio": loading,
            "restoration_pass": (
                _zero_exact_infeasible(zero)
                and _physical(far, gap_tolerance)
                and loading is not None
                and loading
                >= float(registration["stage1"]["minimum_far_loading_ratio"])
            ),
        })
    restoration_rows = [
        row for row in stage1_records if row["restoration_pass"]
    ]
    selected_stage1 = (
        min(restoration_rows, key=lambda row: float(row["q14_factor"]))
        if restoration_rows else None
    )
    checkpoint: dict[str, object] = {
        "schema_version": (
            "case14_13tap_zero_infeasible_q14_ac_training_v1"
        ),
        "status": "PARTIAL_RUNNING_TRAINING_ONLY",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "stage1_ac_call_count": len(stage1_rows),
        "stage1_records": stage1_records,
        "selected_stage1": (
            None
            if selected_stage1 is None
            else {"q14_factor": selected_stage1["q14_factor"]}
        ),
        "stage2_new_ac_call_count": 0,
        "stage2_record": None,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in stage1_rows
        ),
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
    }
    _write(output, checkpoint)

    if selected_stage1 is not None:
        factor = float(selected_stage1["q14_factor"])
        q_factors = tuple(
            factor if index == 13 else 1.0 for index in range(14)
        )
        path_taps = tuple(
            tuple(row) for row in registration["stage2"]["directional_path"]
        )
        early_taps = _early_master_taps(
            int(registration["stage2"]["early_master_sequence_length"]) + 1
        )[1:]
        taps = tuple(dict.fromkeys((*path_taps, *early_taps)))
        inherited = {far_tap: selected_stage1["far_ac"]}
        missing = tuple(tap for tap in taps if tap not in inherited)
        stage2_tasks = tuple(
            (
                f"q14_{factor:.2f}_stage2_{index:02d}",
                p_factors,
                q_factors,
                branches,
                tap,
                float(solver["time_limit_seconds"]),
                gap_tolerance,
            )
            for index, tap in enumerate(missing)
        )
        new_rows = parallel_independent_pq_ac(
            stage2_tasks,
            workers=int(args.workers),
        )
        by_tap = {**inherited, **dict(zip(missing, new_rows))}
        physical_taps = [
            tap for tap in taps if _physical(by_tap[tap], gap_tolerance)
        ]
        physical_near = [
            tap for tap in physical_taps if max(map(abs, tap)) < 4
        ]
        physical_far = [
            tap for tap in physical_taps if max(map(abs, tap)) >= 4
        ]
        best_near = min(
            physical_near,
            key=lambda tap: float(by_tap[tap]["objective"]),
            default=None,
        )
        best_far = min(
            physical_far,
            key=lambda tap: float(by_tap[tap]["objective"]),
            default=None,
        )
        advantage = (
            (
                float(by_tap[best_near]["objective"])
                - float(by_tap[best_far]["objective"])
            )
            / abs(float(by_tap[best_near]["objective"]))
            if best_near is not None and best_far is not None
            else None
        )
        loading = (
            _maximum_loading(load_case14_network(), by_tap[best_far])
            if best_far is not None
            else None
        )
        stage2_pass = (
            best_far is not None
            and (
                best_near is None
                or (
                    advantage is not None
                    and advantage
                    >= float(
                        registration["stage2"][
                            "minimum_far_over_near_advantage"
                        ]
                    )
                )
            )
            and loading is not None
            and loading
            >= float(registration["stage2"]["minimum_far_loading_ratio"])
        )
        checkpoint["stage2_new_ac_call_count"] = len(new_rows)
        checkpoint["worker_failure_count"] = (
            int(checkpoint["worker_failure_count"])
            + sum(row["worker_error"] is not None for row in new_rows)
        )
        checkpoint["stage2_record"] = {
            "q14_factor": factor,
            "directional_path": [list(tap) for tap in path_taps],
            "early_master_taps": [list(tap) for tap in early_taps],
            "physical_taps": [list(tap) for tap in physical_taps],
            "physical_near_taps": [list(tap) for tap in physical_near],
            "physical_far_taps": [list(tap) for tap in physical_far],
            "best_near_tap": (
                list(best_near) if best_near is not None else None
            ),
            "best_far_tap": (
                list(best_far) if best_far is not None else None
            ),
            "far_over_near_advantage": advantage,
            "best_far_maximum_loading_ratio": loading,
            "tap_ac_rows": [
                {"tap_vector": list(tap), "ac": by_tap[tap]}
                for tap in taps
            ],
            "stage2_pass": stage2_pass,
        }

    checkpoint["status"] = (
        "GO_ORDER2_ROOT_PREREGISTRATION"
        if checkpoint["stage2_record"] is not None
        and checkpoint["stage2_record"]["stage2_pass"]
        and int(checkpoint["worker_failure_count"]) == 0
        else "NO_GO"
    )
    checkpoint["wall_seconds"] = time.perf_counter() - started
    _write(output, checkpoint)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "status": checkpoint["status"],
        "stage1_ac_call_count": checkpoint["stage1_ac_call_count"],
        "stage1_restoration_count": len(restoration_rows),
        "selected_q14_factor": (
            None
            if selected_stage1 is None
            else selected_stage1["q14_factor"]
        ),
        "stage2_new_ac_call_count": checkpoint["stage2_new_ac_call_count"],
        "stage2_record": (
            None
            if checkpoint["stage2_record"] is None
            else {
                "best_near_tap": checkpoint["stage2_record"]["best_near_tap"],
                "best_far_tap": checkpoint["stage2_record"]["best_far_tap"],
                "far_over_near_advantage": (
                    checkpoint["stage2_record"]["far_over_near_advantage"]
                ),
                "stage2_pass": checkpoint["stage2_record"]["stage2_pass"],
            }
        ),
        "worker_failure_count": checkpoint["worker_failure_count"],
        "wall_seconds": checkpoint["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if checkpoint["status"] == "GO_ORDER2_ROOT_PREREGISTRATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
