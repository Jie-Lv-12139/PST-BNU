#!/usr/bin/env python3
"""Additive spatial continuation for the limiting case30-fsr v5 partition."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_public_case import (
    apply_jabr_configuration,
    build_zero_pst_study,
    configuration_from_selector_tap,
    load_jabr_inputs,
)
from pst_decomp.matpower_kocuk import (
    CERTIFIED_INFEASIBLE_STATUSES,
    SOLVED_STATUSES,
)
from pst_decomp.matpower_spatial_bnb import solve_matpower_fixed_tap_spatial_bnb


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "results/experiments/jabr_nesta_table_v_case30_fsr_method_m_v5.json"
PREREGISTRATION = ROOT / "experiments/jabr_nesta_case30_fsr_v5b_spatial_preregistration.json"
OUTPUT = ROOT / "results/experiments/jabr_nesta_table_v_case30_fsr_method_m_v5b_spatial.json"
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def main() -> int:
    if OUTPUT.exists() or OUTPUT.with_suffix(".md").exists():
        raise FileExistsError("refusing to overwrite formal case30-fsr v5b evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if _sha256(PARENT) != registration["parent_sha256"]:
        raise ValueError("case30-fsr v5 parent drifted")
    if _sha256(Path(__file__).resolve()) != registration["runner_sha256"]:
        raise ValueError("case30-fsr v5b runner drifted")
    parent = json.loads(PARENT.read_text(encoding="utf-8"))
    target_tap = tuple(registration["target_selector_tap"])
    limiting = min(
        parent["retained_partitions"],
        key=lambda row: float(row["certified_lower_bound"]),
    )
    if tuple(limiting["selector_tap"]) != target_tap:
        raise ValueError("preregistered target is not the v5 limiting partition")
    key = "nesta_case30_fsr"
    network, controls = load_jabr_inputs(
        ROOT / f"data/nesta/v0.7.0/{key}.m",
        CONTROLS,
        MANIFEST,
        case_key=key,
    )
    configuration = configuration_from_selector_tap(target_tap, network, controls)
    study = build_zero_pst_study(
        apply_jabr_configuration(network, controls, configuration)
    )
    spatial = solve_matpower_fixed_tap_spatial_bnb(
        study,
        (0,),
        relative_gap_tolerance=float(registration["relative_gap_tolerance"]),
        angle_tolerance=0.0,
        max_nodes=int(registration["maximum_nodes"]),
        min_solved_nodes=1,
        use_kocuk_callback_policy=True,
        ac_time_limit_seconds=float(registration["ac_seconds"]),
        solver_name="CLARABEL",
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=1,
        max_wall_seconds=float(registration["wall_seconds"]),
        thermal_limit_model="active_power",
    )
    solved_leaves = tuple(
        leaf for leaf in spatial.leaves
        if leaf.node.solver_status in SOLVED_STATUSES
    )
    infeasible_leaves = tuple(
        leaf for leaf in spatial.leaves
        if leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
    )
    other_leaves = tuple(
        leaf for leaf in spatial.leaves
        if leaf not in solved_leaves and leaf not in infeasible_leaves
    )
    max_solved_violation = max(
        (leaf.node.max_constraint_violation for leaf in solved_leaves),
        default=0.0,
    )
    acceptance = {
        "coverage_pass": spatial.coverage.status == "PASS",
        "no_unclassified_leaf": not other_leaves,
        "no_missing_dual_leaf": spatial.missing_dual_leaf_count == 0,
        "solved_leaf_residual_pass": max_solved_violation <= 1e-5,
        "finite_lower_bound": math.isfinite(spatial.lower_bound),
        "all_infeasible_leaves_certified": all(
            leaf.node.solver_status in CERTIFIED_INFEASIBLE_STATUSES
            for leaf in infeasible_leaves
        ),
    }
    accepted = all(acceptance.values())
    replacement_bound = (
        max(float(limiting["certified_lower_bound"]), float(spatial.lower_bound))
        if accepted else float(limiting["certified_lower_bound"])
    )
    other_bounds = tuple(
        float(row["certified_lower_bound"])
        for row in parent["retained_partitions"]
        if tuple(row["selector_tap"]) != target_tap
    )
    global_lower = min(
        replacement_bound,
        float(parent["remaining_space_certified_lower_bound"]),
        *other_bounds,
    )
    upper = float(parent["upper_bound"])
    gap = max(0.0, upper - global_lower) / max(abs(upper), 1.0)
    certificate = (
        "PASS_GLOBAL_GAP_TOLERANCE"
        if gap <= float(registration["relative_gap_tolerance"])
        else "PARTIAL_OPEN_INTERVAL"
    )
    record = {
        "schema_version": "jabr_nesta_case30_fsr_method_m_v5b_spatial_v1",
        "status": (
            "PASS_CASE30_FSR_V5B_SPATIAL"
            if certificate.startswith("PASS")
            else "PARTIAL_CASE30_FSR_V5B_SPATIAL"
        ),
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "target_selector_tap": target_tap,
        "parent_partition_bound": limiting["certified_lower_bound"],
        "spatial": {
            "status": spatial.status,
            "upper_bound": spatial.upper_bound,
            "certified_lower_bound": spatial.lower_bound,
            "relative_gap": spatial.relative_gap,
            "solved_nodes": spatial.solved_nodes,
            "leaf_count": len(spatial.leaves),
            "solved_leaf_count": len(solved_leaves),
            "certified_infeasible_leaf_count": len(infeasible_leaves),
            "unclassified_leaf_count": len(other_leaves),
            "maximum_solved_leaf_constraint_violation": max_solved_violation,
            "missing_dual_leaf_count": spatial.missing_dual_leaf_count,
            "coverage": asdict(spatial.coverage),
            "wall_seconds": spatial.wall_seconds,
        },
        "acceptance_checks": acceptance,
        "spatial_bound_accepted": accepted,
        "replacement_partition_bound": replacement_bound,
        "upper_bound": upper,
        "global_lower_bound": global_lower,
        "relative_gap": gap,
        "certificate_status": certificate,
        "provenance": {
            "parent": {"path": str(PARENT.relative_to(ROOT)), "sha256": _sha256(PARENT)},
            "preregistration": {"path": str(PREREGISTRATION.relative_to(ROOT)), "sha256": _sha256(PREREGISTRATION)},
            "runner": {"path": str(Path(__file__).resolve().relative_to(ROOT)), "sha256": _sha256(Path(__file__).resolve())},
        },
    }
    OUTPUT.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    OUTPUT.with_suffix(".md").write_text(
        "\n".join((
            "# case30-fsr Method M v5b spatial continuation",
            "",
            f"Status: **{record['status']}**",
            f"Certificate: {certificate}",
            f"AC upper bound: {upper}",
            f"Certified lower bound: {global_lower}",
            f"Relative gap: {100.0 * gap}%",
            f"Spatial nodes/leaves: {spatial.solved_nodes}/{len(spatial.leaves)}",
            f"Coverage: {spatial.coverage.status}",
            f"JSON SHA-256: {digest}",
            "",
        )),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": record["status"],
        "certificate": certificate,
        "upper_bound": upper,
        "lower_bound": global_lower,
        "gap_percent": 100.0 * gap,
        "spatial_nodes": spatial.solved_nodes,
        "output": str(OUTPUT),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
