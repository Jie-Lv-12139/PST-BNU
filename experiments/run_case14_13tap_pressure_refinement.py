#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from run_case14_13tap_congestion_training import (
    _candidate_mechanism,
    _parallel_ac,
)
from pst_decomp.case14_congestion_protocol import (
    Case14PressureProfile,
    ROOT,
    build_anchor_jitter_pressure_profiles,
    build_random_pressure_profiles,
    load_case14_network,
    rescale_pressure_profile,
)


DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments" / "case14_13tap_pressure_refinement_v1.json"
)
ANCHOR_DRAW_NAME = "random_seed2026072101_draw0042"
ANCHOR_SCALE = 1.17
ZERO_PLACEMENT = (0, 1, 4, 5)
CANDIDATES = (
    ("far_phase_projection", (0, 1, 2, 7), (-3, -4, -1, -1)),
    ("far_a", (0, 1, 4, 5), (4, 3, 0, -1)),
    ("far_b", (0, 1, 4, 5), (4, 3, 1, -1)),
    ("far_c", (0, 1, 4, 5), (-4, -4, 1, -1)),
    ("far_d", (0, 1, 4, 5), (4, 4, 1, -1)),
    ("local_diagnostic", (0, 5, 11, 14), (1, -1, 1, -1)),
)


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Refine the PARTIAL case14 AC training pressure near scale 1.17."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--profile-count", type=int, default=96)
    parser.add_argument("--seed", type=int, default=2026072201)
    parser.add_argument("--anchor-artifact", type=Path)
    parser.add_argument("--anchor-profile-name")
    parser.add_argument("--relative-log-sigma", type=float, default=0.08)
    parser.add_argument("--minimum-relative-factor", type=float, default=0.8)
    parser.add_argument("--maximum-relative-factor", type=float, default=1.2)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    parser.add_argument(
        "--candidate-labels",
        default=",".join(label for label, _branches, _taps in CANDIDATES),
        help="Comma-separated subset of the registered diagnostic candidates.",
    )
    return parser.parse_args()


def _artifact_anchor(path: Path, profile_name: str) -> Case14PressureProfile:
    record = json.loads(path.read_text(encoding="utf-8"))
    profiles = record.get("profiles", record.get("profile_records", ()))
    matches = tuple(row for row in profiles if row["name"] == profile_name)
    if len(matches) != 1:
        raise ValueError(f"expected one anchor profile named {profile_name!r}")
    row = matches[0]
    return Case14PressureProfile(
        name=row["name"],
        load_scale=float(row["load_scale"]),
        bus_load_multipliers=tuple(
            float(value) for value in row["bus_load_multipliers"]
        ),
        source=f"artifact_anchor:{path.name}",
    )


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite pressure refinement: {output}")
    network = load_case14_network()
    if args.anchor_artifact is not None:
        if not args.anchor_profile_name:
            raise ValueError("--anchor-profile-name is required with --anchor-artifact")
        anchor_path = (
            args.anchor_artifact
            if args.anchor_artifact.is_absolute()
            else ROOT / args.anchor_artifact
        )
        anchor = _artifact_anchor(anchor_path, args.anchor_profile_name)
    else:
        random_profiles = build_random_pressure_profiles(
            network,
            seed=2026072101,
            profile_count=96,
            minimum_scale=0.96,
            maximum_scale=1.2,
            spatial_log_sigma=0.8,
            minimum_spatial_factor=0.2,
            maximum_spatial_factor=4.0,
        )
        anchor_base, = tuple(
            profile for profile in random_profiles if profile.name == ANCHOR_DRAW_NAME
        )
        anchor = rescale_pressure_profile(anchor_base, ANCHOR_SCALE)
    jitters = build_anchor_jitter_pressure_profiles(
        network,
        anchor_factors=anchor.bus_load_multipliers,
        seed=args.seed,
        profile_count=args.profile_count,
        relative_log_sigma=args.relative_log_sigma,
        minimum_relative_factor=args.minimum_relative_factor,
        maximum_relative_factor=args.maximum_relative_factor,
    )
    profiles = (anchor, *jitters)
    requested_labels = tuple(
        label.strip() for label in args.candidate_labels.split(",") if label.strip()
    )
    candidates = tuple(row for row in CANDIDATES if row[0] in requested_labels)
    if not candidates or {row[0] for row in candidates} != set(requested_labels):
        raise ValueError("--candidate-labels contains an unknown or empty selection")
    requests = (("zero", ZERO_PLACEMENT, (0, 0, 0, 0)), *candidates)
    tasks = tuple(
        (
            profile.name,
            profile.bus_load_multipliers,
            branches,
            taps,
            args.time_limit_seconds,
            0.02,
        )
        for profile in profiles
        for _label, branches, taps in requests
    )
    labels = {
        (profile.name, tuple(branches), tuple(taps)): label
        for profile in profiles
        for label, branches, taps in requests
    }
    started = time.perf_counter()
    rows = _parallel_ac(tasks, args.workers)
    zero_by_profile = {
        row["profile_name"]: row
        for row in rows
        if labels[(
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        )] == "zero"
    }
    evaluated = []
    for row in rows:
        label = labels[(
            row["profile_name"],
            tuple(row["pst_branch_indices"]),
            tuple(row["tap_vector"]),
        )]
        if label == "zero":
            continue
        zero = zero_by_profile[row["profile_name"]]
        physical = (
            zero["physical_status"] == "PASS"
            and row["physical_status"] == "PASS"
        )
        improvement = (
            None if not physical
            else float(zero["objective"]) - float(row["objective"])
        )
        relative = (
            None if improvement is None
            else improvement / float(zero["objective"])
        )
        mechanism = (
            None if not physical else _candidate_mechanism(zero, row, network)
        )
        far = max(abs(value) for value in row["tap_vector"]) >= 4
        gate = bool(
            label.startswith("far_")
            and far
            and relative is not None
            and relative >= 0.05
            and mechanism["economic_redispatch"]
            and mechanism["material_loop_flow_transfer"]
        )
        evaluated.append({
            **row,
            "candidate_label": label,
            "zero_objective": zero["objective"],
            "absolute_improvement": improvement,
            "relative_improvement": relative,
            "far_tap": far,
            "mechanism": mechanism,
            "training_gate_pass": gate,
        })
    passing = tuple(row for row in evaluated if row["training_gate_pass"])
    winner = min(
        passing,
        key=lambda row: (row["objective"], row["profile_name"], row["tap_vector"]),
        default=None,
    )
    record = {
        "schema_version": "case14_13tap_pressure_refinement_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if winner else "NO_GO",
        "information_firewall": {
            "formal_m_may_read_this_artifact": False,
            "formal_m_may_read_taps_or_objectives": False,
        },
        "anchor": anchor.to_record(),
        "jitter_configuration": {
            "seed": args.seed,
            "profile_count": args.profile_count,
            "relative_log_sigma": args.relative_log_sigma,
            "minimum_relative_factor": args.minimum_relative_factor,
            "maximum_relative_factor": args.maximum_relative_factor,
            "active_load_total_rule": "exactly_preserved_at_scale_1p17",
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
        },
        "candidate_definitions": [
            {"label": label, "pst_branch_indices": list(branches), "tap_vector": list(taps)}
            for label, branches, taps in candidates
        ],
        "profiles": [profile.to_record() for profile in profiles],
        "zero_ac_rows": list(zero_by_profile.values()),
        "candidate_ac_rows": evaluated,
        "best_training_candidate": winner,
        "worker_failure_count": sum(row["worker_error"] is not None for row in rows),
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output),
        "status": record["status"],
        "screen_result": record["screen_result"],
        "zero_feasible_count": sum(
            row["physical_status"] == "PASS" for row in zero_by_profile.values()
        ),
        "winner": (
            None if winner is None else {
                "profile_name": winner["profile_name"],
                "candidate_label": winner["candidate_label"],
                "pst_branch_indices": winner["pst_branch_indices"],
                "tap_vector": winner["tap_vector"],
                "relative_improvement": winner["relative_improvement"],
            }
        ),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if winner else 2


if __name__ == "__main__":
    raise SystemExit(main())
