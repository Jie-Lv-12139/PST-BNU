#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AMENDMENT = (
    ROOT
    / "experiments"
    / "case14_13tap_fresh_two_scenario_m_trajectory_finalization_v2.json"
)
GATE_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_fresh_two_scenario_m_trajectory_gate_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _finite(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def main() -> int:
    if GATE_OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case14 M trajectory V2 gate")
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    if amendment["status"] != "FROZEN_POSTPROCESSING_ONLY_V2":
        raise ValueError("case14 M trajectory V2 amendment is inactive")
    for source in amendment["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 M trajectory V2 source drifted: {source['path']}"
            )

    preregistration_path = ROOT / amendment["preregistration_path"]
    registration = json.loads(preregistration_path.read_text(encoding="utf-8"))
    benchmark_path = ROOT / amendment["benchmark_path"]
    report_path = ROOT / amendment["report_path"]
    benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
    rows = benchmark["rows"]
    if len(rows) != 1 or rows[0]["method"] != "M":
        raise ValueError("case14 M trajectory benchmark must contain one M row")
    row = rows[0]
    tap = tuple(int(value) for value in (row["tap_vector"] or ()))
    lower = row["lower_bound"]
    upper = row["upper_bound"]
    gap = row["gap_percent"]
    finite_interval = (
        _finite(lower)
        and _finite(upper)
        and float(lower) <= float(upper)
        and _finite(gap)
    )
    cuts = row["cuts_by_family"]
    thresholds = registration["decision_thresholds"]
    checks = {
        "case_and_domain_identity": (
            benchmark["case"] == "pglib_opf_case14_ieee"
            and benchmark["pst_count"] == 4
            and all(
                tuple(domain) == tuple(range(-6, 7))
                for domain in benchmark["tap_domains"]
            )
            and benchmark["pst_on_cycle"]
        ),
        "zero_direct_tap_cost": benchmark["direct_tap_cost"] == 0.0,
        "factorized_selector": (
            row["selector_encoding"] == "factorized_per_pst_one_hot"
            and row["selector_binary_count"] == 52
            and row["cartesian_tap_vector_count"] == 28561
            and not row["active_path_materialized_tap_vectors"]
            and not row["active_path_uses_exhaustive_truth"]
        ),
        "finite_ordered_interval": finite_interval,
        "trajectory_gap": (
            finite_interval
            and float(gap) <= float(thresholds["maximum_gap_percent"])
        ),
        "far_selected_tap": (
            bool(tap)
            and max(abs(value) for value in tap)
            >= int(thresholds["minimum_absolute_tap_index"])
        ),
        "strict_luo": row["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo": (
            row["integrated_kocuk_luo_status"] == "PASS"
        ),
        "complete_cglp_created": cuts.get("cglp", 0) >= 1,
        "complete_dual_frontier": (
            row["dual_backed_leaves"]
            + row["certified_infeasible_leaves"]
            > 0
            and row["missing_dual_leaves"] == 0
        ),
        "original_ac_physical": (
            _finite(row["ac_balance_residual"])
            and float(row["ac_balance_residual"]) <= 1e-6
            and _finite(row["max_limit_violation"])
            and float(row["max_limit_violation"]) <= 1e-6
        ),
        "no_worker_failure": (
            row["scenario_parallel_worker_failure_count"] == 0
        ),
        "nonenumerative_access": (
            row["full_oracle_and_reference_tap_fraction"]
            <= float(thresholds["maximum_combined_access_fraction"])
        ),
        "persistent_master": row["master_model_build_count"] <= 1,
    }
    if all(checks.values()):
        raise ValueError(
            "V2 finalizer expected the frozen no-incumbent trajectory to fail"
        )
    gate = {
        "schema_version": (
            "case14_13tap_fresh_two_scenario_m_trajectory_gate_v2"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": "NO_GO",
        "checks": checks,
        "trajectory_summary": {
            "row_status": row["status"],
            "tap_vector": list(tap),
            "lower_bound": lower,
            "upper_bound": upper,
            "gap_percent": gap,
            "strict_luo_status": row["strict_luo_status"],
            "integrated_kocuk_luo_status": (
                row["integrated_kocuk_luo_status"]
            ),
            "termination_reason": row["termination_reason"],
            "wall_seconds": row["wall_seconds"],
            "master_iterations": row["master_iterations"],
            "scenario_oracle_calls": row["scenario_oracle_calls"],
            "unique_tap_vectors_evaluated": (
                row["unique_tap_vectors_evaluated"]
            ),
            "combined_tap_access": (
                row["full_oracle_and_reference_distinct_taps"]
            ),
            "combined_tap_access_fraction": (
                row["full_oracle_and_reference_tap_fraction"]
            ),
            "dual_backed_leaves": row["dual_backed_leaves"],
            "certified_infeasible_leaves": (
                row["certified_infeasible_leaves"]
            ),
            "missing_dual_leaves": row["missing_dual_leaves"],
            "cuts_by_family": cuts,
            "master_model_build_count": row["master_model_build_count"],
        },
        "execution_incident": amendment["execution_incident"],
        "benchmark_path": str(benchmark_path.relative_to(ROOT)),
        "benchmark_sha256": _sha256(benchmark_path),
        "report_path": str(report_path.relative_to(ROOT)),
        "report_sha256": _sha256(report_path),
        "preregistration_path": str(
            preregistration_path.relative_to(ROOT)
        ),
        "preregistration_sha256": _sha256(preregistration_path),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "authorization": "NO_FORMAL_M_B2_OR_FINALIZER",
    }
    GATE_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    GATE_OUTPUT.write_text(
        json.dumps(gate, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "gate_output": str(GATE_OUTPUT.relative_to(ROOT)),
                "screen_result": gate["screen_result"],
                "authorization": gate["authorization"],
                "failed_checks": [
                    name for name, passed in checks.items() if not passed
                ],
                "trajectory_summary": gate["trajectory_summary"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
