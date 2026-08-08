#!/usr/bin/env python3
"""Create the non-destructive v2 erratum and paper-facing comparison artifact."""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/experiments/case14_literature_comparison_v1.json"
OUTPUT = ROOT / "results/experiments/case14_literature_comparison_v2.json"
REPORT = OUTPUT.with_suffix(".md")
SOURCE_SHA256 = "c66b41530f25d4d262f98a053cd15966a4025efa3d49552ee93eeb6b46fda3bf"


def main() -> int:
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("refusing to overwrite the v2 comparison artifact")
    if _sha256(SOURCE) != SOURCE_SHA256:
        raise ValueError("the immutable v1 solver output does not match its registered hash")
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    record = copy.deepcopy(source)
    a = record["group_a"]["baseline"]
    b = record["group_b"]["baseline"]
    m = record["group_a"]["proposed_method"]

    for row in (a, b):
        row["distinct_complete_tap_vectors_visited"] = None
        row["tap_visit_metric_status"] = "PARTIAL_NOT_EXPOSED_BY_SOLVER"
        row["reported_final_incumbent_tap_vectors"] = int(bool(row["tap_vector"]))
    a["gap_percent"] = 100.0 * a["relative_relaxation_gap"]
    b["gap_percent"] = 100.0 * b["relative_gap"]
    a["physical_validation_status"] = "PARTIAL_AC_INFEASIBLE"
    b["global_optimality_status"] = "PARTIAL_TIME_LIMIT_WITH_23P51_PERCENT_GAP"
    m["global_optimality_status"] = "PARTIAL_WALL_TIME_WITH_27P11_PERCENT_GAP"

    _assert_solver_evidence(m, a, b)
    conclusion = (
        "On the preregistered meshed IEEE 14-bus restoration case, the strengthened "
        "Chowdhury cyclic-envelope MISOCP selected (3,-1,0,1) with a 0.000111% "
        "solver gap and a maximum edge-SOC slack of 2.29e-9, yet the independently "
        "solved original AC model proved that tap vector infeasible; its recovered-"
        "angle cycle residual was 4.17 degrees despite zero explicit-theta cycle "
        "residual. The strict Kocuk-Luo method selected (2,-6,5,1), reproduced an "
        "AC-feasible cost of 3259.3033, and passed its strict, integrated, and "
        "branching certificate checks. Against the exact factorized discrete AC-MIQCP "
        "benchmark, its AC-feasible incumbent was 0.829% cheaper, although the "
        "900-second benchmark had the stronger lower bound and smaller reported gap "
        "(23.51% versus 27.11%). These data support claims of AC-consistency and "
        "incumbent-economy advantage on this frozen instance, not claims of speed or "
        "global-optimality-gap superiority."
    )
    record.update({
        "schema_version": "case14_literature_comparison_v2",
        "status": "COMPLETE",
        "completion_classification": "COMPLETE",
        "metric_completeness": "PARTIAL",
        "finalized_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_v1_path": str(SOURCE.relative_to(ROOT)),
        "source_v1_sha256": SOURCE_SHA256,
        "errata": [
            {
                "scope": "group_a_and_group_b_baseline_visit_count",
                "v1_value": 1,
                "v2_value": None,
                "reason": (
                    "One was the count of returned final incumbent tap vectors, not "
                    "the number of distinct complete tap assignments visited internally."
                ),
            },
            {
                "scope": "preregistration_hayward_byline",
                "reason": (
                    "The frozen short citation omitted Martin Doff-Sotta. The verified "
                    "complete byline is Samuel Hayward, Martin Doff-Sotta, Michael "
                    "Merlin, Matthew Williams, and Thomas Morstyn."
                ),
            },
        ],
        "partial_items": [
            {
                "metric": "baseline_distinct_complete_tap_vectors_visited",
                "status": "PARTIAL_NOT_EXPOSED_BY_SOLVER",
                "impact": (
                    "No exact cross-method visit-count comparison is claimed. Gurobi "
                    "node count, solution count, model solve count, and wall time remain "
                    "reported where available."
                ),
            },
            {
                "metric": "group_a_voltage_and_branch_error_against_original_ac",
                "status": "PARTIAL_AC_INFEASIBLE",
                "impact": (
                    "The independent original-AC model has no feasible state at the "
                    "baseline-selected tap, so the error fields are correctly NA."
                ),
            },
            {
                "metric": "proposed_and_group_b_global_discrete_optimality",
                "status": "PARTIAL_TIME_LIMIT",
                "impact": (
                    "Both retain nonzero global intervals; no globally optimal tap or "
                    "gap-superiority claim is made."
                ),
            },
        ],
        "paper_ready_conclusion": conclusion,
        "paper_ready_rows": _paper_rows(m, a, b),
    })
    record["group_b"]["proposed_method"] = record["group_a"]["proposed_method"]
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    REPORT.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "metric_completeness": record["metric_completeness"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0


def _assert_solver_evidence(m: dict, a: dict, b: dict) -> None:
    assert tuple(m["tap_vector"]) == (2, -6, 5, 1)
    assert tuple(a["tap_vector"]) == (3, -1, 0, 1)
    assert tuple(b["tap_vector"]) == (2, -3, 1, 1)
    assert a["fresh_independent_ac"]["status"] == "INFEASIBLE"
    assert b["fresh_independent_ac"]["status"] == "OPTIMAL"
    assert m["fresh_independent_ac"]["status"] == "OPTIMAL"
    assert m["strict_luo_status"] == "PASS"
    assert m["integrated_kocuk_luo_status"] == "PASS"
    assert m["branching_certificate_status"] == "PASS"
    m_obj = m["independent_ac_comparison"]["independent_ac_objective"]
    b_obj = b["independent_ac_comparison"]["independent_ac_objective"]
    assert math.isclose((b_obj - m_obj) / m_obj, 0.008290808236115088)
    assert a["cycle_metrics"]["maximum_recovered_atan_cycle_residual_deg"] > 4.0
    assert a["soc_metrics"]["maximum_slack"] < 1e-8


def _paper_rows(m: dict, a: dict, b: dict) -> list[dict]:
    return [
        _paper_row("Strict Kocuk-Luo M", m),
        _paper_row("Chowdhury cyclic-envelope MISOCP adaptation", a),
        _paper_row("Exact factorized discrete AC-MIQCP", b),
    ]


def _paper_row(label: str, row: dict) -> dict:
    metrics = row.get("independent_ac_comparison") or {}
    ac = row.get("fresh_independent_ac") or {}
    return {
        "method": label,
        "tap_vector": row.get("tap_vector"),
        "tap_phase_degrees": [2.5 * value for value in row.get("tap_vector", [])],
        "model_objective": row.get("objective"),
        "lower_bound": row.get("lower_bound"),
        "gap_percent": row.get("gap_percent"),
        "independent_original_ac_status": ac.get("status"),
        "independent_original_ac_objective": metrics.get("independent_ac_objective"),
        "relative_economic_difference_percent": (
            None
            if row.get("independent_ac_relative_economic_difference") is None
            else 100.0 * row["independent_ac_relative_economic_difference"]
        ),
        "voltage_max_abs_error_pu": metrics.get("voltage_magnitude_max_abs_error_pu"),
        "voltage_rmse_pu": metrics.get("voltage_magnitude_rmse_pu"),
        "branch_p_max_abs_error_mw": metrics.get("branch_active_flow_max_abs_error_mw"),
        "branch_p_rmse_mw": metrics.get("branch_active_flow_rmse_mw"),
        "branch_q_max_abs_error_mvar": metrics.get("branch_reactive_flow_max_abs_error_mvar"),
        "branch_q_rmse_mvar": metrics.get("branch_reactive_flow_rmse_mvar"),
        "independent_ac_balance_residual_mva": metrics.get(
            "independent_ac_balance_residual_mva"
        ),
        "maximum_soc_slack": (row.get("soc_metrics") or {}).get("maximum_slack"),
        "maximum_recovered_cycle_residual_deg": (
            row.get("cycle_metrics") or {}
        ).get("maximum_recovered_atan_cycle_residual_deg"),
        "distinct_complete_tap_vectors_visited": row.get(
            "distinct_complete_tap_vectors_visited"
        ),
        "tap_visit_metric_status": row.get("tap_visit_metric_status", "MEASURED"),
        "solver_node_count": row.get("node_count"),
        "solver_solution_count": row.get("solution_count"),
        "wall_seconds": row.get("wall_seconds", row.get("runtime_seconds")),
    }


def _render(record: dict, digest: str) -> str:
    rows = record["paper_ready_rows"]
    lines = [
        "# IEEE 14-Bus Literature Comparison — Final v2",
        "",
        "Completion classification: **COMPLETE**",
        "",
        "Metric completeness: **PARTIAL** for the two baselines' exact complete-tap visit "
        "counts, Group A's unavailable AC-state errors, and the nonzero global intervals "
        "retained by method M and Group B.",
        "",
        "## Frozen experimental setting",
        "",
        "- Existing meshed IEEE 14-bus restoration stress scenario; no topology, line, "
        "generator-cost, or load-profile edits.",
        "- PST branches `(0, 2, 5, 9)`, all on cycles; four devices with 13 zero-cost "
        "positions from -15 to +15 degrees in 2.5-degree increments.",
        "- All selected tap vectors were sent to a fresh fixed-tap original nonconvex AC "
        "solve. No baseline result, AC solution, or Cartesian truth entered method M's master.",
        "",
        "## Paper-ready comparison",
        "",
        "| Method | Taps | Original AC | AC cost | LB | Gap (%) | Relative cost (%) | V max/RMSE (p.u.) | P max/RMSE (MW) | Q max/RMSE (Mvar) | AC residual | Time (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['method']} | `{tuple(row['tap_vector'])}` | "
            f"{row['independent_original_ac_status']} | {_fmt(row['independent_original_ac_objective'])} | "
            f"{_fmt(row['lower_bound'])} | {_fmt(row['gap_percent'])} | "
            f"{_fmt(row['relative_economic_difference_percent'])} | "
            f"{_pair(row, 'voltage_max_abs_error_pu', 'voltage_rmse_pu')} | "
            f"{_pair(row, 'branch_p_max_abs_error_mw', 'branch_p_rmse_mw')} | "
            f"{_pair(row, 'branch_q_max_abs_error_mvar', 'branch_q_rmse_mvar')} | "
            f"{_fmt(row['independent_ac_balance_residual_mva'])} | {_fmt(row['wall_seconds'])} |"
        )
    a = rows[1]
    lines.extend([
        "",
        "The `NA` entries for the Chowdhury adaptation are intentional: the independent "
        "original-AC solve proved the selected tap vector infeasible, so voltage and branch-"
        "flow errors against a nonexistent AC state are not manufactured.",
        "",
        "## Relaxation and cycle evidence",
        "",
        f"- Chowdhury-adapted maximum edge-SOC slack: `{a['maximum_soc_slack']:.12g}`.",
        f"- Explicit-theta cycle residual: `0 deg`; recovered atan2 cycle residual: "
        f"`{a['maximum_recovered_cycle_residual_deg']:.9g} deg`.",
        "- Method M and the exact AC-MIQCP incumbent both have zero recovered-angle cycle "
        "residual up to the stored numerical precision.",
        "",
        "## Paper-ready conclusion",
        "",
        record["paper_ready_conclusion"],
        "",
        "## Claim boundaries and errata",
        "",
        "- The Chowdhury source is a continuous transmission SOCP; the four-PST one-hot "
        "model is an explicit adaptation and is strengthened by the repository's existing "
        "edge-minor cuts. Its failure is therefore not produced by weakening the cited model.",
        "- Hayward et al. optimize three-phase distribution SHT placement and NPV with "
        "converter investment/control constraints. It is not device-, network-, or objective-"
        "equivalent to zero-cost transmission PST operation; Group B consequently uses the "
        "stronger exact discrete AC-MIQCP operational benchmark.",
        "- The v1 value `1` for each baseline visit count meant one returned final incumbent, "
        "not one internally visited assignment. v2 reports this metric as `PARTIAL`; Group B "
        "still reports 69,370 solver nodes and four solver incumbents.",
        "- The frozen preregistration's short Hayward citation omitted Martin Doff-Sotta; the "
        "complete verified byline is recorded in the literature audit.",
        "- This is one preregistered stress instance. No speed advantage or globally proven "
        "optimal discrete tap claim is made.",
        "",
        "## Provenance",
        "",
        f"- Immutable raw solver artifact: `{record['source_v1_path']}`",
        f"- Raw artifact SHA-256: `{record['source_v1_sha256']}`",
        f"- Final v2 JSON SHA-256: `{digest}`",
        "",
    ])
    return "\n".join(lines)


def _pair(row: dict, left: str, right: str) -> str:
    return f"{_fmt(row[left])}/{_fmt(row[right])}"


def _fmt(value) -> str:
    if value is None:
        return "NA"
    return f"{float(value):.6g}"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
