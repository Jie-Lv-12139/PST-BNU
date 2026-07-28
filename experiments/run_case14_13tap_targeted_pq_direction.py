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
else:
    from case14_reactive_spatial_ac_support import (
        parallel_reactive_spatial_ac,
    )
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_targeted_pq_direction_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_direction_training_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _physical(row: dict, gap_tolerance: float) -> bool:
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["relative_gap"] is not None
        and float(row["relative_gap"]) <= gap_tolerance + 1e-12
        and row["worker_error"] is None
    )


def _exact_infeasible(row: dict) -> bool:
    return (
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def _maximum_loading(network, row: dict) -> float | None:
    if not row["branch_from_mva"] or not row["branch_to_mva"]:
        return None
    return max(
        max(
            abs(float(row["branch_from_mva"][index])),
            abs(float(row["branch_to_mva"][index])),
        )
        / branch.rate_a_mva
        for index, branch in enumerate(network.branches)
        if branch.status > 0 and branch.rate_a_mva > 0.0
    )


def targeted_direction(network, registration: dict):
    config = registration["targeted_direction"]
    active_delta = [0.0] * len(network.buses)
    reactive_delta = [0.0] * len(network.buses)
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    for bus_id, delta in config["source_multiplier_deltas"].items():
        position = positions[int(bus_id)]
        active_delta[position] = float(delta)
        reactive_delta[position] = float(delta)

    removed_mw = -sum(
        bus.pd_mw * active_delta[index]
        for index, bus in enumerate(network.buses)
        if active_delta[index] < 0.0
    )
    for bus_id, share in config["active_recipient_mw_shares"].items():
        position = positions[int(bus_id)]
        active_delta[position] = (
            removed_mw * float(share) / network.buses[position].pd_mw
        )
    if abs(sum(active_delta[index] * bus.pd_mw for index, bus in enumerate(network.buses))) > 1e-10:
        raise ValueError("targeted active direction does not preserve total P")
    if abs(sum(reactive_delta[index] * bus.qd_mvar for index, bus in enumerate(network.buses))) > 1e-10:
        raise ValueError("targeted reactive direction does not preserve total Q")
    return tuple(active_delta), tuple(reactive_delta), removed_mw


def _profile(
    network,
    anchor,
    active_center,
    alpha,
    direction_scale,
    active_delta,
    reactive_delta,
):
    base = tuple(
        float(active_center)
        + float(alpha) * (float(value) - float(active_center))
        for value in anchor
    )
    active = tuple(
        value + float(direction_scale) * delta
        for value, delta in zip(base, active_delta)
    )
    reactive = tuple(
        value + float(direction_scale) * delta
        for value, delta in zip(base, reactive_delta)
    )
    if min(active) <= 0.0 or min(reactive) <= 0.0:
        raise ValueError("targeted P/Q direction left the positive factor domain")
    positive_values = [
        value
        for index, bus in enumerate(network.buses)
        if bus.pd_mw > 0.0
        for value in (active[index], reactive[index])
    ]
    return {
        "active_load_multipliers": list(active),
        "reactive_load_multipliers": list(reactive),
        "active_load_mw": sum(
            bus.pd_mw * value for bus, value in zip(network.buses, active)
        ),
        "reactive_load_mvar": sum(
            bus.qd_mvar * value
            for bus, value in zip(network.buses, reactive)
        ),
        "joint_positive_multiplier_ratio": (
            max(positive_values) / min(positive_values)
        ),
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 sensitivity-derived targeted P/Q direction."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite targeted P/Q funnel: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_TARGETED_PQ_AC":
        raise ValueError("case14 targeted P/Q registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    anchor_source = registration["active_anchor_source"]
    anchor_payload = json.loads(
        (ROOT / anchor_source["path"]).read_text(encoding="utf-8")
    )
    selected = anchor_payload["selected_candidate"]
    if (
        selected["profile"]["name"] != anchor_source["profile_name"]
        or selected["pst_branch_indices"] != registration["placement"]
        or selected["far_tap_vector"] != registration["far_tap_vector"]
    ):
        raise ValueError("case14 targeted P/Q anchor identity drifted")
    sensitivity = json.loads(
        (
            ROOT / registration["sensitivity_source"]["path"]
        ).read_text(encoding="utf-8")
    )
    signs = {
        int(row["bus_id"]): (
            None
            if row["absolute_benefit_derivative"] is None
            else float(row["absolute_benefit_derivative"])
        )
        for row in sensitivity["derivatives"]
    }
    if not (
        signs[4] < 0.0
        and signs[14] > 0.0
        and signs[6] > 0.0
        and signs[9] > 0.0
        and signs[13] > 0.0
    ):
        raise ValueError("case14 targeted P/Q sensitivity signs drifted")

    early_source = registration["early_tap_source"]
    early_payload = json.loads(
        (ROOT / early_source["path"]).read_text(encoding="utf-8")
    )
    postzero = tuple(
        tuple(int(value) for value in tap)
        for tap in early_payload["early_master_taps"][1:17]
    )
    if list(map(list, postzero)) != early_source["taps"]:
        raise ValueError("case14 targeted P/Q early tap sequence drifted")

    network = load_case14_network()
    active_delta, reactive_delta, removed_mw = targeted_direction(
        network,
        registration,
    )
    grid = registration["profile_grid"]
    anchor = tuple(
        float(value)
        for value in selected["profile"]["bus_load_multipliers"]
    )
    profiles = []
    for alpha in grid["active_contrast_alphas"]:
        for direction_scale in grid["direction_scales"]:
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
                    f"targeted_pq_a{float(alpha):.4f}"
                    f"_t{float(direction_scale):.2f}"
                ),
                "active_contrast_alpha": float(alpha),
                "direction_scale": float(direction_scale),
                **profile,
            })
    if len(profiles) != int(grid["profile_count"]):
        raise ValueError("case14 targeted P/Q profile count drifted")

    placement = tuple(int(value) for value in registration["placement"])
    far = tuple(int(value) for value in registration["far_tap_vector"])
    gate = registration["ac_gate"]
    taps = (("zero", ZERO), ("far", far)) + tuple(
        (f"early_{index + 1:02d}", tap)
        for index, tap in enumerate(postzero)
    )
    tasks = []
    keys = []
    for profile_index, profile in enumerate(profiles):
        for role, tap in taps:
            keys.append((profile_index, role))
            tasks.append((
                f"{profile['profile_name']}_{role}",
                tuple(profile["active_load_multipliers"]),
                tuple(profile["reactive_load_multipliers"]),
                placement,
                tap,
                float(gate["time_limit_seconds"]),
                float(gate["relative_gap_tolerance"]),
            ))
    started = time.perf_counter()
    results = parallel_reactive_spatial_ac(tasks, int(args.workers))
    if len(results) != len(keys):
        raise ValueError("case14 targeted P/Q AC result count drifted")
    by_key = dict(zip(keys, results))

    records = []
    for profile_index, profile in enumerate(profiles):
        zero = by_key[(profile_index, "zero")]
        far_row = by_key[(profile_index, "far")]
        early = [
            by_key[(profile_index, f"early_{index + 1:02d}")]
            for index in range(16)
        ]
        physical_early = [
            row
            for row in early
            if _physical(row, float(gate["relative_gap_tolerance"]))
        ]
        physical_early_8 = [
            row
            for row in early[:8]
            if _physical(row, float(gate["relative_gap_tolerance"]))
        ]
        best_early = min(
            (float(row["objective"]) for row in physical_early),
            default=None,
        )
        far_physical = _physical(
            far_row,
            float(gate["relative_gap_tolerance"]),
        )
        zero_physical = _physical(
            zero,
            float(gate["relative_gap_tolerance"]),
        )
        zero_infeasible = _exact_infeasible(zero)
        zero_improvement = (
            (float(zero["objective"]) - float(far_row["objective"]))
            / float(zero["objective"])
            if zero_physical and far_physical else None
        )
        early_advantage = (
            (best_early - float(far_row["objective"])) / best_early
            if best_early is not None and far_physical else None
        )
        loading = _maximum_loading(network, far_row)
        feasible_zero_route = (
            zero_physical
            and zero_improvement is not None
            and zero_improvement
            >= float(gate["minimum_zero_to_far_improvement"])
        )
        infeasible_zero_route = zero_infeasible
        passed = (
            far_physical
            and (
                feasible_zero_route
                or (
                    bool(gate["zero_infeasible_route_allowed"])
                    and infeasible_zero_route
                )
            )
            and len(physical_early_8)
            >= int(gate["minimum_first8_feasible"])
            and len(physical_early)
            >= int(gate["minimum_first16_feasible"])
            and early_advantage is not None
            and early_advantage
            >= float(gate["minimum_far_over_early_advantage"])
            and loading is not None
            and loading >= float(gate["minimum_far_loading_ratio"])
        )
        eligible_for_root = (
            passed
            and profile["direction_scale"]
            in grid["root_eligible_direction_scales"]
        )
        records.append({
            **profile,
            "zero_ac": zero,
            "far_ac": far_row,
            "early_ac": early,
            "zero_route": (
                "FEASIBLE_ZERO"
                if feasible_zero_route
                else "EXACT_INFEASIBLE_ZERO"
                if infeasible_zero_route
                else "NO_VALID_ZERO_ROUTE"
            ),
            "first8_feasible_count": len(physical_early_8),
            "first16_feasible_count": len(physical_early),
            "best_early_objective": best_early,
            "zero_to_far_improvement": zero_improvement,
            "far_over_best_early_advantage": early_advantage,
            "far_maximum_loading_ratio": loading,
            "passed": passed,
            "eligible_for_root": eligible_for_root,
        })

    eligible = [row for row in records if row["eligible_for_root"]]
    minimal_change = min(
        eligible,
        key=lambda row: (
            row["direction_scale"],
            row["zero_route"] != "FEASIBLE_ZERO",
            -row["far_over_best_early_advantage"],
            row["active_contrast_alpha"],
        ),
        default=None,
    )
    minimum_ratio = min(
        eligible,
        key=lambda row: (
            row["joint_positive_multiplier_ratio"],
            -row["far_over_best_early_advantage"],
            row["direction_scale"],
            row["active_contrast_alpha"],
        ),
        default=None,
    )
    selected_for_root = []
    for role, row in (
        ("MINIMAL_DIRECTION_CHANGE", minimal_change),
        ("MINIMUM_MULTIPLIER_RATIO", minimum_ratio),
    ):
        if row is None:
            continue
        identity = (row["active_contrast_alpha"], row["direction_scale"])
        if any(
            (
                existing["active_contrast_alpha"],
                existing["direction_scale"],
            )
            == identity
            for existing in selected_for_root
        ):
            continue
        selected_for_root.append({"selection_role": role, **row})

    worker_failures = sum(
        row["worker_error"] is not None for row in results
    )
    status = (
        "GO_TWO_CANDIDATE_STRICT_ORDER2"
        if selected_for_root and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case14_13tap_targeted_pq_direction_training_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_SENSITIVITY_DERIVED_TOTAL_PQ_PRESERVING_DIRECTION"
        ),
        "zero_tap_feasibility_required": False,
        "tap_domain": registration["tap_domain"],
        "placement": list(placement),
        "far_tap_vector": list(far),
        "postzero_taps": list(map(list, postzero)),
        "active_multiplier_direction": list(active_delta),
        "reactive_multiplier_direction": list(reactive_delta),
        "endpoint_shifted_active_mw": removed_mw,
        "profile_count": len(profiles),
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "runtime_seconds": time.perf_counter() - started,
        "records": records,
        "selected_for_root": selected_for_root,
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
        "profile_count": len(profiles),
        "ac_call_count": len(results),
        "worker_failure_count": worker_failures,
        "passing_profile_count": sum(row["passed"] for row in records),
        "selected_for_root": [
            {
                "selection_role": row["selection_role"],
                "alpha": row["active_contrast_alpha"],
                "direction_scale": row["direction_scale"],
                "zero_route": row["zero_route"],
                "far_advantage": row["far_over_best_early_advantage"],
                "multiplier_ratio": row["joint_positive_multiplier_ratio"],
            }
            for row in selected_for_root
        ],
    }, indent=2))
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
