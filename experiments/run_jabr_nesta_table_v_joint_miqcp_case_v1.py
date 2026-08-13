#!/usr/bin/env python3
"""Run one preregistered Jabr Table-V exact joint AC-MIQCP case."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import platform
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_joint_miqcp import solve_jabr_joint_miqcp
from pst_decomp.jabr_public_case import (
    audit_miqcp_state_against_original_ac,
    build_jabr_selector_study,
    configuration_record,
    load_jabr_inputs,
    solve_jabr_configuration_original_ac,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_joint_miqcp_v1_preregistration.json"
)
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"
AC_SOLVED = {
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
    "BOUND_TARGET_REACHED_WITH_SOLUTION",
}


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-key", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--time-limit-seconds", type=float)
    parser.add_argument("--verbose", action="store_true")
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


def _time_limit(cartesian: int, registration: dict) -> float:
    budgets = registration["budgets"]
    if cartesian <= 256:
        return float(budgets["miqcp_seconds_cartesian_at_most_256"])
    if cartesian <= 8192:
        return float(budgets["miqcp_seconds_cartesian_at_most_8192"])
    if cartesian <= 524288:
        return float(budgets["miqcp_seconds_cartesian_at_most_524288"])
    return float(budgets["miqcp_seconds_above_524288"])


def _counts(configuration) -> dict | None:
    if configuration is None:
        return None
    return {
        "generators_off": sum(1 - value for value in configuration.generator_on),
        "capacitors_connected": sum(
            abs(value) > 1e-9
            for value in configuration.capacitor_mvar_at_1pu
        ),
        "inductors_connected": sum(
            abs(value) > 1e-9
            for value in configuration.inductor_mvar_at_1pu
        ),
    }


def main() -> int:
    args = _args()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("formal MIQCP output already exists")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    if args.case_key not in registration["case_order"]:
        raise ValueError("case is outside the preregistered order")
    network_path = ROOT / "data/nesta/v0.7.0" / f"{args.case_key}.m"
    network, controls = load_jabr_inputs(
        network_path,
        CONTROLS,
        MANIFEST,
        case_key=args.case_key,
    )
    selector_study = build_jabr_selector_study(network, controls)
    time_limit = (
        float(args.time_limit_seconds)
        if args.time_limit_seconds is not None
        else _time_limit(selector_study.tap_vector_count, registration)
    )
    miqcp = solve_jabr_joint_miqcp(
        network,
        controls,
        time_limit_seconds=time_limit,
        relative_gap_tolerance=float(
            registration["joint_miqcp_model"]["relative_gap_tolerance"]
        ),
        threads=int(registration["joint_miqcp_model"]["threads"]),
        verbose=args.verbose,
    )
    independent = None
    comparison = None
    independent_study = None
    if miqcp.configuration is not None:
        independent_study, independent_result = (
            solve_jabr_configuration_original_ac(
                network,
                controls,
                miqcp.configuration,
                time_limit_seconds=float(
                    registration["budgets"][
                        "independent_original_ac_seconds_per_incumbent"
                    ]
                ),
                relative_gap_tolerance=1e-8,
                threads=int(registration["joint_miqcp_model"]["threads"]),
                warm_start_state=None,
            )
        )
        independent = asdict(independent_result)
        comparison = audit_miqcp_state_against_original_ac(
            independent_study,
            miqcp.vm,
            miqcp.branch_flows_mw_mvar,
            independent_result,
        )
    acceptance = registration["acceptance"]
    ac_verified = bool(
        independent is not None
        and independent["status"] in AC_SOLVED
        and independent["max_power_balance_residual_mva"]
        <= float(acceptance["original_ac_max_balance_residual_mva"])
        and independent["max_limit_violation"]
        <= float(acceptance["original_ac_max_limit_violation"])
    )
    fixed_objective_match = bool(
        ac_verified
        and abs(miqcp.objective - independent["objective"])
        / max(abs(independent["objective"]), 1.0)
        <= float(
            acceptance["fixed_configuration_objective_relative_tolerance"]
        )
    )
    if miqcp.status == "INFEASIBLE":
        status = "PASS_GLOBAL_INFEASIBLE_MIQCP"
    elif ac_verified and fixed_objective_match and miqcp.status == "OPTIMAL":
        status = "PASS_GLOBAL_MIQCP_WITH_INDEPENDENT_AC"
    elif ac_verified and fixed_objective_match:
        status = "PARTIAL_TIME_LIMITED_MIQCP_WITH_INDEPENDENT_AC"
    else:
        status = "PARTIAL_MIQCP_NO_INDEPENDENTLY_VERIFIED_INCUMBENT"
    record = {
        "schema_version": "jabr_nesta_table_v_joint_miqcp_case_v1",
        "status": status,
        "case_key": args.case_key,
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "model_dimensions": {
            "buses": len(network.buses),
            "branches": len(network.branches),
            "generators": len(network.generators),
            "capacitor_banks": len(controls.capacitor_bus_ids),
            "inductor_banks": len(controls.inductor_bus_ids),
            "cartesian_configurations": selector_study.tap_vector_count,
        },
        "input_hashes": {
            "network": _sha256(network_path),
            "companion": controls.source_sha256,
            "controls": _sha256(CONTROLS),
            "preregistration": _sha256(REGISTRATION),
        },
        "time_limit_seconds": time_limit,
        "information_firewall": {
            "static_start_policy": miqcp.static_start_policy,
            "comparator_configuration_or_state_used": False,
            "complete_cartesian_vectors_materialized": False,
            "independent_ac_warm_started_from_miqcp": False,
        },
        "miqcp": {
            **asdict(miqcp),
            "configuration": (
                None
                if miqcp.configuration is None
                else configuration_record(miqcp.configuration)
            ),
            "counts": _counts(miqcp.configuration),
        },
        "independent_original_ac": independent,
        "miqcp_state_vs_independent_original_ac": comparison,
        "checks": {
            "independent_original_ac_verified": ac_verified,
            "fixed_configuration_objective_match": fixed_objective_match,
            "selector_integral": (
                miqcp.maximum_selector_fractionality
                <= float(acceptance["selector_integrality_tolerance"])
                if miqcp.configuration is not None
                else None
            ),
        },
        "environment": {
            "python": sys.version,
            "python_executable": sys.executable,
            "platform": platform.platform(),
            "git_commit": subprocess.run(
                ("git", "rev-parse", "HEAD"),
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip(),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(
        "\n".join((
            f"# {args.case_key} exact joint AC-MIQCP",
            "",
            f"Status: **{status}**",
            f"MIQCP status: {miqcp.status}",
            f"MIQCP objective: {_safe(miqcp.objective)}",
            f"MIQCP lower bound: {_safe(miqcp.lower_bound)}",
            f"MIQCP gap: {_safe(100.0 * miqcp.relative_gap)}%",
            f"MIQCP nodes / solutions: {miqcp.node_count} / {miqcp.solution_count}",
            f"MIQCP runtime: {miqcp.runtime_seconds} s",
            f"Independent original-AC status: {None if independent is None else independent['status']}",
            f"Independent original-AC objective: {None if independent is None else independent['objective']}",
            f"Independent original-AC residual: {None if independent is None else independent['max_power_balance_residual_mva']}",
            "",
            "The MIQCP used a static all-on/zero-shunt start and no Method-M, Jabr-OA, enumeration, or original-AC truth from an unevaluated configuration.",
            "The reported incumbent was sent to a fresh fixed-configuration original-AC solve without a MIQCP warm start.",
            "",
            f"JSON SHA-256: {digest}",
            "",
        )),
        encoding="utf-8",
    )
    print(json.dumps({
        "case": args.case_key,
        "status": status,
        "miqcp_status": miqcp.status,
        "objective": _safe(miqcp.objective),
        "lower_bound": _safe(miqcp.lower_bound),
        "gap_percent": _safe(100.0 * miqcp.relative_gap),
        "runtime_seconds": miqcp.runtime_seconds,
        "nodes": miqcp.node_count,
        "independent_ac_verified": ac_verified,
        "output": str(output),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if status.startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
