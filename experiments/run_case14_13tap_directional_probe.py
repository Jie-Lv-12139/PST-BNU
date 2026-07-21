#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from run_case14_13tap_congestion_training import _candidate_mechanism, _parallel_ac
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Probe a case14 load-pressure search direction with original AC."
    )
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--parent-profile", required=True)
    parser.add_argument("--child-profile", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--alphas", default="1,1.25,1.5,1.75,2,2.5,3")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=10.0)
    parser.add_argument("--placement", default="0,1,4,5")
    parser.add_argument("--tap-vector", default="4,3,0,-1")
    return parser.parse_args()


def _four_integers(value: str, label: str) -> tuple[int, int, int, int]:
    values = tuple(int(item) for item in value.split(","))
    if len(values) != 4:
        raise ValueError(f"{label} must contain four integers")
    return values


def _find_profile(record: dict, name: str) -> dict:
    profiles = record.get("profiles", record.get("profile_records", ()))
    matches = tuple(row for row in profiles if row["name"] == name)
    if len(matches) != 1:
        raise ValueError(f"expected one pressure profile named {name!r}")
    return matches[0]


def main() -> int:
    args = _parse_args()
    source = args.artifact if args.artifact.is_absolute() else ROOT / args.artifact
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite directional probe: {output}")
    record = json.loads(source.read_text(encoding="utf-8"))
    parent_row = _find_profile(record, args.parent_profile)
    child_row = _find_profile(record, args.child_profile)
    parent = np.asarray(parent_row["bus_load_multipliers"], dtype=float)
    child = np.asarray(child_row["bus_load_multipliers"], dtype=float)
    network = load_case14_network()
    base = np.asarray([bus.pd_mw for bus in network.buses], dtype=float)
    total = float(base @ parent)
    alphas = tuple(float(value) for value in args.alphas.split(","))
    placement = _four_integers(args.placement, "placement")
    tap_vector = _four_integers(args.tap_vector, "tap vector")
    profiles = []
    for alpha in alphas:
        factors = parent * np.exp(alpha * (np.log(child) - np.log(parent)))
        factors *= total / float(base @ factors)
        profiles.append((f"direction_alpha{alpha:.4f}", tuple(float(v) for v in factors)))
    requests = []
    for name, factors in profiles:
        requests.extend((
            (name, factors, placement, (0, 0, 0, 0), args.time_limit_seconds, 0.02),
            (name, factors, placement, tap_vector, args.time_limit_seconds, 0.02),
        ))
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=args.workers,
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        rows = _parallel_ac(tuple(requests), args.workers, pool=pool)
    summaries = []
    for name, factors in profiles:
        zero = next(row for row in rows if row["profile_name"] == name and row["tap_vector"] == [0, 0, 0, 0])
        far = next(row for row in rows if row["profile_name"] == name and row["tap_vector"] == list(tap_vector))
        physical = zero["physical_status"] == far["physical_status"] == "PASS"
        relative = (
            None if not physical
            else (float(zero["objective"]) - float(far["objective"])) / float(zero["objective"])
        )
        summaries.append({
            "profile_name": name,
            "alpha": float(name.removeprefix("direction_alpha")),
            "bus_load_multipliers": list(factors),
            "zero_ac": zero,
            "far_ac": far,
            "relative_improvement": relative,
            "mechanism": None if not physical else _candidate_mechanism(zero, far, network),
        })
    passing = tuple(
        row for row in summaries
        if row["relative_improvement"] is not None
        and row["relative_improvement"] >= 0.05
        and row["mechanism"]["economic_redispatch"]
        and row["mechanism"]["material_loop_flow_transfer"]
    )
    output_record = {
        "schema_version": "case14_13tap_directional_probe_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "POSITIVE_CANDIDATE" if passing else "NO_GO",
        "information_firewall": {
            "formal_m_may_read_this_artifact": False,
            "formal_m_may_read_taps_or_objectives": False,
        },
        "source_artifact": str(source),
        "parent_profile": args.parent_profile,
        "child_profile": args.child_profile,
        "pst_branch_indices": list(placement),
        "tap_vector": list(tap_vector),
        "rows": summaries,
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(output_record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output),
        "screen_result": output_record["screen_result"],
        "rows": [
            {"alpha": row["alpha"], "relative_improvement": row["relative_improvement"]}
            for row in summaries
        ],
        "wall_seconds": output_record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passing else 2


if __name__ == "__main__":
    raise SystemExit(main())
