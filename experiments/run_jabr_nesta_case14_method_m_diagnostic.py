#!/usr/bin/env python3
"""Run the preregistered short non-PST method-M portability diagnostic."""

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
PREREGISTRATION = ROOT / "experiments/jabr_nesta_case14_method_m_diagnostic_preregistration.json"
NETWORK = ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m"
CONTROLS = ROOT / "data/jabr/2024/case14_discrete_controls.json"
COMPANION_MANIFEST = ROOT / "data/jabr/2024/manifest.json"
OUTPUT = ROOT / "results/experiments/jabr_nesta_case14_method_m_diagnostic_v1.json"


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


def _kocuk_record(node, wall_seconds: float) -> dict:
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
    incumbent = result["incumbent"]
    return "\n".join((
        "# Jabr/NESTA IEEE-14 Method-M Non-PST Diagnostic",
        "",
        f"Status: **{record['status']}**",
        f"Strict Luo: **{result['master']['strict_luo_status']}**",
        f"Integrated Kocuk--Luo: **{result['master']['integrated_kocuk_luo_status']}**",
        f"Visited configurations: `{result['visited_configuration_count']} / 256 metadata only`",
        f"Analytic feasibility cuts: `{result['master']['analytic_feasibility_cut_count']}`",
        f"Point-support cuts: `{result['master']['point_support_cut_count']}`",
        f"Certified-infeasible no-goods: `{result['master']['certified_infeasible_no_good_count']}`",
        f"Incumbent selector: `{incumbent['selector_tap'] if incumbent else None}`",
        f"Incumbent original-AC objective: `{incumbent['original_ac']['objective'] if incumbent else None}`",
        f"Master lower bound: `{result['final_master_lower_bound']}`",
        f"Relative gap: `{100.0 * result['relative_gap']}%`",
        f"Termination: `{result['termination_reason']}`",
        f"Wall time: `{result['wall_seconds']} s`",
        "",
        "This is a portability diagnosis, not the PST method's native problem class.",
        "The fixed-configuration Kocuk lower bounds are solver-backed, but only",
        "point-support cuts transfer them across generator/shunt configurations.",
        "Accordingly, the strict and integrated statuses remain PARTIAL.",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
    ))


def main() -> int:
    if OUTPUT.exists() or OUTPUT.with_suffix(".md").exists():
        raise FileExistsError("refusing to overwrite method-M diagnostic evidence")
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
    selector_study = build_jabr_selector_study(network, controls)
    feasibility_cuts = build_jabr_analytic_feasibility_cuts(
        network,
        controls,
        selector_study,
    )
    global_floor = dispatch_cost_floor(network)
    initial = tuple(registration["selector"]["initial_configuration"]["selector_tap"])
    master = JabrPointSupportMaster(
        selector_study,
        global_floor,
        feasibility_cuts=feasibility_cuts,
        initial_preference=initial,
    )
    limits = registration["limits"]
    started = time.perf_counter()
    deadline = started + float(limits["total_wall_seconds"])
    incumbent = None
    visits = []
    termination = "MAXIMUM_MASTER_ITERATIONS"

    for iteration in range(1, int(limits["maximum_master_iterations"]) + 1):
        if time.perf_counter() >= deadline:
            termination = "TOTAL_WALL_TIME_LIMIT"
            break
        selected = master.select()
        if selected.status != "optimal":
            termination = "MASTER_INFEASIBLE"
            break
        tap = selected.selected_tap_vector
        configuration = configuration_from_selector_tap(tap, network, controls)
        fixed_network = apply_jabr_configuration(network, controls, configuration)
        fixed_study = build_zero_pst_study(fixed_network)
        kocuk_started = time.perf_counter()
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
        kocuk_wall = time.perf_counter() - kocuk_started
        visit = {
            "iteration": iteration,
            "selector_tap": tap,
            "configuration": configuration_record(configuration),
            "master_lower_bound_before_evaluation": selected.lower_bound,
            "kocuk": _kocuk_record(node, kocuk_wall),
            "original_ac": None,
        }
        if node.solver_status == "infeasible":
            master.record_infeasible_point(
                tap,
                float("inf") if incumbent is None else incumbent["original_ac"]["objective"],
            )
            visits.append(visit)
            continue
        if not math.isfinite(node.lower_bound):
            termination = "PARTIAL_KOCUK_NO_CERTIFIED_BOUND"
            visits.append(visit)
            break
        if time.perf_counter() >= deadline:
            termination = "TOTAL_WALL_TIME_LIMIT_AFTER_KOCUK"
            visits.append(visit)
            break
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
        if ac.status in {
            "OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"
        } and ac.max_power_balance_residual_mva <= 1e-7 and ac.max_limit_violation <= 1e-7:
            candidate = {
                "selector_tap": tap,
                "configuration": configuration_record(configuration),
                "original_ac": asdict(ac),
                "kocuk": visit["kocuk"],
            }
            if incumbent is None or ac.objective < incumbent["original_ac"]["objective"]:
                incumbent = candidate
        incumbent_upper = (
            float("inf") if incumbent is None else incumbent["original_ac"]["objective"]
        )
        master.add_evaluated_point(tap, node.lower_bound, incumbent_upper)
        visits.append(visit)
        next_master = master.select()
        # ``select`` is deterministic; reset its selected point by retaining the
        # returned solution as the workspace warm start, without evaluating it.
        master.workspace._last_tap = next_master.selected_tap_vector
        upper = incumbent_upper
        if math.isfinite(upper) and next_master.lower_bound >= upper - 1e-6:
            termination = "CERTIFIED_BY_MASTER_INTERVAL"
            break

    final_master = master.select()
    upper = float("inf") if incumbent is None else incumbent["original_ac"]["objective"]
    lower = final_master.lower_bound
    gap = (
        float("inf")
        if not math.isfinite(upper) or not math.isfinite(lower)
        else max(0.0, upper - lower) / max(abs(upper), 1.0)
    )
    master_record = master.record()
    result = {
        "classification": "NON_PST_PORTABILITY_DIAGNOSTIC",
        "global_optimality_status": (
            "PASS_CLOSED_INTERVAL"
            if gap <= 1e-6 else "PARTIAL_OPEN_INTERVAL"
        ),
        "incumbent": incumbent,
        "final_master_lower_bound": lower,
        "relative_gap": gap,
        "termination_reason": termination,
        "visited_configuration_count": len(visits),
        "visits": visits,
        "master": master_record,
        "wall_seconds": time.perf_counter() - started,
    }
    record = {
        "schema_version": "jabr_nesta_case14_method_m_diagnostic_v1",
        "status": (
            "PASS_DIAGNOSTIC_PARTIAL_CERTIFICATE"
            if incumbent is not None and visits
            else "PARTIAL_NO_INCUMBENT"
        ),
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "information_firewall": registration["information_firewall"],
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
    OUTPUT.with_suffix(".md").write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "visited": len(visits),
        "incumbent_objective": None if incumbent is None else upper,
        "lower_bound": _safe(lower),
        "gap_percent": _safe(100.0 * gap),
        "termination": termination,
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if incumbent is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
