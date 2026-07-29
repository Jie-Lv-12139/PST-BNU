#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

if __package__:
    from experiments.case14_reactive_spatial_ac_support import (
        parallel_reactive_spatial_ac,
    )
    from experiments.run_case14_13tap_targeted_pq_direction import (
        _profile,
        targeted_direction,
    )
else:
    from case14_reactive_spatial_ac_support import (
        parallel_reactive_spatial_ac,
    )
    from run_case14_13tap_targeted_pq_direction import (
        _profile,
        targeted_direction,
    )
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_targeted_pq_boundary_continuation_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_boundary_continuation_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _physical(row: dict[str, object], gap_tolerance: float) -> bool:
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap_tolerance + 1e-12
        and row["worker_error"] is None
    )


def _exact_infeasible(row: dict[str, object]) -> bool:
    return (
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def _maximum_loading(network, row: dict[str, object]) -> float | None:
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
        for index, branch in enumerate(network.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )


def _relative_advantage(
    reference_objective: float | None,
    candidate_objective: float | None,
) -> float | None:
    if (
        reference_objective is None
        or candidate_objective is None
        or reference_objective <= 0.0
    ):
        return None
    return (
        float(reference_objective) - float(candidate_objective)
    ) / float(reference_objective)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Case14 targeted-P/Q zero-infeasible AC boundary continuation."
        )
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite targeted boundary result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TARGETED_BOUNDARY_AC":
        raise ValueError("case14 targeted boundary registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    source_spec = registration["targeted_direction_source"]
    source_result = json.loads(
        (ROOT / source_spec["result_path"]).read_text(encoding="utf-8")
    )
    source_registration = json.loads(
        (ROOT / source_spec["registration_path"]).read_text(encoding="utf-8")
    )
    if (
        source_result["status"] != "NO_GO"
        or source_result["placement"] != registration["pst"]["branch_indices"]
        or source_result["far_tap_vector"]
        != registration["pst"]["far_tap_vector"]
    ):
        raise ValueError("targeted P/Q source identity drifted")

    anchor_source = source_registration["active_anchor_source"]
    anchor_payload = json.loads(
        (ROOT / anchor_source["path"]).read_text(encoding="utf-8")
    )
    anchor = tuple(
        float(value)
        for value in anchor_payload["selected_candidate"]["profile"][
            "bus_load_multipliers"
        ]
    )
    postzero = tuple(
        tuple(int(value) for value in tap)
        for tap in source_result["postzero_taps"]
    )
    if len(postzero) != 16 or len(frozenset(postzero)) != 16:
        raise ValueError("targeted P/Q early-master sequence drifted")

    network = load_case14_network()
    active_delta, reactive_delta, shifted_mw = targeted_direction(
        network,
        source_registration,
    )
    grid = registration["profile_grid"]
    profiles = []
    for direction_scale in grid["direction_scales"]:
        for alpha in grid["active_contrast_alphas"]:
            profile = _profile(
                network,
                anchor,
                float(grid["active_center_multiplier"]),
                float(alpha),
                float(direction_scale),
                active_delta,
                reactive_delta,
            )
            profiles.append({
                "profile_name": (
                    f"targeted_boundary_a{float(alpha):.4f}"
                    f"_t{float(direction_scale):.2f}"
                ),
                "active_contrast_alpha": float(alpha),
                "direction_scale": float(direction_scale),
                **profile,
            })
    if len(profiles) != int(grid["profile_count"]):
        raise ValueError("targeted boundary profile count drifted")

    placement = tuple(
        int(value) for value in registration["pst"]["branch_indices"]
    )
    far = tuple(int(value) for value in registration["pst"]["far_tap_vector"])
    solver = registration["solver"]
    gap_tolerance = float(solver["relative_gap_tolerance"])

    stage1_tasks = []
    stage1_keys = []
    for profile_index, profile in enumerate(profiles):
        for role, tap in (("zero", ZERO), ("far", far)):
            stage1_keys.append((profile_index, role))
            stage1_tasks.append((
                f"{profile['profile_name']}_{role}",
                tuple(profile["active_load_multipliers"]),
                tuple(profile["reactive_load_multipliers"]),
                placement,
                tap,
                float(solver["time_limit_seconds"]),
                gap_tolerance,
            ))

    started = time.perf_counter()
    stage1_results = parallel_reactive_spatial_ac(
        stage1_tasks,
        int(args.workers),
    )
    if len(stage1_results) != len(stage1_keys):
        raise ValueError("targeted boundary stage-one result count drifted")
    stage1_by_key = dict(zip(stage1_keys, stage1_results))

    stage1_records = []
    retained_by_scale: dict[float, dict[str, object]] = {}
    for profile_index, profile in enumerate(profiles):
        zero = stage1_by_key[(profile_index, "zero")]
        far_row = stage1_by_key[(profile_index, "far")]
        far_loading = _maximum_loading(network, far_row)
        retention = (
            _exact_infeasible(zero)
            and _physical(far_row, gap_tolerance)
            and far_loading is not None
            and far_loading
            >= float(registration["stage1"]["minimum_far_loading_ratio"])
        )
        record = {
            **profile,
            "zero_ac": zero,
            "far_ac": far_row,
            "zero_exact_infeasible": _exact_infeasible(zero),
            "far_physical": _physical(far_row, gap_tolerance),
            "far_maximum_loading_ratio": far_loading,
            "retained_for_stage2": retention,
        }
        stage1_records.append(record)
        scale = float(profile["direction_scale"])
        if retention and scale not in retained_by_scale:
            retained_by_scale[scale] = record

    stage2_tasks = []
    stage2_keys = []
    retained = [
        retained_by_scale[float(direction_scale)]
        for direction_scale in grid["direction_scales"]
        if float(direction_scale) in retained_by_scale
    ]
    for retained_index, profile in enumerate(retained):
        for tap_index, tap in enumerate(postzero):
            stage2_keys.append((retained_index, tap_index))
            stage2_tasks.append((
                (
                    f"{profile['profile_name']}"
                    f"_early_{tap_index + 1:02d}"
                ),
                tuple(profile["active_load_multipliers"]),
                tuple(profile["reactive_load_multipliers"]),
                placement,
                tap,
                float(solver["time_limit_seconds"]),
                gap_tolerance,
            ))
    stage2_results = parallel_reactive_spatial_ac(
        stage2_tasks,
        int(args.workers),
    )
    if len(stage2_results) != len(stage2_keys):
        raise ValueError("targeted boundary stage-two result count drifted")
    stage2_by_key = dict(zip(stage2_keys, stage2_results))

    gate = registration["stage2"]
    stage2_records = []
    for retained_index, profile in enumerate(retained):
        early = [
            stage2_by_key[(retained_index, tap_index)]
            for tap_index in range(len(postzero))
        ]
        physical_early = [
            row for row in early if _physical(row, gap_tolerance)
        ]
        physical_early8 = [
            row for row in early[:8] if _physical(row, gap_tolerance)
        ]
        best_early = min(
            (float(row["objective"]) for row in physical_early),
            default=None,
        )
        far_advantage = _relative_advantage(
            best_early,
            float(profile["far_ac"]["objective"]),
        )
        passed = (
            len(physical_early8) >= int(gate["minimum_first8_feasible"])
            and len(physical_early) >= int(gate["minimum_first16_feasible"])
            and far_advantage is not None
            and far_advantage
            >= float(gate["minimum_far_over_early_advantage"])
        )
        stage2_records.append({
            "profile_name": profile["profile_name"],
            "active_contrast_alpha": profile["active_contrast_alpha"],
            "direction_scale": profile["direction_scale"],
            "joint_positive_multiplier_ratio": (
                profile["joint_positive_multiplier_ratio"]
            ),
            "zero_ac": profile["zero_ac"],
            "far_ac": profile["far_ac"],
            "far_maximum_loading_ratio": (
                profile["far_maximum_loading_ratio"]
            ),
            "early_ac": early,
            "first8_feasible_count": len(physical_early8),
            "first16_feasible_count": len(physical_early),
            "best_early_objective": best_early,
            "far_over_best_early_advantage": far_advantage,
            "stage2_pass": passed,
            "active_load_multipliers": profile["active_load_multipliers"],
            "reactive_load_multipliers": (
                profile["reactive_load_multipliers"]
            ),
        })

    passing = [row for row in stage2_records if row["stage2_pass"]]
    selected = min(
        passing,
        key=lambda row: (
            float(row["joint_positive_multiplier_ratio"]),
            float(row["active_contrast_alpha"]),
            -float(row["far_over_best_early_advantage"]),
            -float(row["direction_scale"]),
        ),
        default=None,
    )
    worker_failures = sum(
        row["worker_error"] is not None
        for row in (*stage1_results, *stage2_results)
    )
    status = (
        "GO_ORDER2_ROOT_PREREGISTRATION"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": (
            "case14_13tap_targeted_pq_boundary_continuation_training_v1"
        ),
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_TARGETED_PQ_AC_FEASIBILITY_BOUNDARY"
        ),
        "zero_tap_feasibility_required": False,
        "tap_domain": registration["pst"],
        "placement": list(placement),
        "far_tap_vector": list(far),
        "targeted_direction_shifted_active_mw_at_scale_one": shifted_mw,
        "profile_count": len(profiles),
        "stage1_ac_call_count": len(stage1_results),
        "stage2_ac_call_count": len(stage2_results),
        "worker_failure_count": worker_failures,
        "runtime_seconds": time.perf_counter() - started,
        "stage1_records": stage1_records,
        "stage2_records": stage2_records,
        "selected_candidate": selected,
        "information_firewall": registration["information_firewall"],
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, artifact)
    print(json.dumps({
        "status": status,
        "output": str(output),
        "profile_count": len(profiles),
        "stage1_ac_call_count": len(stage1_results),
        "stage1_retained_count": len(retained),
        "stage2_ac_call_count": len(stage2_results),
        "stage2_passing_count": len(passing),
        "worker_failure_count": worker_failures,
        "selected_candidate": (
            None
            if selected is None
            else {
                "profile_name": selected["profile_name"],
                "active_contrast_alpha": (
                    selected["active_contrast_alpha"]
                ),
                "direction_scale": selected["direction_scale"],
                "far_over_best_early_advantage": (
                    selected["far_over_best_early_advantage"]
                ),
            }
        ),
    }, indent=2))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
