#!/usr/bin/env python3
from __future__ import annotations

import json

from pst_decomp.case14_extended_comparison import (
    PREREGISTRATION,
    ROOT,
    environment_record,
    json_safe,
    load_extended_study,
    sha256,
    utc_now,
)
from pst_decomp.jabr_oa import solve_jabr_pst_oa


OUTPUT = ROOT / "results/experiments/case14_jabr_oa_extended_v1.json"


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite the Jabr OA experiment")
    registration, study, scenario_set = load_extended_study()
    config = registration["jabr_pst_adaptation"]
    result = solve_jabr_pst_oa(
        study,
        total_wall_seconds=float(config["total_wall_seconds"]),
        per_master_wall_seconds=float(config["per_master_wall_seconds"]),
        per_ac_wall_seconds=float(config["per_ac_subproblem_wall_seconds"]),
        independent_ac_wall_seconds=float(config["fresh_independent_ac_wall_seconds"]),
        maximum_iterations=int(config["maximum_iterations"]),
        master_relative_gap_tolerance=float(config["master_relative_gap_tolerance"]),
        penalty_weight=float(config["fixed_penalty_weight"]),
        threads=int(config["threads"]),
    )
    record = {
        "schema_version": "case14_jabr_oa_extended_v1",
        "status": result["status"],
        "started_from_frozen_preregistration": True,
        "finished_at_utc": utc_now(),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": sha256(PREREGISTRATION),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "source_paper": registration["source_paper"],
        "adaptation_boundary": config,
        "information_firewall": registration["information_firewall"]["oa_forbidden_inputs"],
        "environment": environment_record(),
        "result": result,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(json_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = sha256(OUTPUT)
    report.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "tap_vector": result["tap_vector"],
        "objective": result["objective"],
        "oag_percent": result["oag_percent"],
        "iterations": result["outer_iterations"],
        "termination_reason": result["termination_reason"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if result["tap_vector"] else 2


def _render(record, digest):
    result = record["result"]
    return "\n".join((
        "# Case14 Jabr 2025 OA PST Adaptation",
        "",
        f"Status: **{result['status']}**",
        f"Globality: **{result['global_optimality_status']}**",
        f"Tap: `{tuple(result['tap_vector'])}`",
        f"Original-AC objective: `{result['objective']}`",
        f"OAG: `{result['oag_percent']}%`",
        f"Outer iterations: `{result['outer_iterations']}`",
        f"Distinct returned tap vectors: `{result['distinct_complete_tap_vectors_visited']}`",
        f"Termination: `{result['termination_reason']}`",
        "",
        "This is a structural PST adaptation, not a verbatim reproduction: the paper",
        "switches generators and shunt banks, uses IPOPT, and weights penalty rows by",
        "nonlinear-program multipliers. The present nonconvex Gurobi QCP exposes no",
        "such multipliers, so the preregistered fixed penalty is reported PARTIAL.",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
    ))


if __name__ == "__main__":
    raise SystemExit(main())
