#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from experiments.run_case24_13tap_restoration_ac_funnel import (
    CASE_PATH,
    ROOT,
    _adjudicate,
    _parallel,
    _reactive_factors,
    _sha256,
)
from pst_decomp.matpower_case import load_pglib_case


PREREGISTRATION = (
    ROOT / "experiments/case24_13tap_directional_path_ac_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results/experiments/case24_13tap_directional_path_ac_v1.json"
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Complete the frozen RTS-24 selected directional AC path."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def _load_preregistration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_MISSING_PATH_AC":
        raise ValueError("case24 directional path is not frozen")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    return registration, hashlib.sha256(raw).hexdigest()


def _unique_row(rows, predicate, label: str) -> dict[str, object]:
    matches = tuple(row for row in rows if predicate(row))
    if len(matches) != 1:
        raise ValueError(f"case24 inherited {label} row count drifted")
    return matches[0]


def _render(record: dict[str, object]) -> str:
    decision = record["path_decision"]
    far = decision["best_far"]
    return "\n".join(
        (
            "# RTS-24 Two-PST 13-Position Directional AC Path",
            "",
            f"Status: `{record['status']}`",
            f"Physical near count: `{decision['physical_near_count']}`",
            f"Physical far count: `{decision['physical_far_count']}`",
            f"Best far tap: `{far['tap_vector'] if far else None}`",
            "",
            "This completes the frozen training path only. A GO releases one",
            "separately frozen unchanged-Clarabel order-two root compatibility solve.",
            "",
        )
    )


def main() -> int:
    args = _parse_args()
    if args.workers < 1:
        raise ValueError("workers must be positive")
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists() or output.with_suffix(".md").exists():
        raise FileExistsError(f"refusing to overwrite case24 path result: {output}")

    registration, registration_sha = _load_preregistration()
    threshold_path = ROOT / registration["threshold_result"]["path"]
    threshold = json.loads(threshold_path.read_text(encoding="utf-8"))
    selected = threshold["selected_candidate"]
    expected = registration["selected_threshold_candidate"]
    identity = (
        selected["candidate_id"],
        selected["pst_branch_indices"],
        selected["endpoint_tap"],
        selected["load_scale"],
        selected["reactive_elasticity"],
        selected["admission_mode"],
    )
    expected_identity = (
        expected["candidate_id"],
        expected["pst_branch_indices"],
        expected["endpoint_tap"],
        expected["load_scale"],
        expected["reactive_elasticity"],
        expected["admission_mode"],
    )
    if identity != expected_identity:
        raise ValueError("case24 selected threshold candidate drifted")

    inherited_zero = _unique_row(
        threshold["all_ac_rows"],
        lambda row: (
            row["candidate_id"] is None
            and row["name"] == "zero_s1.0250_e0.50"
        ),
        "zero",
    )
    inherited_endpoint = _unique_row(
        threshold["all_ac_rows"],
        lambda row: (
            row["candidate_id"] == "pair_03_23"
            and row["name"] == "pair_03_23_s1.0250_e0.50"
        ),
        "endpoint",
    )
    if inherited_zero["solver_status"] != "INFEASIBLE":
        raise ValueError("case24 inherited zero row is not exact infeasible")
    if inherited_endpoint["physical_status"] != "PASS":
        raise ValueError("case24 inherited endpoint is not physical")

    network = load_pglib_case(CASE_PATH)
    transfer = tuple(
        float(value) for value in registration["transfer_only_active_factors"]
    )
    scale = float(expected["load_scale"])
    elasticity = float(expected["reactive_elasticity"])
    active = tuple(scale * value for value in transfer)
    reactive = _reactive_factors(active, elasticity)
    branches = tuple(expected["pst_branch_indices"])
    config = registration["solver"]
    tasks = tuple(
        (
            f"pair_03_23_s1.0250_e0.50_a{amplitude}",
            "pair_03_23",
            elasticity,
            amplitude,
            branches,
            tuple(tap),
            active,
            reactive,
            float(config["time_limit_seconds"]),
            float(config["relative_gap_tolerance"]),
        )
        for amplitude, tap in enumerate(
            registration["missing_path_taps"],
            start=1,
        )
    )
    started = time.perf_counter()
    new_rows = _parallel(tasks, int(args.workers))
    endpoint = {
        **inherited_endpoint,
        "amplitude": 6,
    }
    complete_path = (*new_rows, endpoint)
    decision = _adjudicate(
        inherited_zero,
        complete_path,
        network,
        registration["go_gate"],
    )
    worker_failures = sum(row["worker_error"] is not None for row in new_rows)
    status = (
        "GO_STRICT_ORDER2_ROOT"
        if decision["passed"] and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case24_13tap_directional_path_ac_v1",
        "status": status,
        "claim_scope": "ORIGINAL_AC_TRAINING_PATH_ONLY_NOT_KOCUK_LUO_CLOSURE",
        "network": {
            "name": network.name,
            "source_sha256": network.source_sha256,
        },
        "selected_case": expected,
        "tap_domain": {
            "pst_count": 2,
            "positions_per_pst": 13,
            "step_degrees": 2.5,
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 169,
            "cartesian_domain_expanded": False,
        },
        "inherited_zero_row": inherited_zero,
        "inherited_endpoint_row": inherited_endpoint,
        "new_path_rows": list(new_rows),
        "complete_path_rows": list(complete_path),
        "path_decision": decision,
        "new_ac_call_count": len(new_rows),
        "inherited_ac_row_count": 2,
        "worker_failure_count": worker_failures,
        "wall_seconds": time.perf_counter() - started,
        "threshold_result_path": str(threshold_path.relative_to(ROOT)),
        "threshold_result_sha256": _sha256(threshold_path),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "information_firewall": registration["information_firewall"],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(artifact, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output.with_suffix(".md").write_text(_render(artifact), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": status,
                "output": str(output.relative_to(ROOT)),
                "new_ac_call_count": len(new_rows),
                "worker_failure_count": worker_failures,
                "path_decision": decision,
                "wall_seconds": artifact["wall_seconds"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if worker_failures == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
