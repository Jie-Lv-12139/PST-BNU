#!/usr/bin/env python3
"""Recover a case29 primal from Method-M's own continuous root, then certify it."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import time
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_joint_root import (
    rank_jabr_joint_selector_taps,
    solve_jabr_joint_misocp,
    solve_jabr_joint_root,
    solve_jabr_joint_root_cycle_sdp_loop,
)
from pst_decomp.jabr_public_case import (
    build_jabr_selector_study,
    configuration_from_selector_tap,
    configuration_record,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/jabr_nesta_case29_root_primal_recovery_v1_preregistration.json"
)
NETWORK = ROOT / "data/nesta/v0.7.0/nesta_case29_edin.m"
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"
CASE_KEY = "nesta_case29_edin"
AC_SOLVED = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("probe", "formal"), required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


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


def _physical_original_ac(result, gates: dict) -> bool:
    return bool(
        result.status in AC_SOLVED
        and math.isfinite(float(result.objective))
        and result.max_power_balance_residual_mva
        <= float(gates["original_ac_max_balance_residual_mva"])
        and result.max_limit_violation
        <= float(gates["original_ac_max_limit_violation"])
    )


def _select_global_lower_bound(root, master) -> tuple[float, str]:
    """Use only joint all-configuration bounds; never use a fixed-candidate bound."""
    candidates = []
    if (
        root.status == "PASS_CERTIFIED_JOINT_ROOT"
        and math.isfinite(float(root.certified_lower_bound))
    ):
        candidates.append((float(root.certified_lower_bound), "certified_joint_root"))
    if math.isfinite(float(master.certified_best_bound)):
        candidates.append((
            float(master.certified_best_bound),
            "certified_joint_misocp_best_bound",
        ))
    if not candidates:
        return float("-inf"), "none"
    return max(candidates, key=lambda row: row[0])


def _validate_registration(registration: dict) -> None:
    if registration["status"] != "FROZEN_AFTER_DIAGNOSIS_BEFORE_EXECUTION":
        raise ValueError("case29 recovery registration is not frozen")
    for source in registration["frozen_inputs"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"frozen input drifted: {source['path']}")
    for relative, expected in registration["source_hashes"].items():
        if _sha256(ROOT / relative) != expected:
            raise ValueError(f"frozen source drifted: {relative}")


def _render(record: dict, digest: str) -> str:
    gap = record["certificate"]["relative_gap"]
    lines = [
        "# NESTA case29 Method-M root-primal recovery v1",
        "",
        f"Status: **{record['status']}**",
        f"Profile: `{record['profile']}`; wall: {record['wall_seconds']:.6g} s",
        "",
        "| Stage | Status | Objective / bound | Time (s) |",
        "|---|---|---:|---:|",
        "| Continuous joint root | {status} | {value:.9g} | {wall:.6g} |".format(
            status=record["joint_root"]["status"],
            value=record["joint_root"]["certified_lower_bound"],
            wall=record["joint_root"]["wall_seconds"],
        ),
        "| Fixed-candidate conic check | {status} | {value:.9g} | {wall:.6g} |".format(
            status=record["fixed_candidate_conic"]["status"],
            value=record["fixed_candidate_conic"]["certified_lower_bound"],
            wall=record["fixed_candidate_conic"]["wall_seconds"],
        ),
        "| Joint MISOCP B&B | {status} | {value} | {wall:.6g} |".format(
            status=record["joint_misocp"]["status"],
            value=record["joint_misocp"]["certified_best_bound"],
            wall=record["joint_misocp"]["wall_seconds"],
        ),
        "| Independent original AC | {status} | {value:.9g} | {wall:.6g} |".format(
            status=record["independent_original_ac"]["status"],
            value=record["independent_original_ac"]["objective"],
            wall=record["independent_original_ac"]["runtime_seconds"],
        ),
        "",
        f"Global lower bound: {record['certificate']['global_lower_bound']:.12g} ({record['certificate']['source']}).",
        f"Independent AC upper bound: {record['certificate']['independent_original_ac_upper_bound']:.12g}.",
        f"Certified original-AC gap: {100.0 * gap:.8g}%.",
        "",
        "The primal selector is the deterministic rank-1 rounding of Method-M's own continuous joint root. The original-AC solve occurs only after the complete root and MISOCP stages and is never passed back to either optimization model.",
        "This is a post-diagnosis repair experiment, not a blind held-out benchmark. Its valid claim is recovery of a complete case29 lower-bound/AC-feasible chain without comparator truth.",
        "",
        f"JSON SHA-256: {digest}",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    args = _arguments()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite case29 recovery evidence")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    _validate_registration(registration)
    budgets = registration["profiles"][args.profile]
    gates = registration["validity_gates"]
    started_at = dt.datetime.now(dt.timezone.utc)
    started = time.perf_counter()
    network, controls = load_jabr_inputs(
        NETWORK,
        CONTROLS,
        MANIFEST,
        case_key=CASE_KEY,
    )
    selector_study = build_jabr_selector_study(network, controls)

    print(json.dumps({"event": "joint_root_started", "profile": args.profile}), flush=True)
    root, cuts = solve_jabr_joint_root_cycle_sdp_loop(
        network,
        controls,
        time_limit_seconds=float(budgets["joint_root_seconds"]),
        max_cut_rounds=int(budgets["maximum_cycle_sdp_rounds"]),
        cut_tolerance=1e-7,
    )
    ranked = (
        rank_jabr_joint_selector_taps(
            selector_study,
            root.selector_values,
            maximum_candidates=1,
        )
        if root.selector_values
        else ()
    )
    candidate = ranked[0] if ranked else ()
    print(json.dumps({
        "event": "joint_root_finished",
        "status": root.status,
        "certified_lower_bound": _safe(root.certified_lower_bound),
        "cut_count": len(cuts),
        "candidate_available": bool(candidate),
    }, sort_keys=True), flush=True)
    if not candidate:
        raise RuntimeError("joint root returned no deterministic rank-1 candidate")

    fixed = solve_jabr_joint_root(
        network,
        controls,
        time_limit_seconds=float(budgets["fixed_candidate_conic_seconds"]),
        fixed_selector_tap=candidate,
        cycle_sdp_cuts=cuts,
    )
    print(json.dumps({
        "event": "fixed_candidate_conic_finished",
        "status": fixed.status,
        "certified_lower_bound": _safe(fixed.certified_lower_bound),
    }, sort_keys=True), flush=True)

    master = solve_jabr_joint_misocp(
        network,
        controls,
        time_limit_seconds=float(budgets["joint_misocp_seconds"]),
        relative_gap_tolerance=float(registration["model"]["relative_gap_tolerance"]),
        threads=int(budgets["threads"]),
        cycle_sdp_cuts=cuts,
        mip_focus="feasibility",
        initial_selector_tap=candidate,
    )
    print(json.dumps({
        "event": "joint_misocp_finished",
        "status": master.status,
        "solution_count": master.solution_count,
        "certified_best_bound": _safe(master.certified_best_bound),
        "maximum_constraint_violation": _safe(master.maximum_constraint_violation),
    }, sort_keys=True), flush=True)

    configuration = configuration_from_selector_tap(candidate, network, controls)
    _study, ac = solve_jabr_configuration_original_ac(
        network,
        controls,
        configuration,
        time_limit_seconds=float(budgets["independent_original_ac_seconds"]),
        relative_gap_tolerance=1e-8,
        threads=1,
        warm_start_state=None,
    )
    ac_physical = _physical_original_ac(ac, gates)
    global_lower, lower_source = _select_global_lower_bound(root, master)
    bound_order_valid = bool(
        ac_physical
        and math.isfinite(global_lower)
        and global_lower <= float(ac.objective) + float(gates["bound_order_tolerance"])
    )
    relative_gap = (
        max(0.0, float(ac.objective) - global_lower)
        / max(abs(float(ac.objective)), 1.0)
        if bound_order_valid
        else float("inf")
    )
    checks = {
        "certified_joint_root": root.status == "PASS_CERTIFIED_JOINT_ROOT",
        "deterministic_rank1_root_candidate_available": bool(candidate),
        "fixed_candidate_conic_certified": (
            fixed.status == "PASS_CERTIFIED_JOINT_ROOT"
        ),
        "independent_original_ac_physical": ac_physical,
        "finite_global_all_configuration_lower_bound": math.isfinite(global_lower),
        "global_lower_bound_leq_independent_ac": bound_order_valid,
        "ac_executed_after_bound_stages": True,
        "no_external_selector_or_state_read": True,
        "no_ac_state_returned_to_root_or_master": True,
    }
    status = (
        "PASS_CASE29_COMPLETE_METHOD_M_CHAIN"
        if all(checks.values())
        else "PARTIAL_CASE29_METHOD_M_CHAIN"
    )
    record = {
        "schema_version": "jabr_nesta_case29_root_primal_recovery_v1",
        "status": status,
        "profile": args.profile,
        "case_key": CASE_KEY,
        "started_at_utc": started_at.isoformat(),
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "wall_seconds": time.perf_counter() - started,
        "registration": {
            "path": str(REGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(REGISTRATION),
        },
        "input_hashes": {
            "network": _sha256(NETWORK),
            "controls": _sha256(CONTROLS),
            "manifest": _sha256(MANIFEST),
        },
        "model_dimensions": {
            "buses": len(network.buses),
            "branches": len(network.branches),
            "generators": len(network.generators),
            "binary_devices": len(selector_study.selector_layout.block_sizes),
            "cartesian_configuration_count_metadata": selector_study.tap_vector_count,
        },
        "candidate": {
            "source": "deterministic_rank1_continuous_joint_root_rounding",
            "selector_tap": candidate,
            "configuration": configuration_record(configuration),
        },
        "joint_root": asdict(root),
        "cycle_sdp_cut_count": len(cuts),
        "fixed_candidate_conic": asdict(fixed),
        "joint_misocp": asdict(master),
        "independent_original_ac": asdict(ac),
        "certificate": {
            "global_lower_bound": global_lower,
            "source": lower_source,
            "independent_original_ac_upper_bound": ac.objective,
            "relative_gap": relative_gap,
        },
        "checks": checks,
        "information_firewall": {
            "miqcp_result_read": False,
            "jabr_oa_result_read": False,
            "prior_case29_selector_read_by_runner": False,
            "complete_cartesian_space_materialized": False,
            "candidate_uses_only_current_continuous_root": True,
            "independent_ac_runs_after_all_bound_stages": True,
        },
        "claim_boundary": (
            "Post-diagnosis case29 repair on one host and one run. Passing proves a "
            "complete valid lower-bound plus independently AC-feasible primal chain "
            "for this run; it is not a held-out runtime or universal scaling claim."
        ),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "event": "case29_recovery_finished",
        "status": status,
        "output": str(output),
        "sha256": digest,
        "global_lower_bound": _safe(global_lower),
        "ac_upper_bound": _safe(ac.objective),
        "relative_gap": _safe(relative_gap),
        "checks": checks,
    }, indent=2, sort_keys=True), flush=True)
    return 0 if status.startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
