#!/usr/bin/env python3
from __future__ import annotations

import json
from dataclasses import asdict

from pst_decomp.case14_extended_comparison import (
    PREREGISTRATION,
    ROOT,
    environment_record,
    json_safe,
    load_extended_study,
    sha256,
    utc_now,
)
from pst_decomp.literature_comparison import (
    ac_result_prediction_record,
    independent_ac_comparison,
)
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions, solve_fixed_tap_acopf
from pst_decomp.matpower_discrete_acopf import solve_discrete_tap_acopf


OUTPUT = ROOT / "results/experiments/case14_extended_miqcp_v1.json"


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite the extended MIQCP experiment")
    registration, study, scenario_set = load_extended_study()
    config = registration["extended_exact_ac_miqcp"]
    result = solve_discrete_tap_acopf(
        study,
        time_limit_seconds=float(config["wall_seconds"]),
        relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        solve_options=MatpowerACOPFSolveOptions(
            bound_focus=bool(config["bound_focus"]),
            threads=int(config["threads"]),
        ),
    )
    independent = None
    comparison = None
    if result.tap_vector and result.vm:
        independent = solve_fixed_tap_acopf(
            study,
            result.tap_vector,
            time_limit_seconds=float(
                registration["jabr_pst_adaptation"]["fresh_independent_ac_wall_seconds"]
            ),
            relative_gap_tolerance=float(config["relative_gap_tolerance"]),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(config["threads"]),
            ),
        )
        if independent.vm:
            predicted_vm, predicted_flows = ac_result_prediction_record(study, result)
            comparison = independent_ac_comparison(
                study,
                predicted_vm,
                predicted_flows,
                independent,
            )
    record = {
        "schema_version": "case14_extended_miqcp_v1",
        "status": result.status,
        "global_optimality_status": (
            "PASS_GAP_TARGET"
            if result.relative_gap <= float(config["relative_gap_tolerance"])
            else "PARTIAL_TIME_LIMIT_WITH_GAP"
        ),
        "finished_at_utc": utc_now(),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": sha256(PREREGISTRATION),
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "configuration": config,
        "information_firewall": registration["information_firewall"]["miqcp_forbidden_inputs"],
        "environment": environment_record(),
        "result": {
            **asdict(result),
            "gap_percent": 100.0 * result.relative_gap,
            "distinct_complete_tap_vectors_visited": None,
            "tap_visit_metric_status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
            "fresh_independent_ac": None if independent is None else asdict(independent),
            "independent_ac_comparison": comparison,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(json_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = sha256(OUTPUT)
    report.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "globality": record["global_optimality_status"],
        "tap_vector": list(result.tap_vector),
        "objective": result.objective,
        "lower_bound": result.lower_bound,
        "gap_percent": 100.0 * result.relative_gap,
        "runtime_seconds": result.runtime_seconds,
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result.tap_vector else 2


def _render(record, digest):
    row = record["result"]
    return "\n".join((
        "# Case14 Extended Exact Discrete AC-MIQCP",
        "",
        f"Status: **{record['status']}**",
        f"Globality: **{record['global_optimality_status']}**",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Objective: `{row['objective']}`",
        f"Lower bound: `{row['lower_bound']}`",
        f"Gap: `{row['gap_percent']}%`",
        f"Runtime: `{row['runtime_seconds']} s`",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
    ))


if __name__ == "__main__":
    raise SystemExit(main())
