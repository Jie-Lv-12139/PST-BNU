#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

from experiments.run_case14_13tap_congestion_training import (
    _cycle_projection_metrics,
    _parallel_ac,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
    _maximum_loading,
    _physical,
)
from experiments.run_case14_13tap_zero_optional_fixed_total_corridor_screen import (
    _root_compatibility,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    load_case14_network,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_sentinel_atlas_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_sentinel_atlas_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Apply independently frozen restoration sentinels to every "
            "low-total exact-zero-infeasible case14 profile."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite zero-infeasible sentinel atlas: {output}"
        )
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case14 sentinel-atlas registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered sentinel-atlas source drifted: {source['path']}"
            )

    source_spec = registration["source_training_artifact"]
    source = json.loads(
        (ROOT / source_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        source["status"] != "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
        or source["screen_result"] != "NO_GO"
    ):
        raise ValueError("case14 sentinel-atlas training source drifted")
    zero_by_name = {
        row["profile_name"]: row for row in source["zero_rows"]
    }
    profile_names = tuple(sorted(
        name
        for name, row in zero_by_name.items()
        if _exact_infeasible(row)
    ))
    profiles = {
        name: SimpleNamespace(
            name=name,
            bus_load_multipliers=tuple(
                float(value)
                for value in source["profiles"][name][
                    "bus_load_multipliers"
                ]
            ),
        )
        for name in profile_names
    }

    network = load_case14_network()
    eligible = frozenset(case14_cycle_branches())
    sentinel_families = tuple(registration["sentinel_families"])
    for family in sentinel_families:
        branches = tuple(int(value) for value in family["pst_branch_indices"])
        rank, _minimum_singular_value = _cycle_projection_metrics(
            branches,
            network,
        )
        if (
            len(branches) != 4
            or len(frozenset(branches)) != 4
            or not frozenset(branches).issubset(eligible)
            or rank < int(registration["pst"]["minimum_cycle_projection_rank"])
        ):
            raise ValueError(f"invalid sentinel placement: {branches}")
        if any(
            len(tap) != 4
            or max(abs(int(value)) for value in tap)
            < int(registration["decision_gate"]["far_tap_minimum_index"])
            for tap in family["tap_vectors"]
        ):
            raise ValueError(f"invalid sentinel tap family: {family['name']}")

    ac = registration["original_ac_stage"]
    tasks = []
    task_metadata = []
    for name in profile_names:
        profile = profiles[name]
        for family in sentinel_families:
            branches = tuple(
                int(value) for value in family["pst_branch_indices"]
            )
            for tap_raw in family["tap_vectors"]:
                tap = tuple(int(value) for value in tap_raw)
                tasks.append(
                    (
                        profile.name,
                        profile.bus_load_multipliers,
                        branches,
                        tap,
                        float(ac["time_limit_seconds"]),
                        float(ac["relative_gap_tolerance"]),
                    )
                )
                task_metadata.append((name, family["name"], branches, tap))

    started = time.perf_counter()
    workers = min(int(args.workers), int(ac["workers"]))
    with ProcessPoolExecutor(
        max_workers=workers,
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        rows = _parallel_ac(tuple(tasks), workers, pool=pool)
        grouped: dict[
            tuple[str, str, tuple[int, ...]],
            list[dict[str, object]],
        ] = {}
        for metadata, row in zip(task_metadata, rows):
            name, family_name, branches, _tap = metadata
            grouped.setdefault(
                (name, family_name, branches),
                [],
            ).append(row)

        atlas_records = []
        for (name, family_name, branches), family_rows in grouped.items():
            physical = tuple(
                row
                for row in family_rows
                if _physical(
                    row,
                    float(ac["relative_gap_tolerance"]),
                )
            )
            best = min(
                physical,
                key=lambda row: (
                    float(row["objective"]),
                    tuple(int(value) for value in row["tap_vector"]),
                ),
                default=None,
            )
            study = apply_bus_load_multipliers(
                build_case14_study(branches),
                profiles[name].bus_load_multipliers,
            )
            loading = (
                None
                if best is None
                else _maximum_loading(study.network, best)
            )
            checks = {
                "source_zero_exact_infeasible": True,
                "physical_far_sentinel_exists": best is not None,
                "material_loading": (
                    loading is not None
                    and loading
                    >= float(registration["decision_gate"][
                        "minimum_loading_ratio"
                    ])
                ),
            }
            atlas_records.append({
                "profile_name": name,
                "sentinel_family": family_name,
                "pst_branch_indices": list(branches),
                "source_profile": source["profiles"][name],
                "physical_sentinel_count": len(physical),
                "best_far_tap": (
                    None if best is None else list(best["tap_vector"])
                ),
                "best_far_objective": (
                    None if best is None else float(best["objective"])
                ),
                "best_far_maximum_loading_ratio": loading,
                "checks": checks,
                "atlas_pass": all(checks.values()),
            })

        passing_atlas = tuple(
            row for row in atlas_records if row["atlas_pass"]
        )
        selected_for_root = tuple(
            sorted(
                passing_atlas,
                key=lambda row: (
                    float(row["best_far_objective"]),
                    abs(
                        float(row["source_profile"]["active_load_ratio"])
                        - 1.0
                    ),
                    float(
                        row["source_profile"][
                            "positive_load_multiplier_ratio"
                        ]
                    ),
                    row["profile_name"],
                    row["sentinel_family"],
                ),
            )[
                : int(registration["root_order_stage"]["maximum_candidates"])
            ]
        )
        root_records = []
        for row in selected_for_root:
            root_records.append({
                "sentinel_family": row["sentinel_family"],
                **_root_compatibility(
                    pool=pool,
                    workers=workers,
                    registration=registration,
                    profile=profiles[row["profile_name"]],
                    branches=tuple(row["pst_branch_indices"]),
                    refined_tap=tuple(row["best_far_tap"]),
                ),
            })

    passing_root = tuple(
        row for row in root_records if row["candidate_pass"]
    )
    selected = min(
        passing_root,
        key=lambda row: (
            float(row["initial_root_relative_width"]),
            int(row["first_physical_far_rank"]),
            -len(row["physical_root_ranked_taps"]),
            float(row["best_far_objective"]),
            row["profile_name"],
        ),
        default=None,
    )
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_sentinel_atlas_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION"
            if selected is not None
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "claim_scope": (
            "TRAINING_CASE_DESIGN_ONLY_NOT_FORMAL_TRUTH_"
            "NOT_KOCUK_LUO_CLOSURE"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "source_training_artifact": source_spec,
        "exact_zero_infeasible_profile_count": len(profile_names),
        "exact_zero_infeasible_profile_names": list(profile_names),
        "sentinel_family_count": len(sentinel_families),
        "ac_call_count": len(tasks),
        "atlas_records": atlas_records,
        "root_compatibility_records": root_records,
        "selected_candidate": selected,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in rows
        )
        + sum(
            int(row.get("worker_failure_count", 0))
            for row in root_records
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    }
    _write(output, result)
    print(json.dumps(
        {
            "output": str(output),
            "screen_result": result["screen_result"],
            "exact_zero_infeasible_profile_count": len(profile_names),
            "ac_call_count": result["ac_call_count"],
            "passing_atlas_count": len(passing_atlas),
            "root_candidate_count": len(root_records),
            "selected_candidate": selected,
            "worker_failure_count": result["worker_failure_count"],
            "wall_seconds": result["wall_seconds"],
        },
        indent=2,
        sort_keys=True,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
