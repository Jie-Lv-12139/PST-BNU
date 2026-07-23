#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT, build_case14_study
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    solve_factorized_master,
)
from run_case14_13tap_congestion_training import _parallel_ac
from run_case14_13tap_zero_infeasible_pressure_continuation import (
    EXPECTED_SOURCE_SHA256,
    FAR_SENTINEL,
    RELATIVE_GAP_TOLERANCE,
    SOURCE_PROFILE,
    ZERO,
    _complete_ac_pass,
    _continued_profile,
    _zero_infeasibility_certificate,
)


PREREGISTRATION = (
    ROOT / "experiments"
    / "case14_13tap_zero_infeasible_early_master_width_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results" / "experiments"
    / "case14_13tap_zero_infeasible_early_master_width_training_v1.json"
)
ALPHAS = (
    1.00775,
    1.00800,
    1.00825,
    1.00850,
    1.00875,
    1.00900,
    1.00925,
    1.00950,
    1.00975,
    1.01000,
)


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(
        description="AC-width screen over deterministic early case14 master taps."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--time-limit-seconds", type=float, default=60.0)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _early_master_taps(count: int) -> tuple[tuple[int, ...], ...]:
    study = build_case14_study((0, 1, 2, 7))
    workspace = FactorizedMasterWorkspace(study, 0.0)
    excluded: list[tuple[int, ...]] = []
    taps = []
    for _ in range(count):
        master = solve_factorized_master(
            study,
            (),
            0.0,
            excluded_tap_vectors=tuple(excluded),
            workspace=workspace,
        )
        if master.status != "optimal":
            raise ValueError("factorized early-master sequence became infeasible")
        taps.append(master.selected_tap_vector)
        excluded.append(master.selected_tap_vector)
    return tuple(taps)


def main() -> int:
    args = _parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite width screen: {output}")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_WIDTH_SCREEN":
        raise ValueError("case14 early-master width registration is not active")
    if _sha256(SOURCE_PROFILE) != EXPECTED_SOURCE_SHA256:
        raise ValueError("case14 early-master source anchor drifted")
    early_taps = _early_master_taps(len(registration["early_master_taps"]))
    registered_taps = tuple(
        tuple(int(value) for value in tap)
        for tap in registration["early_master_taps"]
    )
    if early_taps != registered_taps or early_taps[0] != ZERO:
        raise ValueError("case14 deterministic master sequence drifted")
    source = json.loads(SOURCE_PROFILE.read_text(encoding="utf-8"))
    anchor = tuple(float(x) for x in source["anchor"]["bus_load_multipliers"])
    profiles = tuple(
        _continued_profile(anchor, alpha, role="master_width_training")
        for alpha in ALPHAS
    )
    taps = tuple(dict.fromkeys((*early_taps, FAR_SENTINEL)))
    started = time.perf_counter()
    rows = _parallel_ac(
        tuple(
            (
                profile.name,
                profile.bus_load_multipliers,
                (0, 1, 2, 7),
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
    records = []
    selected = None
    for alpha, profile in zip(ALPHAS, profiles):
        zero = by_profile_tap[(profile.name, ZERO)]
        far = by_profile_tap[(profile.name, FAR_SENTINEL)]
        postzero = early_taps[1:]
        feasible = tuple(
            tap
            for tap in postzero
            if _complete_ac_pass(by_profile_tap[(profile.name, tap)])
        )
        first8 = postzero[:8]
        first16 = postzero[:16]
        feasible_first8 = sum(tap in feasible for tap in first8)
        feasible_first16 = sum(tap in feasible for tap in first16)
        best_early_objective = min(
            (
                float(by_profile_tap[(profile.name, tap)]["objective"])
                for tap in feasible
            ),
            default=math.inf,
        )
        far_advantage = (
            (best_early_objective - float(far["objective"]))
            / best_early_objective
            if _complete_ac_pass(far) and math.isfinite(best_early_objective)
            else None
        )
        gate = (
            _zero_infeasibility_certificate(zero)
            and _complete_ac_pass(far)
            and feasible_first8 >= 2
            and feasible_first16 >= 4
            and len(feasible) >= 8
            and far_advantage is not None
            and far_advantage >= 0.02
        )
        record = {
            **profile.to_record(),
            "alpha": alpha,
            "zero_ac": zero,
            "far_ac": far,
            "feasible_first8_count": feasible_first8,
            "feasible_first16_count": feasible_first16,
            "feasible_postzero_count": len(feasible),
            "feasible_postzero_taps": [list(tap) for tap in feasible],
            "best_early_objective": (
                best_early_objective
                if math.isfinite(best_early_objective) else None
            ),
            "far_relative_advantage_over_best_early": far_advantage,
            "training_gate_pass": gate,
        }
        records.append(record)
        if selected is None and gate:
            selected = record
    formal = None
    if selected is not None:
        formal_alpha = float(selected["alpha"]) + 0.0001
        formal = (
            _continued_profile(anchor, formal_alpha, role="formal_unopened")
            .to_record()
            | {"alpha": formal_alpha, "opened_or_solved": False}
        )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    result = {
        "schema_version": (
            "case14_13tap_zero_infeasible_early_master_width_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "POSITIVE_BROAD_EARLY_MASTER_BASIN"
            if selected is not None and worker_failures == 0 else "NO_GO"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "training_alpha_grid": list(ALPHAS),
        "early_master_taps": [list(tap) for tap in early_taps],
        "profile_records": records,
        "selected_training_profile": selected,
        "derived_unopened_formal_profile": formal,
        "worker_failure_count": worker_failures,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": {
            "scope": "TRAINING_ONLY",
            "master_received_training_truth": False,
            "formal_scenarios_opened": False,
            "cartesian_tap_domain_materialized": False,
        },
        "claim_limit": "Case-design screen only; no M or closure claim.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "selected_alpha": None if selected is None else selected["alpha"],
        "selected_feasible_first8": (
            None if selected is None else selected["feasible_first8_count"]
        ),
        "selected_feasible_first16": (
            None if selected is None else selected["feasible_first16_count"]
        ),
        "selected_feasible_postzero": (
            None if selected is None else selected["feasible_postzero_count"]
        ),
        "formal_profile": formal,
        "worker_failure_count": worker_failures,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["screen_result"].startswith("POSITIVE") else 2


if __name__ == "__main__":
    raise SystemExit(main())
