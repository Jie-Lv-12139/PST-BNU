#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    Case14PressureProfile,
    ROOT,
    load_case14_network,
    non_load_case_fingerprint,
)
from run_case14_13tap_congestion_training import _parallel_ac


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_pressure_continuation_preregistration.json"
)
SOURCE_PROFILE = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_training_local_probe_draw100_v1.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_pressure_continuation_training_v1.json"
)
BRANCHES = (0, 1, 2, 7)
ZERO = (0, 0, 0, 0)
FAR_SENTINEL = (-3, -4, -1, -1)
ALPHAS = (1.00, 1.04, 1.08, 1.12, 1.16, 1.20, 1.24)
UNIFORM_LOAD_SCALE = 1.17
FORMAL_ALPHA_INCREMENT = 0.02
PHYSICAL_TOLERANCE = 1e-6
RELATIVE_GAP_TOLERANCE = 0.02
MINIMUM_LOCAL_FEASIBLE_COUNT = 3
EXPECTED_SOURCE_SHA256 = (
    "183452f6d509114681730a3dcf9af286c6f3226d3b32b9bdcf627e1bb04d8e89"
)
EXPECTED_ANCHOR_FACTOR_SHA256 = (
    "5db13d4f2fcf3bc9e5a589c54b97206ec8c98983ff2c99262982d1df5e24c996"
)
EXPECTED_NON_LOAD_FINGERPRINT = (
    "d8b3e561d8c31cfb995c01dbe1fed8fc453763f362553f5fe12543cafffc4867"
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Preregistered original-AC pressure continuation for the "
            "zero-infeasible case14 campaign."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=60.0)
    return parser.parse_args()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _weighted_load_scale(factors: tuple[float, ...]) -> float:
    network = load_case14_network()
    base = tuple(float(bus.pd_mw) for bus in network.buses)
    return sum(load * factor for load, factor in zip(base, factors)) / sum(base)


def _continued_profile(
    anchor: tuple[float, ...],
    alpha: float,
    *,
    role: str,
) -> Case14PressureProfile:
    factors = (
        anchor
        if alpha == 1.0
        else tuple(
            UNIFORM_LOAD_SCALE
            + alpha * (value - UNIFORM_LOAD_SCALE)
            for value in anchor
        )
    )
    return Case14PressureProfile(
        name=f"case14_zero_infeasible_{role}_alpha{alpha:.4f}",
        load_scale=_weighted_load_scale(factors),
        bus_load_multipliers=factors,
        source=(
            "fixed_total_spatial_continuation:"
            "anchor_jitter_seed2026072202_draw0100"
        ),
    )


def _registered_taps() -> tuple[tuple[int, ...], ...]:
    taps: dict[tuple[int, ...], None] = {
        ZERO: None,
        FAR_SENTINEL: None,
    }
    for device in range(4):
        for delta in (-1, 1):
            row = list(FAR_SENTINEL)
            row[device] += delta
            taps[tuple(row)] = None
    for tap in ((4, 4, -1, 0), (3, 2, -4, 0), (2, 0, 0, -1)):
        taps[tap] = None
    return tuple(taps)


def _complete_ac_pass(row: dict[str, object]) -> bool:
    gap = row["relative_gap"]
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and gap is not None
        and float(gap) <= RELATIVE_GAP_TOLERANCE + 1e-12
        and row["worker_error"] is None
    )


def _zero_infeasibility_certificate(row: dict[str, object]) -> bool:
    return (
        row["solver_status"] == "INFEASIBLE"
        and row["objective"] is None
        and row["worker_error"] is None
    )


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite training artifact: {output}")
    if args.workers <= 0 or args.time_limit_seconds <= 0.0:
        raise ValueError("case14 continuation resources must be positive")
    preregistration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if preregistration["status"] != "PREREGISTERED_TRAINING_SCREEN_ONLY":
        raise ValueError("case14 zero-infeasible preregistration is not active")
    if _sha256_file(SOURCE_PROFILE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("case14 source profile artifact drifted")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    anchor_record = source["anchor"]
    anchor = tuple(float(value) for value in anchor_record["bus_load_multipliers"])
    if anchor_record["factor_sha256"] != EXPECTED_ANCHOR_FACTOR_SHA256:
        raise ValueError("case14 source anchor factor hash drifted")
    network = load_case14_network()
    if non_load_case_fingerprint(network) != EXPECTED_NON_LOAD_FINGERPRINT:
        raise ValueError("case14 non-load physical data drifted")
    if not math.isclose(
        _weighted_load_scale(anchor),
        UNIFORM_LOAD_SCALE,
        rel_tol=0.0,
        abs_tol=1e-12,
    ):
        raise ValueError("case14 source anchor weighted load scale drifted")

    taps = _registered_taps()
    local_taps = taps[1:10]
    profiles = tuple(
        _continued_profile(anchor, alpha, role="training")
        for alpha in ALPHAS
    )
    if len({profile.name for profile in profiles}) != len(profiles):
        raise ValueError("case14 continuation profile names must be unique")
    started = time.perf_counter()
    rows = _parallel_ac(
        tuple(
            (
                profile.name,
                profile.bus_load_multipliers,
                BRANCHES,
                tap,
                float(args.time_limit_seconds),
                RELATIVE_GAP_TOLERANCE,
            )
            for profile in profiles
            for tap in taps
        ),
        int(args.workers),
    )
    by_profile_tap = {
        (str(row["profile_name"]), tuple(row["tap_vector"])): row
        for row in rows
    }
    profile_records = []
    selected = None
    for alpha, profile in zip(ALPHAS, profiles):
        profile_rows = tuple(
            by_profile_tap[(profile.name, tap)]
            for tap in taps
        )
        zero = by_profile_tap[(profile.name, ZERO)]
        far = by_profile_tap[(profile.name, FAR_SENTINEL)]
        local_feasible_count = sum(
            _complete_ac_pass(by_profile_tap[(profile.name, tap)])
            for tap in local_taps
        )
        gate_pass = (
            _zero_infeasibility_certificate(zero)
            and _complete_ac_pass(far)
            and max(abs(value) for value in FAR_SENTINEL) >= 4
            and local_feasible_count >= MINIMUM_LOCAL_FEASIBLE_COUNT
        )
        record = {
            **profile.to_record(),
            "alpha": alpha,
            "zero_ac": zero,
            "far_sentinel_ac": far,
            "local_neighborhood_count": len(local_taps),
            "local_neighborhood_feasible_count": local_feasible_count,
            "registered_tap_feasible_count": sum(
                _complete_ac_pass(row) for row in profile_rows
            ),
            "zero_infeasibility_certificate": (
                _zero_infeasibility_certificate(zero)
            ),
            "training_gate_pass": gate_pass,
            "ac_rows": list(profile_rows),
        }
        profile_records.append(record)
        if selected is None and gate_pass:
            selected = record

    formal_profile = None
    if selected is not None:
        formal_alpha = float(selected["alpha"]) + FORMAL_ALPHA_INCREMENT
        formal_profile = _continued_profile(
            anchor,
            formal_alpha,
            role="formal_unopened",
        ).to_record() | {
            "alpha": formal_alpha,
            "opened_or_solved": False,
        }
    record = {
        "schema_version": (
            "case14_13tap_zero_infeasible_pressure_continuation_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_FEASIBILITY_RESTORATION_WINDOW"
            if selected is not None else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256_file(PREREGISTRATION),
        "source_profile": str(SOURCE_PROFILE.relative_to(ROOT)),
        "source_profile_sha256": EXPECTED_SOURCE_SHA256,
        "non_load_case_fingerprint": EXPECTED_NON_LOAD_FINGERPRINT,
        "pst_branch_indices": list(BRANCHES),
        "tap_domain_size": 13 ** 4,
        "registered_taps": [list(tap) for tap in taps],
        "training_alpha_ladder": list(ALPHAS),
        "selection_rule": (
            "smallest alpha with exact zero INFEASIBLE, complete far-sentinel "
            "AC PASS, and at least three complete local-neighborhood AC points"
        ),
        "profile_records": profile_records,
        "selected_training_profile": selected,
        "derived_unopened_formal_profile": formal_profile,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in rows
        ),
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_ONLY",
            "formal_profile_opened_or_solved": False,
            "formal_master_opened": False,
            "training_tap_truth_authorized_for_master": False,
            "cartesian_tap_domain_materialized": False,
        },
        "claim_limit": (
            "A pass authorizes an independent formal AC gate only. This "
            "artifact is not Luo, Kocuk-Luo, B2, nonenumeration, or closure "
            "evidence."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "selected_alpha": (
            None if selected is None else selected["alpha"]
        ),
        "selected_local_feasible_count": (
            None
            if selected is None
            else selected["local_neighborhood_feasible_count"]
        ),
        "formal_profile": formal_profile,
        "worker_failure_count": record["worker_failure_count"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None and record["worker_failure_count"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
