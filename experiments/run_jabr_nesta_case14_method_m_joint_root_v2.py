#!/usr/bin/env python3
"""Run the preregistered joint-root non-PST method-M diagnostic."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import platform
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_diagnostic_master import (
    JabrPointSupportMaster,
    build_jabr_analytic_feasibility_cuts,
    dispatch_cost_floor,
)
from pst_decomp.jabr_joint_root import (
    solve_jabr_joint_root,
    validate_joint_pure_point,
)
from pst_decomp.jabr_public_case import (
    JABR_ACTIVE_FLOW_VARIANT,
    apply_jabr_configuration,
    build_jabr_selector_study,
    build_zero_pst_study,
    configuration_from_selector_tap,
    configuration_record,
    load_jabr_case14_inputs,
    solve_jabr_configuration_original_ac,
)
from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_node


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = ROOT / "experiments/jabr_nesta_case14_method_m_joint_root_v2_preregistration.json"
NETWORK = ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m"
CONTROLS = ROOT / "data/jabr/2024/case14_discrete_controls.json"
COMPANION_MANIFEST = ROOT / "data/jabr/2024/manifest.json"
OUTPUT = ROOT / "results/experiments/jabr_nesta_case14_method_m_joint_root_v2.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(
        ("git", *args), cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.strip()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _node_record(node, wall_seconds: float) -> dict:
    return {
        "solver_status": node.solver_status,
        "certified_lower_bound": node.lower_bound,
        "primal_relaxation_objective": node.primal_objective_value,
        "lower_bound_source": node.lower_bound_source,
        "lower_bound_safety_margin": node.lower_bound_safety_margin,
        "dual_available": node.dual_available,
        "dual_objective_gap": node.dual_objective_gap,
        "maximum_constraint_violation": node.max_constraint_violation,
        "maximum_angle_residual_rad": node.max_angle_residual,
        "maximum_rank_residual": node.max_rank_residual,
        "edge_minor_cut_count": node.edge_minor_cut_count,
        "angle_envelope_count": node.angle_envelope_count,
        "wall_seconds": wall_seconds,
    }


def _render(record: dict, digest: str) -> str:
    result = record["result"]
    root = result["joint_root"]
    incumbent = result["incumbent"]
    master = result["master"]
    return "\n".join((
        "# Jabr/NESTA IEEE-14 Method-M Joint-Root Diagnostic v2",
        "",
        f"Status: **{record['status']}**",
        f"Joint root: **{root['status']}**",
        f"Joint-root certified lower bound: `{root['certified_lower_bound']}`",
        f"Joint-root suggested selector: `{root['suggested_selector_tap']}`",
        f"Joint-root maximum selector fractionality: `{root['maximum_selector_fractionality']}`",
        f"Visited configurations: `{result['visited_configuration_count']} / 256 metadata only`",
        f"Independent-AC incumbent selector: `{incumbent['selector_tap'] if incumbent else None}`",
        f"Independent-AC incumbent objective: `{incumbent['original_ac']['objective'] if incumbent else None}`",
        f"Final global lower bound: `{result['final_master_lower_bound']}`",
        f"Final relative gap: `{100.0 * result['relative_gap']}%`",
        f"Strict Luo: **{master['strict_luo_status']}**",
        f"Integrated Kocuk--Luo: **{master['integrated_kocuk_luo_status']}**",
        f"Termination: `{result['termination_reason']}`",
        f"Wall time: `{result['wall_seconds']} s`",
        "",
        "The joint root is globally valid for all eight binary control blocks and",
        "uses exact one-hot--voltage-square disaggregation for switched shunts.",
        "It supplies a certified global relaxation bound and a truth-independent",
        "candidate. Iterative cross-configuration CGLP/OBBT cuts are still absent,",
        "so this remains a PARTIAL non-PST portability result rather than a strict",
        "PST Kocuk--Luo certificate.",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
    ))


def main() -> int:
    markdown = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite joint-root diagnostic evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    frozen = registration["frozen_inputs"]
    if _sha256(NETWORK) != frozen["network_sha256"]:
        raise ValueError("registered network drifted")
    if _sha256(CONTROLS) != frozen["controls_sha256"]:
        raise ValueError("registered controls drifted")
    network, controls = load_jabr_case14_inputs(
        NETWORK,
        CONTROLS,
        COMPANION_MANIFEST,
    )
    limits = registration["limits"]
    joint = solve_jabr_joint_root(
        network,
        controls,
        time_limit_seconds=float(limits["joint_root_seconds"]),
    )
    if joint.status != "PASS_CERTIFIED_JOINT_ROOT":
        raise RuntimeError("joint root did not return a certified lower bound")
    initial = tuple(registration["master"]["initial_configuration"])
    validation_taps = (initial, joint.suggested_selector_tap)
    validations = tuple(
        validate_joint_pure_point(network, controls, tap)
        for tap in validation_taps
    )
    if any(item.status != "PASS_PURE_POINT_MATCH" for item in validations):
        raise RuntimeError("joint model failed its fixed-selector equivalence gate")

    selector_study = build_jabr_selector_study(network, controls)
    feasibility_cuts = build_jabr_analytic_feasibility_cuts(
        network,
        controls,
        selector_study,
    )
    dispatch_floor = dispatch_cost_floor(network)
    global_floor = max(dispatch_floor, joint.certified_lower_bound)
    master = JabrPointSupportMaster(
        selector_study,
        global_floor,
        feasibility_cuts=feasibility_cuts,
        initial_preference=initial,
    )
    started = time.perf_counter()
    deadline = started + float(limits["total_wall_seconds"])
    visits = []
    incumbent = None
    termination = "MAXIMUM_MASTER_ITERATIONS"
    joint_candidate_queued = False

    for iteration in range(1, int(limits["maximum_master_iterations"]) + 1):
        if time.perf_counter() >= deadline:
            termination = "TOTAL_WALL_TIME_LIMIT"
            break
        selected = master.select()
        if selected.status != "optimal":
            termination = "MASTER_INFEASIBLE"
            break
        tap = selected.selected_tap_vector
        candidate_source = (
            "TRUTH_INDEPENDENT_ZERO_CONTROL"
            if iteration == 1
            else "JOINT_ROOT_BLOCK_ARGMAX"
            if joint_candidate_queued and tap == joint.suggested_selector_tap
            else "FACTORIZED_MASTER"
        )
        configuration = configuration_from_selector_tap(tap, network, controls)
        fixed_study = build_zero_pst_study(
            apply_jabr_configuration(network, controls, configuration)
        )
        node_started = time.perf_counter()
        node = solve_matpower_kocuk_node(
            fixed_study,
            (0,),
            build_matpower_root_bounds(fixed_study),
            use_edge_minor_cuts=True,
            use_angle_envelopes=True,
            solver_name="CLARABEL",
            time_limit_seconds=min(
                float(limits["fixed_kocuk_seconds"]),
                max(0.01, deadline - time.perf_counter()),
            ),
            thermal_limit_model="active_power",
        )
        node_wall = time.perf_counter() - node_started
        visit = {
            "iteration": iteration,
            "candidate_source": candidate_source,
            "selector_tap": tap,
            "configuration": configuration_record(configuration),
            "master_lower_bound_before_evaluation": selected.lower_bound,
            "kocuk": _node_record(node, node_wall),
            "original_ac": None,
        }
        if node.solver_status == "infeasible":
            master.record_infeasible_point(
                tap,
                float("inf") if incumbent is None else incumbent["original_ac"]["objective"],
            )
            visits.append(visit)
        elif not math.isfinite(node.lower_bound):
            visits.append(visit)
            termination = "PARTIAL_KOCUK_NO_CERTIFIED_BOUND"
            break
        else:
            _, ac = solve_jabr_configuration_original_ac(
                network,
                controls,
                configuration,
                time_limit_seconds=min(
                    float(limits["fixed_original_ac_seconds"]),
                    max(0.01, deadline - time.perf_counter()),
                ),
                threads=int(limits["threads"]),
                model_variant=JABR_ACTIVE_FLOW_VARIANT,
            )
            visit["original_ac"] = asdict(ac)
            if (
                ac.status in {
                    "OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"
                }
                and ac.max_power_balance_residual_mva <= 1e-7
                and ac.max_limit_violation <= 1e-7
            ):
                candidate = {
                    "selector_tap": tap,
                    "configuration": configuration_record(configuration),
                    "original_ac": asdict(ac),
                    "kocuk": visit["kocuk"],
                    "candidate_source": candidate_source,
                }
                if incumbent is None or ac.objective < incumbent["original_ac"]["objective"]:
                    incumbent = candidate
            master.add_evaluated_point(
                tap,
                node.lower_bound,
                float("inf") if incumbent is None else incumbent["original_ac"]["objective"],
            )
            visits.append(visit)

        if iteration == 1 and joint.suggested_selector_tap not in master.evaluated:
            master.prefer_configuration(joint.suggested_selector_tap)
            joint_candidate_queued = True

    final_master = master.select()
    upper = float("inf") if incumbent is None else incumbent["original_ac"]["objective"]
    lower = final_master.lower_bound
    gap = (
        float("inf")
        if not math.isfinite(upper) or not math.isfinite(lower)
        else max(0.0, upper - lower) / max(abs(upper), 1.0)
    )
    master_record = master.record()
    master_record["strict_luo_status"] = registration["master"]["strict_luo_status"]
    master_record["integrated_kocuk_luo_status"] = registration["master"][
        "integrated_kocuk_luo_status"
    ]
    master_record["dispatch_floor"] = dispatch_floor
    master_record["joint_root_floor"] = joint.certified_lower_bound
    master_record["effective_global_floor"] = global_floor
    result = {
        "classification": "NON_PST_PORTABILITY_DIAGNOSTIC",
        "global_optimality_status": (
            "PASS_CLOSED_INTERVAL" if gap <= 1e-6 else "PARTIAL_OPEN_INTERVAL"
        ),
        "joint_root": asdict(joint),
        "fixed_selector_validations": [asdict(item) for item in validations],
        "incumbent": incumbent,
        "final_master_lower_bound": lower,
        "relative_gap": gap,
        "termination_reason": termination,
        "visited_configuration_count": len(visits),
        "visits": visits,
        "master": master_record,
        "wall_seconds": time.perf_counter() - started,
    }
    checks = {
        "joint_root_certified": joint.status == "PASS_CERTIFIED_JOINT_ROOT",
        "pure_selector_equivalence": all(
            item.status == "PASS_PURE_POINT_MATCH" for item in validations
        ),
        "independent_original_ac_incumbent": incumbent is not None,
        "no_cartesian_truth_materialized": not master_record[
            "cartesian_configurations_materialized"
        ],
        "joint_candidate_not_from_jabr_result": True,
        "strict_luo_complete": False,
    }
    record = {
        "schema_version": "jabr_nesta_case14_method_m_joint_root_v2",
        "status": (
            "PASS_DIAGNOSTIC_PARTIAL_CERTIFICATE"
            if all(value for key, value in checks.items() if key != "strict_luo_complete")
            else "PARTIAL_FAILED_GATE"
        ),
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "information_firewall": registration["information_firewall"],
        "checks": checks,
        "result": result,
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "git_commit": _git("rev-parse", "HEAD"),
            "git_branch": _git("branch", "--show-current"),
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    markdown.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "joint_root_lower_bound": joint.certified_lower_bound,
        "joint_root_suggested_selector": joint.suggested_selector_tap,
        "visited": len(visits),
        "incumbent_selector": None if incumbent is None else incumbent["selector_tap"],
        "incumbent_objective": None if incumbent is None else upper,
        "lower_bound": _safe(lower),
        "gap_percent": _safe(100.0 * gap),
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
