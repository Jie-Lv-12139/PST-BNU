#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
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
    / "case14_13tap_zero_infeasible_partition_ac_funnel_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_partition_ac_training_v1.json"
)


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


def _physical(
    row: dict[str, object],
    relative_gap_tolerance: float,
) -> bool:
    gap = row["relative_gap"]
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and gap is not None
        and float(gap) <= relative_gap_tolerance + 1e-6
        and row["worker_error"] is None
    )


def _reactive_factors(
    active_factors: tuple[float, ...],
    elasticity: float,
) -> tuple[float, ...]:
    values = tuple(
        1.0 + float(elasticity) * (value - 1.0)
        for value in active_factors
    )
    if min(values) <= 0.0:
        raise ValueError("case14 reactive factor became nonpositive")
    return values


def _maximum_loading(case, row: dict[str, object]) -> float | None:
    branch_from = row["branch_from_mva"]
    branch_to = row["branch_to_mva"]
    if not branch_from or not branch_to:
        return None
    return max(
        (
            max(
                abs(float(branch_from[index])),
                abs(float(branch_to[index])),
            )
            / branch.rate_a_mva
            for index, branch in enumerate(case.branches)
            if branch.status > 0 and branch.rate_a_mva > 0.0
        ),
        default=0.0,
    )


def _relative_advantage(
    incumbent_objective: float | None,
    candidate_objective: float | None,
) -> float | None:
    if incumbent_objective is None or candidate_objective is None:
        return None
    return (
        float(incumbent_objective) - float(candidate_objective)
    ) / abs(float(incumbent_objective))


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


def _stage1_retention(
    rows: list[dict[str, object]],
    limit: int,
) -> list[dict[str, object]]:
    eligible = [row for row in rows if row["restoration_pass"]]
    if not eligible:
        return []
    highest_elasticity = max(
        float(row["reactive_elasticity"]) for row in eligible
    )
    preferred = [
        row
        for row in eligible
        if float(row["reactive_elasticity"]) == highest_elasticity
    ]
    preferred.sort(key=lambda row: float(row["active_load_scale"]))
    retained = [preferred[0]]
    if len(preferred) > 1:
        retained.append(preferred[-1])
    for row in sorted(
        eligible,
        key=lambda item: (
            -float(item["reactive_elasticity"]),
            float(item["active_load_scale"]),
        ),
    ):
        if row not in retained:
            retained.append(row)
        if len(retained) >= limit:
            break
    return retained[:limit]


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Run the preregistered case14 zero-infeasible partition "
            "original-AC funnel."
        )
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite AC funnel: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC":
        raise ValueError("case14 partition AC registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    dc_source_path = ROOT / registration["dc_source"]["path"]
    if _sha256(dc_source_path) != registration["dc_source"]["sha256"]:
        raise ValueError("case14 partition DC source drifted")
    dc_source = json.loads(dc_source_path.read_text(encoding="utf-8"))
    if dc_source["status"] != "GO_ORIGINAL_AC_PREREGISTRATION":
        raise ValueError("case14 partition DC source is not GO")
    selected_dc = dc_source["selected_candidate"]
    expected = registration["selected_dc_candidate"]
    for key in (
        "profile_sha256",
        "recipient_buses",
        "transfer_share",
        "pst_branch_indices",
        "selected_far_tap_vector",
    ):
        if selected_dc[key] != expected[key]:
            raise ValueError(f"case14 selected DC identity drifted: {key}")

    case = load_case14_network()
    branches = tuple(int(value) for value in expected["pst_branch_indices"])
    spatial = tuple(
        float(value)
        for value in selected_dc["spatial_active_load_multipliers"]
    )
    source_far = tuple(
        int(value) for value in expected["selected_far_tap_vector"]
    )
    solver = registration["solver"]
    gap_tolerance = float(solver["relative_gap_tolerance"])

    stage1_tasks = []
    stage1_keys = []
    for elasticity in registration["active_reactive_grid"][
        "reactive_elasticities"
    ]:
        for scale in registration["active_reactive_grid"][
            "active_load_scales"
        ]:
            active = tuple(float(scale) * value for value in spatial)
            reactive = _reactive_factors(active, float(elasticity))
            for role, tap in (("zero", (0, 0, 0, 0)), ("far", source_far)):
                name = (
                    f"partition_s{float(scale):.4f}_"
                    f"e{float(elasticity):.2f}_{role}"
                )
                stage1_keys.append(
                    (float(elasticity), float(scale), role, tap)
                )
                stage1_tasks.append((
                    name,
                    active,
                    reactive,
                    branches,
                    tap,
                    float(solver["time_limit_seconds"]),
                    gap_tolerance,
                ))

    started = time.perf_counter()
    stage1_ac = parallel_independent_pq_ac(
        tuple(stage1_tasks),
        workers=int(args.workers),
    )
    if len(stage1_ac) != len(stage1_keys):
        raise ValueError("case14 stage-one AC result count drifted")
    stage1_by_key = {
        key: row for key, row in zip(stage1_keys, stage1_ac)
    }
    stage1_records = []
    for elasticity in registration["active_reactive_grid"][
        "reactive_elasticities"
    ]:
        for scale in registration["active_reactive_grid"][
            "active_load_scales"
        ]:
            zero = stage1_by_key[
                (float(elasticity), float(scale), "zero", (0, 0, 0, 0))
            ]
            far = stage1_by_key[
                (float(elasticity), float(scale), "far", source_far)
            ]
            loading = _maximum_loading(case, far)
            stage1_records.append({
                "reactive_elasticity": float(elasticity),
                "active_load_scale": float(scale),
                "zero_ac": zero,
                "far_ac": far,
                "far_maximum_loading_ratio": loading,
                "restoration_pass": (
                    _zero_exact_infeasible(zero)
                    and _physical(far, gap_tolerance)
                    and loading is not None
                    and loading
                    >= float(
                        registration["stage1_gate"][
                            "minimum_far_loading_ratio"
                        ]
                    )
                ),
            })
    retained_stage1 = _stage1_retention(
        stage1_records,
        int(registration["stage1_gate"]["maximum_retained_candidates"]),
    )

    checkpoint: dict[str, object] = {
        "schema_version": (
            "case14_13tap_zero_infeasible_partition_ac_training_v1"
        ),
        "status": "PARTIAL_RUNNING_TRAINING_ONLY",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "dc_source_sha256": registration["dc_source"]["sha256"],
        "selected_dc_candidate": expected,
        "stage1_ac_call_count": len(stage1_ac),
        "stage1_records": stage1_records,
        "retained_stage1_candidates": [
            {
                "reactive_elasticity": row["reactive_elasticity"],
                "active_load_scale": row["active_load_scale"],
            }
            for row in retained_stage1
        ],
        "stage2_records": [],
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in stage1_ac
        ),
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
    }
    _write(output, checkpoint)

    path_taps = tuple(
        tuple(int(value) for value in row["tap_vector"])
        for row in selected_dc["path_rows"]
    )
    early_taps = _early_master_taps(
        int(registration["stage2_gate"]["early_master_sequence_length"]) + 1
    )[1:]
    stage2_records = []
    stage2_new_call_count = 0
    for retained in retained_stage1:
        elasticity = float(retained["reactive_elasticity"])
        scale = float(retained["active_load_scale"])
        active = tuple(scale * value for value in spatial)
        reactive = _reactive_factors(active, elasticity)
        taps = tuple(dict.fromkeys((*path_taps, *early_taps)))
        inherited = {
            (0, 0, 0, 0): retained["zero_ac"],
            source_far: retained["far_ac"],
        }
        missing = tuple(tap for tap in taps if tap not in inherited)
        tasks = tuple(
            (
                f"partition_s{scale:.4f}_e{elasticity:.2f}_tap_{index:02d}",
                active,
                reactive,
                branches,
                tap,
                float(solver["time_limit_seconds"]),
                gap_tolerance,
            )
            for index, tap in enumerate(missing)
        )
        new_rows = parallel_independent_pq_ac(
            tasks,
            workers=int(args.workers),
        )
        stage2_new_call_count += len(new_rows)
        by_tap = {
            **inherited,
            **dict(zip(missing, new_rows)),
        }
        path_physical = [
            tap for tap in path_taps
            if _physical(by_tap[tap], gap_tolerance)
        ]
        near_physical = [
            tap for tap in path_physical if max(map(abs, tap)) < 4
        ]
        far_physical = [
            tap for tap in path_physical if max(map(abs, tap)) >= 4
        ]
        best_near = min(
            near_physical,
            key=lambda tap: float(by_tap[tap]["objective"]),
            default=None,
        )
        best_far = min(
            far_physical,
            key=lambda tap: float(by_tap[tap]["objective"]),
            default=None,
        )
        physical_early = [
            tap for tap in early_taps
            if _physical(by_tap[tap], gap_tolerance)
        ]
        best_early = min(
            physical_early,
            key=lambda tap: float(by_tap[tap]["objective"]),
            default=None,
        )
        path_advantage = _relative_advantage(
            (
                float(by_tap[best_near]["objective"])
                if best_near is not None
                else None
            ),
            (
                float(by_tap[best_far]["objective"])
                if best_far is not None
                else None
            ),
        )
        early_advantage = _relative_advantage(
            (
                float(by_tap[best_early]["objective"])
                if best_early is not None
                else None
            ),
            (
                float(by_tap[best_far]["objective"])
                if best_far is not None
                else None
            ),
        )
        far_loading = (
            _maximum_loading(case, by_tap[best_far])
            if best_far is not None
            else None
        )
        stage2_pass = (
            best_far is not None
            and max(map(abs, best_far))
            >= int(registration["stage2_gate"]["minimum_far_tap_steps"])
            and (
                best_near is None
                or (
                    path_advantage is not None
                    and path_advantage
                    >= float(
                        registration["stage2_gate"][
                            "minimum_far_over_near_advantage"
                        ]
                    )
                )
            )
            and sum(tap in physical_early for tap in early_taps[:8])
            >= int(
                registration["stage2_gate"][
                    "minimum_feasible_first8_postzero"
                ]
            )
            and len(physical_early)
            >= int(
                registration["stage2_gate"][
                    "minimum_feasible_first16_postzero"
                ]
            )
            and early_advantage is not None
            and early_advantage
            >= float(
                registration["stage2_gate"][
                    "minimum_far_over_best_early_advantage"
                ]
            )
            and far_loading is not None
            and far_loading
            >= float(
                registration["stage2_gate"]["minimum_far_loading_ratio"]
            )
        )
        stage2_records.append({
            "reactive_elasticity": elasticity,
            "active_load_scale": scale,
            "active_load_multipliers": list(active),
            "reactive_load_multipliers": list(reactive),
            "path_taps": [list(tap) for tap in path_taps],
            "path_physical_taps": [list(tap) for tap in path_physical],
            "best_near_tap": (
                list(best_near) if best_near is not None else None
            ),
            "best_far_tap": (
                list(best_far) if best_far is not None else None
            ),
            "far_over_near_advantage": path_advantage,
            "early_master_taps": [list(tap) for tap in early_taps],
            "feasible_first8_count": sum(
                tap in physical_early for tap in early_taps[:8]
            ),
            "feasible_first16_count": len(physical_early),
            "feasible_early_taps": [
                list(tap) for tap in physical_early
            ],
            "best_early_tap": (
                list(best_early) if best_early is not None else None
            ),
            "far_over_best_early_advantage": early_advantage,
            "best_far_maximum_loading_ratio": far_loading,
            "tap_ac_rows": [
                {
                    "tap_vector": list(tap),
                    "ac": by_tap[tap],
                }
                for tap in taps
            ],
            "stage2_pass": stage2_pass,
        })
        checkpoint["stage2_records"] = stage2_records
        checkpoint["stage2_new_ac_call_count"] = stage2_new_call_count
        checkpoint["worker_failure_count"] = (
            int(checkpoint["worker_failure_count"])
            + sum(row["worker_error"] is not None for row in new_rows)
        )
        checkpoint["wall_seconds"] = time.perf_counter() - started
        _write(output, checkpoint)

    eligible_stage2 = [
        row for row in stage2_records if row["stage2_pass"]
    ]
    selected = (
        max(
            eligible_stage2,
            key=lambda row: (
                float(row["reactive_elasticity"]),
                float(row["far_over_best_early_advantage"]),
                -float(row["active_load_scale"]),
            ),
        )
        if eligible_stage2 else None
    )
    checkpoint.update({
        "status": (
            "GO_ORDER2_ROOT_PREREGISTRATION"
            if selected is not None
            and int(checkpoint["worker_failure_count"]) == 0
            else "NO_GO"
        ),
        "selected_ac_candidate": selected,
        "stage2_new_ac_call_count": stage2_new_call_count,
        "wall_seconds": time.perf_counter() - started,
    })
    _write(output, checkpoint)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "status": checkpoint["status"],
        "stage1_ac_call_count": checkpoint["stage1_ac_call_count"],
        "stage1_restoration_count": sum(
            row["restoration_pass"] for row in stage1_records
        ),
        "retained_stage1_count": len(retained_stage1),
        "stage2_new_ac_call_count": stage2_new_call_count,
        "stage2_pass_count": len(eligible_stage2),
        "selected": (
            None
            if selected is None
            else {
                "reactive_elasticity": selected["reactive_elasticity"],
                "active_load_scale": selected["active_load_scale"],
                "best_far_tap": selected["best_far_tap"],
                "far_over_best_early_advantage": (
                    selected["far_over_best_early_advantage"]
                ),
            }
        ),
        "worker_failure_count": checkpoint["worker_failure_count"],
        "wall_seconds": checkpoint["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if checkpoint["status"] == "GO_ORDER2_ROOT_PREREGISTRATION" else 2


if __name__ == "__main__":
    raise SystemExit(main())
