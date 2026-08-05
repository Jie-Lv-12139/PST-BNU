#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case57_pst4_13tap_v4_shallow_final_audit_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "pglib_case57_pst4_comparators_case57-pst4-tap13-v4-shallow3-"
    "final120000s-cert3-recycle1-gap2pct-core4.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case57_pst4_13tap_v4_shallow_final_certificate_v1.json"
)
REPORT = OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_SHALLOW_FINAL_OUTPUT":
        raise ValueError("case57 shallow-final audit is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case57 shallow-final audit input drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case57 shallow-final audit runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _finite(value):
    return value is not None and math.isfinite(float(value))


def _render(payload):
    metrics = payload["metrics"]
    lines = [
        "# Case57 Four-PST 13-Position Shallow-Main Final Audit",
        "",
        f"- status: `{payload['status']}`",
        f"- claim status: `{payload['claim_status']}`",
        f"- tap: `{metrics['tap_vector']}`",
        f"- upper bound: `{metrics['upper_bound']}`",
        f"- lower bound: `{metrics['lower_bound']}`",
        f"- certified gap: `{metrics['gap_percent']:.6f}%`",
        f"- distinct full/reference taps: `{metrics['distinct_taps']}/28561`",
        f"- missing dual leaves: `{metrics['missing_dual_leaves']}`",
        "",
        "## Gates",
        "",
    ]
    lines.extend(
        f"- {name}: `{'PASS' if passed else 'FAIL'}`"
        for name, passed in payload["checks"].items()
    )
    lines.extend(("", "## Claim Boundary", "", payload["claim_boundary"], ""))
    return "\n".join(lines)


def main() -> int:
    registration, registration_sha = _load_registration()
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite case57 shallow-final audit")
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    if len(result.get("rows", ())) != 1:
        raise ValueError("case57 shallow-final result must contain one method row")
    row = result["rows"][0]
    cuts = row.get("cuts_by_family", {})
    configuration = result.get("run_configuration", {})
    upper = row.get("upper_bound")
    lower = row.get("lower_bound")
    gap_percent = row.get("gap_percent")
    tap_fraction = row.get("full_oracle_and_reference_tap_fraction")
    tolerance = float(registration["physical_tolerance"])
    checks = {
        "method_M_only": row.get("method") == "M",
        "row_status_pass": row.get("status") == "PASS",
        "finite_ordered_interval": bool(
            _finite(upper) and _finite(lower) and float(lower) <= float(upper)
        ),
        "certified_gap_at_most_two_percent": bool(
            _finite(gap_percent)
            and float(gap_percent)
            <= 100.0 * float(registration["maximum_relative_gap"])
        ),
        "strict_luo": row.get("strict_luo_status") == "PASS",
        "integrated_kocuk_luo": (
            row.get("integrated_kocuk_luo_status") == "PASS"
        ),
        "spatial_branching_certificate": (
            row.get("branching_certificate_status") == "PASS"
            and int(row.get("branching_certificate_solved_nodes", 0))
            >= int(registration["minimum_branching_certificate_solved_nodes"])
        ),
        "complete_leaf_dual_coverage": (
            int(row.get("missing_dual_leaves", -1)) == 0
            and int(cuts.get("leaf_parametric_certificate_failure", 0)) == 0
            and int(cuts.get("leaf_feasibility_cut_certificate_failure", 0)) == 0
        ),
        "reference_transfer_complete": (
            int(cuts.get("partition_reference_failure", 0)) == 0
            and int(cuts.get("partition_reference_selection_failure", 0)) == 0
        ),
        "scenario_workers_complete": (
            int(row.get("scenario_parallel_worker_failure_count", -1)) == 0
        ),
        "worker_lifecycle_isolated": (
            int(configuration.get("scenario_worker_max_tasks_per_child", -1)) == 1
            and configuration.get("scenario_parallel_backend") == "spawn_process"
            and row.get("scenario_parallel_backend") == "spawn_process"
            and int(row.get("scenario_parallel_workers_effective", -1)) == 1
        ),
        "shallow_main_and_three_node_certificate": (
            configuration.get("effective_main_loop_max_spatial_nodes_by_method")
            == '{"M":3}'
            and configuration.get(
                "effective_certificate_max_spatial_nodes_by_method"
            ) == '{"M":3}'
        ),
        "original_ac_physical": bool(
            _finite(row.get("ac_balance_residual"))
            and float(row["ac_balance_residual"]) <= tolerance
            and _finite(row.get("max_limit_violation"))
            and float(row["max_limit_violation"]) <= tolerance
        ),
        "factorized_non_enumeration": bool(
            row.get("active_path_materialized_tap_vectors") is False
            and row.get("active_path_uses_exhaustive_truth") is False
            and _finite(tap_fraction)
            and float(tap_fraction)
            <= float(registration["maximum_distinct_tap_fraction"])
            and int(row.get("selector_binary_count", -1)) == 52
            and int(row.get("cartesian_tap_vector_count", -1)) == 28561
        ),
        "zero_direct_tap_cost": float(row.get("tap_cost", math.inf)) == 0.0,
        "frozen_case_and_domain": bool(
            result.get("case") == "pglib_opf_case57_ieee"
            and int(result.get("pst_count", -1)) == 4
            and result.get("tap_steps_deg") == [1.0, 1.0, 1.0, 1.0]
            and all(len(block) == 13 for block in result.get("tap_domains", ()))
        ),
    }
    passed = all(checks.values())
    payload = {
        "schema_version": "case57_pst4_13tap_v4_shallow_final_certificate_v1",
        "status": "PASS" if passed else "PARTIAL",
        "claim_status": (
            "COMPLETE_CASE57_SCALE_ROW" if passed else "PARTIAL_NOT_COMPLETE"
        ),
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "result": str(RESULT.relative_to(ROOT)),
        "result_sha256": _sha256(RESULT),
        "checks": checks,
        "metrics": {
            "tap_vector": row.get("tap_vector"),
            "upper_bound": upper,
            "lower_bound": lower,
            "gap_percent": gap_percent,
            "distinct_taps": row.get("full_oracle_and_reference_distinct_taps"),
            "distinct_tap_fraction": tap_fraction,
            "master_iterations": row.get("master_iterations"),
            "scenario_oracle_calls": row.get("scenario_oracle_calls"),
            "spatial_nodes": row.get("spatial_nodes"),
            "branching_certificate_solved_nodes": row.get(
                "branching_certificate_solved_nodes"
            ),
            "missing_dual_leaves": row.get("missing_dual_leaves"),
            "wall_seconds": row.get("wall_seconds"),
        },
        "claim_boundary": (
            "This certificate covers the 57-bus, four-PST by 13-position, "
            "one-degree pure-V4 scale row only. Main-loop spatial work is "
            "capped at three nodes per fixed tap and the final Kocuk "
            "certificate must itself solve at least three nodes. It does not "
            "claim nonzero case57 benefit or 2.5-degree realism for this row."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    REPORT.write_text(_render(payload), encoding="utf-8")
    print(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
