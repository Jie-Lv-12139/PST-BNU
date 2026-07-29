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
    / "case14_13tap_targeted_pq_fine_boundary_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_fine_boundary_training_v1.json"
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


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 targeted-P/Q fine AC boundary audit."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite targeted fine boundary result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_FINE_BOUNDARY_AC":
        raise ValueError("case14 fine boundary registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    coarse_spec = registration["coarse_boundary_source"]
    coarse = json.loads(
        (ROOT / coarse_spec["path"]).read_text(encoding="utf-8")
    )
    if (
        coarse["status"] != "NO_GO"
        or coarse["placement"] != registration["pst"]["branch_indices"]
        or coarse["far_tap_vector"] != registration["pst"]["far_tap_vector"]
    ):
        raise ValueError("case14 coarse boundary identity drifted")
    bracket = {
        float(row["active_contrast_alpha"]): row
        for row in coarse["stage1_records"]
        if float(row["direction_scale"])
        == float(registration["profile_grid"]["direction_scale"])
        and float(row["active_contrast_alpha"])
        in registration["coarse_bracket"]["endpoints"]
    }
    if set(bracket) != set(registration["coarse_bracket"]["endpoints"]):
        raise ValueError("case14 coarse boundary endpoints are missing")
    lower = bracket[float(registration["coarse_bracket"]["endpoints"][0])]
    upper = bracket[float(registration["coarse_bracket"]["endpoints"][1])]
    if not (
        _physical(lower["zero_ac"], 0.02)
        and _physical(lower["far_ac"], 0.02)
        and _exact_infeasible(upper["zero_ac"])
        and _physical(upper["far_ac"], 0.02)
    ):
        raise ValueError("case14 coarse boundary bracket drifted")

    source_registration = json.loads(
        (
            ROOT
            / registration["targeted_direction_source"][
                "registration_path"
            ]
        ).read_text(encoding="utf-8")
    )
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
    coarse_stage2 = next(
        row
        for row in coarse["stage2_records"]
        if float(row["direction_scale"])
        == float(registration["profile_grid"]["direction_scale"])
    )
    postzero = tuple(
        tuple(int(value) for value in row["tap_vector"])
        for row in coarse_stage2["early_ac"]
    )
    if len(postzero) != 16 or len(frozenset(postzero)) != 16:
        raise ValueError("case14 fine-boundary early tap sequence drifted")

    network = load_case14_network()
    active_delta, reactive_delta, shifted_mw = targeted_direction(
        network,
        source_registration,
    )
    grid = registration["profile_grid"]
    profiles = []
    for alpha in grid["active_contrast_alphas"]:
        profile = _profile(
            network,
            anchor,
            float(grid["active_center_multiplier"]),
            float(alpha),
            float(grid["direction_scale"]),
            active_delta,
            reactive_delta,
        )
        profiles.append({
            "profile_name": f"targeted_fine_a{float(alpha):.5f}_t0.25",
            "active_contrast_alpha": float(alpha),
            "direction_scale": float(grid["direction_scale"]),
            **profile,
        })
    if len(profiles) != int(grid["profile_count"]):
        raise ValueError("case14 fine boundary profile count drifted")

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
        raise ValueError("case14 fine boundary stage-one count drifted")
    stage1_by_key = dict(zip(stage1_keys, stage1_results))

    stage1_records = []
    selected_profile = None
    for profile_index, profile in enumerate(profiles):
        zero = stage1_by_key[(profile_index, "zero")]
        far_row = stage1_by_key[(profile_index, "far")]
        far_loading = _maximum_loading(network, far_row)
        retained = (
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
            "retained_for_stage2": retained,
        }
        stage1_records.append(record)
        if retained and selected_profile is None:
            selected_profile = record

    stage2_tasks = []
    if selected_profile is not None:
        for tap_index, tap in enumerate(postzero):
            stage2_tasks.append((
                (
                    f"{selected_profile['profile_name']}"
                    f"_early_{tap_index + 1:02d}"
                ),
                tuple(selected_profile["active_load_multipliers"]),
                tuple(selected_profile["reactive_load_multipliers"]),
                placement,
                tap,
                float(solver["time_limit_seconds"]),
                gap_tolerance,
            ))
    stage2_results = parallel_reactive_spatial_ac(
        stage2_tasks,
        int(args.workers),
    )

    stage2_record = None
    if selected_profile is not None:
        if len(stage2_results) != len(postzero):
            raise ValueError("case14 fine boundary stage-two count drifted")
        physical_early = [
            row for row in stage2_results if _physical(row, gap_tolerance)
        ]
        physical_early8 = [
            row
            for row in stage2_results[:8]
            if _physical(row, gap_tolerance)
        ]
        best_early = min(
            (float(row["objective"]) for row in physical_early),
            default=None,
        )
        far_objective = float(selected_profile["far_ac"]["objective"])
        far_advantage = (
            (best_early - far_objective) / best_early
            if best_early is not None and best_early > 0.0
            else None
        )
        gate = registration["stage2"]
        passed = (
            len(physical_early8) >= int(gate["minimum_first8_feasible"])
            and len(physical_early) >= int(gate["minimum_first16_feasible"])
            and far_advantage is not None
            and far_advantage
            >= float(gate["minimum_far_over_early_advantage"])
        )
        stage2_record = {
            "profile_name": selected_profile["profile_name"],
            "active_contrast_alpha": (
                selected_profile["active_contrast_alpha"]
            ),
            "direction_scale": selected_profile["direction_scale"],
            "joint_positive_multiplier_ratio": (
                selected_profile["joint_positive_multiplier_ratio"]
            ),
            "zero_ac": selected_profile["zero_ac"],
            "far_ac": selected_profile["far_ac"],
            "far_maximum_loading_ratio": (
                selected_profile["far_maximum_loading_ratio"]
            ),
            "early_ac": list(stage2_results),
            "first8_feasible_count": len(physical_early8),
            "first16_feasible_count": len(physical_early),
            "best_early_objective": best_early,
            "far_over_best_early_advantage": far_advantage,
            "stage2_pass": passed,
            "active_load_multipliers": (
                selected_profile["active_load_multipliers"]
            ),
            "reactive_load_multipliers": (
                selected_profile["reactive_load_multipliers"]
            ),
        }

    worker_failures = sum(
        row["worker_error"] is not None
        for row in (*stage1_results, *stage2_results)
    )
    status = (
        "GO_ORDER2_ROOT_PREREGISTRATION"
        if (
            stage2_record is not None
            and stage2_record["stage2_pass"]
            and worker_failures == 0
        )
        else "NO_GO"
    )
    artifact = {
        "schema_version": (
            "case14_13tap_targeted_pq_fine_boundary_training_v1"
        ),
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_TARGETED_PQ_FINE_AC_FEASIBILITY_BOUNDARY"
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
        "stage2_record": stage2_record,
        "selected_candidate": (
            stage2_record
            if stage2_record is not None and stage2_record["stage2_pass"]
            else None
        ),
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
        "stage2_ac_call_count": len(stage2_results),
        "worker_failure_count": worker_failures,
        "stage2_record": (
            None
            if stage2_record is None
            else {
                "active_contrast_alpha": (
                    stage2_record["active_contrast_alpha"]
                ),
                "first8_feasible_count": (
                    stage2_record["first8_feasible_count"]
                ),
                "first16_feasible_count": (
                    stage2_record["first16_feasible_count"]
                ),
                "far_over_best_early_advantage": (
                    stage2_record["far_over_best_early_advantage"]
                ),
                "stage2_pass": stage2_record["stage2_pass"],
            }
        ),
    }, indent=2))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
