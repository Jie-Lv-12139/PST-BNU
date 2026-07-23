#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_ac_sensitivity_support import parallel_ac_diagnostics
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


PREREGISTRATION = (
    ROOT / "experiments" / "case14_13tap_qv_sensitivity_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_qv_sensitivity_training_v1.json"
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


def _activity(row: dict, network) -> dict:
    if not row["vm"]:
        return {}
    voltage_margins = [
        {
            "bus_id": bus.bus_id,
            "vm": value,
            "lower_margin": value - bus.vmin,
            "upper_margin": bus.vmax - value,
        }
        for bus, value in zip(network.buses, row["vm"])
    ]
    q_margins = [
        {
            "generator_index": index,
            "bus_id": gen.bus_id,
            "qg_mvar": value,
            "lower_margin": value - gen.qmin_mvar,
            "upper_margin": gen.qmax_mvar - value,
        }
        for index, (gen, value) in enumerate(
            zip(network.generators, row["qg_mvar"])
        )
    ]
    branch_ratios = [
        {
            "branch_index": index,
            "from_bus": branch.from_bus,
            "to_bus": branch.to_bus,
            "loading_ratio": max(from_mva, to_mva) / branch.rate_a_mva,
        }
        for index, (branch, from_mva, to_mva) in enumerate(
            zip(
                network.branches,
                row["branch_from_mva"],
                row["branch_to_mva"],
            )
        )
    ]
    return {
        "minimum_voltage_margin": min(
            min(item["lower_margin"], item["upper_margin"])
            for item in voltage_margins
        ),
        "active_voltage_bounds": [
            item for item in voltage_margins
            if min(item["lower_margin"], item["upper_margin"]) <= 1e-4
        ],
        "active_reactive_bounds": [
            item for item in q_margins
            if min(item["lower_margin"], item["upper_margin"]) <= 1e-4
        ],
        "maximum_branch_loading_ratio": max(
            item["loading_ratio"] for item in branch_ratios
        ),
        "top_branch_loading": sorted(
            branch_ratios,
            key=lambda item: -item["loading_ratio"],
        )[:5],
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case14 Q/V-constrained far-benefit sensitivity screen."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite sensitivity screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_QV_SENSITIVITY_SCREEN":
        raise ValueError("case14 Q/V sensitivity registration is inactive")
    source = registration["source_training_artifact"]
    source_path = ROOT / source["path"]
    if _sha256(source_path) != source["sha256"]:
        raise ValueError("case14 Q/V sensitivity source drifted")
    for frozen in registration["source_freeze"]:
        if _sha256(ROOT / frozen["path"]) != frozen["sha256"]:
            raise ValueError(f"registered source drifted: {frozen['path']}")
    source_result = json.loads(source_path.read_text(encoding="utf-8"))
    selected = source_result["selected_candidate"]
    if (
        selected["profile"]["name"] != source["selected_profile"]
        or selected["pst_branch_indices"] != source["pst_branch_indices"]
        or selected["far_tap_vector"] != source["far_tap_vector"]
    ):
        raise ValueError("case14 Q/V sensitivity anchor drifted")

    network = load_case14_network()
    factors = tuple(float(value) for value in selected["profile"]["bus_load_multipliers"])
    positive = tuple(
        index for index, bus in enumerate(network.buses) if bus.pd_mw > 0.0
    )
    config = registration["finite_difference"]
    step = float(config["absolute_multiplier_step"])
    profiles = [("base", factors, None, 0)]
    for target in positive:
        donor_total = sum(
            network.buses[index].pd_mw for index in positive if index != target
        )
        for sign in (-1, 1):
            row = list(factors)
            row[target] += sign * step
            compensation = (
                sign * step * network.buses[target].pd_mw / donor_total
            )
            for donor in positive:
                if donor != target:
                    row[donor] -= compensation
            profiles.append((
                f"bus{network.buses[target].bus_id}_{'plus' if sign > 0 else 'minus'}",
                tuple(row),
                network.buses[target].bus_id,
                sign,
            ))
    if len(profiles) != int(config["profile_count_including_base"]):
        raise ValueError("case14 sensitivity profile count drifted")
    branches = tuple(source["pst_branch_indices"])
    far = tuple(source["far_tap_vector"])
    tasks = tuple(
        (
            name,
            profile_factors,
            branches,
            tap,
            float(config["time_limit_seconds"]),
            float(config["relative_gap_tolerance"]),
        )
        for name, profile_factors, _bus, _sign in profiles
        for tap in (ZERO, far)
    )
    started = time.perf_counter()
    rows = parallel_ac_diagnostics(tasks, int(args.workers))
    by_key = {
        (row["profile_name"], tuple(row["tap_vector"])): row for row in rows
    }
    profile_records = []
    for name, profile_factors, bus_id, sign in profiles:
        zero = by_key[(name, ZERO)]
        far_row = by_key[(name, far)]
        both_physical = _physical(
            zero,
            float(config["relative_gap_tolerance"]),
        ) and _physical(far_row, float(config["relative_gap_tolerance"]))
        benefit = (
            float(zero["objective"]) - float(far_row["objective"])
            if both_physical else None
        )
        relative = (
            benefit / float(zero["objective"]) if benefit is not None else None
        )
        profile_records.append({
            "profile_name": name,
            "target_bus_id": bus_id,
            "sign": sign,
            "bus_load_multipliers": list(profile_factors),
            "zero_ac": zero,
            "far_ac": far_row,
            "both_physical": both_physical,
            "absolute_far_benefit": benefit,
            "relative_far_benefit": relative,
            "zero_activity": _activity(zero, network),
            "far_activity": _activity(far_row, network),
        })
    records_by_key = {
        (row["target_bus_id"], row["sign"]): row
        for row in profile_records if row["target_bus_id"] is not None
    }
    derivatives = []
    for target in positive:
        bus_id = network.buses[target].bus_id
        minus = records_by_key[(bus_id, -1)]
        plus = records_by_key[(bus_id, 1)]
        central = minus["both_physical"] and plus["both_physical"]
        derivatives.append({
            "bus_id": bus_id,
            "central_difference_available": central,
            "absolute_benefit_derivative": (
                (
                    plus["absolute_far_benefit"]
                    - minus["absolute_far_benefit"]
                ) / (2.0 * step)
                if central else None
            ),
            "relative_benefit_derivative": (
                (
                    plus["relative_far_benefit"]
                    - minus["relative_far_benefit"]
                ) / (2.0 * step)
                if central else None
            ),
        })
    base = profile_records[0]
    available = sum(row["central_difference_available"] for row in derivatives)
    passed = (
        base["both_physical"]
        and not any(row["worker_error"] for row in rows)
        and available >= 6
    )
    result = {
        "schema_version": "case14_13tap_qv_sensitivity_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_SENSITIVITY_MAP" if passed else "NO_GO",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "profile_records": profile_records,
        "derivatives": derivatives,
        "ranked_absolute_benefit_derivatives": sorted(
            (row for row in derivatives if row["central_difference_available"]),
            key=lambda row: -abs(row["absolute_benefit_derivative"]),
        ),
        "central_derivative_count": available,
        "worker_failure_count": sum(row["worker_error"] is not None for row in rows),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "base_relative_far_benefit": base["relative_far_benefit"],
        "central_derivative_count": available,
        "top_derivatives": result["ranked_absolute_benefit_derivatives"][:5],
        "worker_failure_count": result["worker_failure_count"],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
