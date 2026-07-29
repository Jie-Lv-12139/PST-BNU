#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from experiments.run_case24_13tap_restoration_ac_funnel import (
    CASE_PATH,
    PHYSICAL_TOLERANCE,
    ROOT,
    _exact_infeasible,
    _maximum_loading,
    _parallel,
    _physical,
    _reactive_factors,
    _sha256,
)
from pst_decomp.matpower_case import load_pglib_case


PREREGISTRATION = (
    ROOT / "experiments/case24_13tap_ac_threshold_ladder_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results/experiments/case24_13tap_ac_threshold_ladder_v1.json"
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the frozen RTS-24 zero/far original-AC scale ladder."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def _load_preregistration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_THRESHOLD_AC":
        raise ValueError("case24 threshold ladder is not frozen")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    return registration, hashlib.sha256(raw).hexdigest()


def _render(record: dict[str, object]) -> str:
    selected = record["selected_candidate"]
    return "\n".join(
        (
            "# RTS-24 Two-PST 13-Position AC Threshold Ladder",
            "",
            f"Status: `{record['status']}`",
            f"Selected candidate: `{selected['candidate_id'] if selected else None}`",
            f"Selected scale: `{selected['load_scale'] if selected else None}`",
            f"Selected mode: `{selected['admission_mode'] if selected else None}`",
            "",
            "This threshold ladder reuses only six frozen endpoint directions.",
            "It is training evidence, not Kocuk-Luo or formal-case closure.",
            "",
        )
    )


def main() -> int:
    args = _parse_args()
    if args.workers < 1:
        raise ValueError("workers must be positive")
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists() or output.with_suffix(".md").exists():
        raise FileExistsError(f"refusing to overwrite case24 threshold ladder: {output}")

    registration, registration_sha = _load_preregistration()
    network = load_pglib_case(CASE_PATH)
    transfer_factors = tuple(
        float(value) for value in registration["transfer_only_active_factors"]
    )
    scales = tuple(float(value) for value in registration["load_scales"])
    elasticities = tuple(
        float(value) for value in registration["reactive_elasticities"]
    )
    candidates = tuple(registration["candidate_endpoints"])
    config = registration["solver"]

    first_branches = tuple(candidates[0]["pst_branch_indices"])
    tasks = []
    for scale in scales:
        active = tuple(scale * value for value in transfer_factors)
        expected_total = scale * float(registration["base_total_load_mw"])
        actual_total = sum(
            bus.pd_mw * active[index] for index, bus in enumerate(network.buses)
        )
        if abs(actual_total - expected_total) > 1e-8:
            raise ValueError("case24 threshold active-load total drifted")
        for elasticity in elasticities:
            reactive = _reactive_factors(active, elasticity)
            tasks.append(
                (
                    f"zero_s{scale:.4f}_e{elasticity:.2f}",
                    None,
                    elasticity,
                    0,
                    first_branches,
                    (0, 0),
                    active,
                    reactive,
                    float(config["time_limit_seconds"]),
                    float(config["relative_gap_tolerance"]),
                )
            )
            for candidate in candidates:
                tasks.append(
                    (
                        f"{candidate['candidate_id']}_s{scale:.4f}_e{elasticity:.2f}",
                        candidate["candidate_id"],
                        elasticity,
                        6,
                        tuple(candidate["pst_branch_indices"]),
                        tuple(candidate["endpoint_tap"]),
                        active,
                        reactive,
                        float(config["time_limit_seconds"]),
                        float(config["relative_gap_tolerance"]),
                    )
                )

    started = time.perf_counter()
    rows = _parallel(tuple(tasks), int(args.workers))
    zero_by_key = {
        (float(row["reactive_elasticity"]), float(scale)): row
        for scale in scales
        for row in rows
        if row["candidate_id"] is None
        and row["name"].startswith(f"zero_s{scale:.4f}_")
    }
    gate = registration["go_gate"]
    records = []
    for scale in scales:
        for elasticity in elasticities:
            zero = zero_by_key[(elasticity, scale)]
            for candidate in candidates:
                matches = tuple(
                    row
                    for row in rows
                    if row["candidate_id"] == candidate["candidate_id"]
                    and float(row["reactive_elasticity"]) == elasticity
                    and row["name"].startswith(
                        f"{candidate['candidate_id']}_s{scale:.4f}_"
                    )
                )
                if len(matches) != 1:
                    raise ValueError("case24 threshold endpoint count drifted")
                far = matches[0]
                zero_physical = _physical(zero)
                zero_infeasible = _exact_infeasible(zero)
                far_physical = _physical(far)
                loading = _maximum_loading(network, far) if far_physical else None
                benefit = (
                    (float(zero["objective"]) - float(far["objective"]))
                    / abs(float(zero["objective"]))
                    if zero_physical and far_physical
                    else None
                )
                restoration = zero_infeasible and far_physical
                economic = (
                    zero_physical
                    and far_physical
                    and benefit is not None
                    and benefit >= float(gate["minimum_far_over_zero_benefit"])
                )
                passed = (
                    (restoration or economic)
                    and loading is not None
                    and loading >= float(gate["minimum_far_loading_ratio"])
                )
                records.append(
                    {
                        "candidate_id": candidate["candidate_id"],
                        "pst_branch_indices": candidate["pst_branch_indices"],
                        "endpoint_tap": candidate["endpoint_tap"],
                        "load_scale": scale,
                        "reactive_elasticity": elasticity,
                        "zero_solver_status": zero["solver_status"],
                        "zero_physical": zero_physical,
                        "zero_exact_infeasible": zero_infeasible,
                        "zero_objective": zero["objective"],
                        "far_solver_status": far["solver_status"],
                        "far_physical": far_physical,
                        "far_objective": far["objective"],
                        "far_over_zero_benefit": benefit,
                        "far_maximum_loading_ratio": loading,
                        "admission_mode": (
                            "PHYSICAL_ZERO_ECONOMIC"
                            if economic
                            else "EXACT_ZERO_INFEASIBLE_RESTORATION"
                            if restoration
                            else None
                        ),
                        "passed": passed,
                    }
                )

    passing = tuple(row for row in records if row["passed"])
    selected = min(
        passing,
        key=lambda row: (
            row["admission_mode"] != "PHYSICAL_ZERO_ECONOMIC",
            -float(row["reactive_elasticity"]),
            float(row["load_scale"]),
            -(
                float(row["far_over_zero_benefit"])
                if row["far_over_zero_benefit"] is not None
                else 1.0
            ),
            row["candidate_id"],
        ),
        default=None,
    )
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    status = (
        "GO_DIRECTIONAL_PATH_AC"
        if selected is not None and worker_failures == 0
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case24_13tap_ac_threshold_ladder_v1",
        "status": status,
        "claim_scope": "TRAINING_THRESHOLD_ONLY_NOT_KOCUK_LUO_CLOSURE",
        "network": {
            "name": network.name,
            "source_sha256": network.source_sha256,
        },
        "tap_domain": {
            "pst_count": 2,
            "positions_per_pst": 13,
            "step_degrees": 2.5,
            "direct_tap_cost": 0.0,
            "cartesian_size_metadata_only": 169,
            "cartesian_domain_expanded": False,
        },
        "load_scales": list(scales),
        "reactive_elasticities": list(elasticities),
        "threshold_records": records,
        "selected_candidate": selected,
        "all_ac_rows": list(rows),
        "ac_call_count": len(rows),
        "worker_failure_count": worker_failures,
        "physical_tolerance": PHYSICAL_TOLERANCE,
        "wall_seconds": time.perf_counter() - started,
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
                "ac_call_count": len(rows),
                "worker_failure_count": worker_failures,
                "selected_candidate": selected,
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
