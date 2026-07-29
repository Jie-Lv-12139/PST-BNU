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
    from experiments.run_case14_13tap_targeted_pq_boundary_continuation import (
        _exact_infeasible,
        _maximum_loading,
        _physical,
    )
    from experiments.run_case14_13tap_targeted_pq_direction import (
        _profile,
        targeted_direction,
    )
else:
    from case14_reactive_spatial_ac_support import (
        parallel_reactive_spatial_ac,
    )
    from run_case14_13tap_targeted_pq_boundary_continuation import (
        _exact_infeasible,
        _maximum_loading,
        _physical,
    )
    from run_case14_13tap_targeted_pq_direction import (
        _profile,
        targeted_direction,
    )
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_targeted_pq_conditioning_bridge_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_conditioning_bridge_training_v1.json"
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


def _smooth_reactive_factors(network, factors, elasticity: float):
    base_total = sum(bus.qd_mvar for bus in network.buses)
    target_total = sum(
        bus.qd_mvar * float(value)
        for bus, value in zip(network.buses, factors)
    )
    center = target_total / base_total
    smoothed = tuple(
        center + float(elasticity) * (float(value) - center)
        for value in factors
    )
    if min(smoothed) <= 0.0:
        raise ValueError("conditioned reactive factors must stay positive")
    actual_total = sum(
        bus.qd_mvar * value
        for bus, value in zip(network.buses, smoothed)
    )
    if abs(actual_total - target_total) > 1e-9:
        raise ValueError("conditioned reactive total drifted")
    return smoothed, center


def _joint_positive_ratio(network, active, reactive) -> float:
    values = [
        value
        for index, bus in enumerate(network.buses)
        if bus.pd_mw > 0.0
        for value in (float(active[index]), float(reactive[index]))
    ]
    return max(values) / min(values)


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 targeted-P/Q total-Q conditioning bridge."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite conditioning bridge result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_CONDITIONING_BRIDGE_AC":
        raise ValueError("case14 conditioning bridge registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    authorization = registration["authorization_source"]
    authorized = json.loads(
        (ROOT / authorization["path"]).read_text(encoding="utf-8")
    )
    if (
        authorized["status"] != "GO_ORDER2_ROOT_PREREGISTRATION"
        or authorized["selected_candidate"]["active_contrast_alpha"]
        != authorization["active_contrast_alpha"]
        or authorized["selected_candidate"]["direction_scale"]
        != authorization["direction_scale"]
    ):
        raise ValueError("case14 conditioning authorization drifted")
    root_result = json.loads(
        (
            ROOT / registration["failed_root_source"]["path"]
        ).read_text(encoding="utf-8")
    )
    if (
        root_result["screen_result"] != "NO_GO"
        or root_result["floor"]["status"] != "SOLVER_FAILURE"
    ):
        raise ValueError("case14 conditioning root blocker drifted")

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
    early = tuple(
        tuple(int(value) for value in row["tap_vector"])
        for row in authorized["selected_candidate"]["early_ac"]
    )
    if len(early) != 16 or len(frozenset(early)) != 16:
        raise ValueError("case14 conditioning early sequence drifted")

    network = load_case14_network()
    active_delta, reactive_delta, shifted_mw = targeted_direction(
        network,
        source_registration,
    )
    grid = registration["profile_grid"]
    profiles = []
    for elasticity in grid["reactive_spatial_elasticities"]:
        for alpha in grid["active_contrast_alphas"]:
            raw = _profile(
                network,
                anchor,
                float(grid["active_center_multiplier"]),
                float(alpha),
                float(grid["direction_scale"]),
                active_delta,
                reactive_delta,
            )
            reactive, center = _smooth_reactive_factors(
                network,
                raw["reactive_load_multipliers"],
                float(elasticity),
            )
            active = tuple(
                float(value) for value in raw["active_load_multipliers"]
            )
            profiles.append({
                "profile_name": (
                    f"targeted_conditioned_a{float(alpha):.5f}"
                    f"_e{float(elasticity):.3f}"
                ),
                "active_contrast_alpha": float(alpha),
                "direction_scale": float(grid["direction_scale"]),
                "reactive_spatial_elasticity": float(elasticity),
                "reactive_uniform_center": center,
                "active_load_multipliers": list(active),
                "reactive_load_multipliers": list(reactive),
                "active_load_mw": sum(
                    bus.pd_mw * value
                    for bus, value in zip(network.buses, active)
                ),
                "reactive_load_mvar": sum(
                    bus.qd_mvar * value
                    for bus, value in zip(network.buses, reactive)
                ),
                "joint_positive_multiplier_ratio": (
                    _joint_positive_ratio(network, active, reactive)
                ),
            })
    if len(profiles) != int(grid["profile_count"]):
        raise ValueError("case14 conditioning profile count drifted")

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
        raise ValueError("case14 conditioning stage-one count drifted")
    stage1_by_key = dict(zip(stage1_keys, stage1_results))

    stage1_records = []
    retained_by_elasticity: dict[float, dict[str, object]] = {}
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
        elasticity = float(profile["reactive_spatial_elasticity"])
        if retained and elasticity not in retained_by_elasticity:
            retained_by_elasticity[elasticity] = record

    retained = [
        retained_by_elasticity[float(elasticity)]
        for elasticity in grid["reactive_spatial_elasticities"]
        if float(elasticity) in retained_by_elasticity
    ]
    stage2_tasks = []
    stage2_keys = []
    for retained_index, profile in enumerate(retained):
        for tap_index, tap in enumerate(early):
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
        raise ValueError("case14 conditioning stage-two count drifted")
    stage2_by_key = dict(zip(stage2_keys, stage2_results))

    gate = registration["stage2"]
    stage2_records = []
    for retained_index, profile in enumerate(retained):
        early_rows = [
            stage2_by_key[(retained_index, tap_index)]
            for tap_index in range(len(early))
        ]
        physical_early = [
            row for row in early_rows if _physical(row, gap_tolerance)
        ]
        physical_early8 = [
            row
            for row in early_rows[:8]
            if _physical(row, gap_tolerance)
        ]
        best_early = min(
            (float(row["objective"]) for row in physical_early),
            default=None,
        )
        far_objective = float(profile["far_ac"]["objective"])
        far_advantage = (
            (best_early - far_objective) / best_early
            if best_early is not None and best_early > 0.0
            else None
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
            "reactive_spatial_elasticity": (
                profile["reactive_spatial_elasticity"]
            ),
            "reactive_uniform_center": profile["reactive_uniform_center"],
            "joint_positive_multiplier_ratio": (
                profile["joint_positive_multiplier_ratio"]
            ),
            "zero_ac": profile["zero_ac"],
            "far_ac": profile["far_ac"],
            "far_maximum_loading_ratio": (
                profile["far_maximum_loading_ratio"]
            ),
            "early_ac": early_rows,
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
            float(row["reactive_spatial_elasticity"]),
            float(row["joint_positive_multiplier_ratio"]),
            float(row["active_contrast_alpha"]),
            -float(row["far_over_best_early_advantage"]),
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
            "case14_13tap_targeted_pq_conditioning_bridge_training_v1"
        ),
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_TOTAL_Q_PRESERVING_CONDITIONING_BRIDGE"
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
                "reactive_spatial_elasticity": (
                    selected["reactive_spatial_elasticity"]
                ),
                "joint_positive_multiplier_ratio": (
                    selected["joint_positive_multiplier_ratio"]
                ),
                "far_over_best_early_advantage": (
                    selected["far_over_best_early_advantage"]
                ),
            }
        ),
    }, indent=2))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
