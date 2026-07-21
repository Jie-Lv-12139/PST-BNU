#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import multiprocessing

from run_case14_13tap_congestion_training import (
    _candidate_mechanism,
    _coordinate_original_ac_search,
    _parallel_ac,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments" / "case14_13tap_coordinate_refinement_v1.json"
)


def _parse_placement(value: str) -> tuple[int, int, int, int]:
    branches = tuple(int(item) for item in value.split(","))
    if len(branches) != 4 or len(set(branches)) != 4:
        raise argparse.ArgumentTypeError("placement must contain four distinct branches")
    return branches


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Coordinate-refine a selected case14 original-AC training profile."
    )
    parser.add_argument("--pressure-artifact", type=Path, required=True)
    parser.add_argument("--profile-name", required=True)
    parser.add_argument("--placement", type=_parse_placement, action="append")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--relative-gap", type=float, default=0.02)
    return parser.parse_args()


def _profile_factors(record: dict, profile_name: str) -> tuple[float, ...]:
    profiles = record.get("profiles", record.get("profile_records", ()))
    matches = tuple(row for row in profiles if row["name"] == profile_name)
    if len(matches) != 1:
        raise ValueError(f"expected one pressure profile named {profile_name!r}")
    return tuple(float(value) for value in matches[0]["bus_load_multipliers"])


def main() -> int:
    args = _parse_args()
    source = (
        args.pressure_artifact
        if args.pressure_artifact.is_absolute()
        else ROOT / args.pressure_artifact
    )
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite coordinate refinement: {output}")
    source_record = json.loads(source.read_text(encoding="utf-8"))
    factors = _profile_factors(source_record, args.profile_name)
    placements = tuple(args.placement or ((0, 1, 4, 5),))
    profile = type("SelectedProfile", (), {
        "name": args.profile_name,
        "bus_load_multipliers": factors,
    })()
    started = time.perf_counter()
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(
        max_workers=args.workers,
        mp_context=context,
    ) as pool:
        zero_rows = _parallel_ac((
            (
                args.profile_name,
                factors,
                placements[0],
                (0, 0, 0, 0),
                args.time_limit_seconds,
                args.relative_gap,
            ),
        ), args.workers, pool=pool)
        searches = tuple(
            _coordinate_original_ac_search(
                profile,
                placement,
                workers=args.workers,
                pool=pool,
                time_limit=args.time_limit_seconds,
                relative_gap=args.relative_gap,
            )
            for placement in placements
        )
    zero = zero_rows[0]
    network = load_case14_network()
    summaries = []
    for search in searches:
        feasible = tuple(
            row for row in search["ac_rows"] if row["physical_status"] == "PASS"
        )
        far = tuple(
            row for row in feasible
            if max(abs(value) for value in row["tap_vector"]) >= 4
        )
        best = min(feasible, key=lambda row: float(row["objective"]), default=None)
        best_far = min(far, key=lambda row: float(row["objective"]), default=None)
        summaries.append({
            "pst_branch_indices": search["pst_branch_indices"],
            "local_coordinate_tap": search["local_coordinate_tap"],
            "far_coordinate_tap": search["far_coordinate_tap"],
            "best": best,
            "best_far": best_far,
            "best_relative_improvement": (
                None if best is None or zero["physical_status"] != "PASS"
                else (float(zero["objective"]) - float(best["objective"]))
                / float(zero["objective"])
            ),
            "best_far_relative_improvement": (
                None if best_far is None or zero["physical_status"] != "PASS"
                else (float(zero["objective"]) - float(best_far["objective"]))
                / float(zero["objective"])
            ),
            "best_far_mechanism": (
                None if best_far is None or zero["physical_status"] != "PASS"
                else _candidate_mechanism(zero, best_far, network)
            ),
            "ac_rows": search["ac_rows"],
        })
    record = {
        "schema_version": "case14_13tap_coordinate_refinement_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "information_firewall": {
            "formal_m_may_read_this_artifact": False,
            "formal_m_may_read_taps_or_objectives": False,
        },
        "source_pressure_artifact": str(source),
        "profile_name": args.profile_name,
        "profile_factor_sha256": next(
            row["factor_sha256"]
            for row in source_record.get("profiles", source_record.get("profile_records", ()))
            if row["name"] == args.profile_name
        ),
        "zero_ac": zero,
        "searches": summaries,
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    compact = [{
        "pst_branch_indices": row["pst_branch_indices"],
        "best_relative_improvement": row["best_relative_improvement"],
        "best_far_relative_improvement": row["best_far_relative_improvement"],
        "best_far_tap": (
            None if row["best_far"] is None else row["best_far"]["tap_vector"]
        ),
    } for row in summaries]
    print(json.dumps({
        "output": str(output),
        "status": record["status"],
        "searches": compact,
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
