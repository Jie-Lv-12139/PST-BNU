#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT


INPUTS = {
    "formal_cap5_1800s": (
        ROOT
        / "results"
        / "experiments"
        / "case14_root_feasibility_cut_30m_recovery_v2.json",
        "1be646a5a36299720d034b20a8480d82af9fec7e09943e2e40b8d82379ea3acc",
    ),
    "exploratory_cap30_600s": (
        ROOT
        / "results"
        / "experiments"
        / "case14_root_feasibility_cut_10m_cap30_probe_v1.json",
        "8feb3110d92fbb92c3701abbb9c4257dc9ef309c0540027d5b4c41eebba277d0",
    ),
    "matched_no_root_600s": (
        ROOT
        / "results"
        / "experiments"
        / "case14_root_feasibility_cut_10m_no_root_control_v1.json",
        "809d24314b4f6bc3356eadc9b6e1f12b91fdcde987d93e26ef0a5b4c3d4279c1",
    ),
}
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_root_feasibility_cut_short_comparison_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_inputs() -> dict[str, dict[str, object]]:
    records = {}
    for name, (path, expected_sha256) in INPUTS.items():
        observed = _sha256(path)
        if observed != expected_sha256:
            raise ValueError(
                f"comparison input drifted: {path.relative_to(ROOT)}"
            )
        records[name] = json.loads(path.read_text(encoding="utf-8"))
    return records


def _row(record: dict[str, object]) -> dict[str, object]:
    benchmark = record["benchmark"]
    row, = benchmark["rows"]
    ac = record["independent_original_ac"]
    ac_row, = ac["tap_rows"]
    effect = record["root_feasibility_effect"]
    return {
        "status": record["status"],
        "evidence_mode": record["evidence_mode"],
        "main_and_preprocessing_wall_seconds": record[
            "main_and_preprocessing_wall_seconds"
        ],
        "total_wall_seconds_including_independent_ac": record[
            "total_wall_seconds_including_independent_ac"
        ],
        "tap_vector": row["tap_vector"],
        "upper_bound": row["upper_bound"],
        "lower_bound": row["lower_bound"],
        "gap_percent": row["gap_percent"],
        "master_iterations": row["master_iterations"],
        "unique_tap_vectors_evaluated": row[
            "unique_tap_vectors_evaluated"
        ],
        "root_only_oracles": row["root_only_oracles"],
        "branching_oracles": row["branching_oracles"],
        "spatial_nodes": row["spatial_nodes"],
        "model_solve_count": row["model_solve_count"],
        "scenario_oracle_calls": row["scenario_oracle_calls"],
        "scenario_oracle_batch_wall_seconds": row[
            "scenario_oracle_batch_wall_seconds"
        ],
        "feasibility_no_good_cuts": row["cuts_by_family"].get(
            "feasibility_no_good",
            0,
        ),
        "root_cut_enabled": row["root_feasibility_cut_enabled"],
        "root_cut_cap_seconds": row.get(
            "root_feasibility_cut_max_wall_seconds",
            record["configuration"][
                "root_feasibility_cut_max_wall_seconds"
            ],
        ),
        "root_cut_attempts": row["root_feasibility_cut_attempts"],
        "root_cuts_accepted": row["root_feasibility_cuts"],
        "root_cut_certificate_failures": row[
            "root_feasibility_cut_certificate_failures"
        ],
        "root_cut_time_limits": row[
            "root_feasibility_cut_time_limits"
        ],
        "root_cut_work_seconds": row[
            "root_feasibility_cut_work_seconds"
        ],
        "original_ac_solver_status": ac_row["solver_status"],
        "original_ac_physical_status": ac_row["physical_status"],
        "original_ac_objective": ac_row["upper_bound"],
        "original_ac_balance_residual": ac_row[
            "ac_balance_residual"
        ],
        "original_ac_max_limit_violation": ac_row[
            "max_limit_violation"
        ],
        "attempt_records": effect.get("attempt_records", []),
    }


def _delta(left: float, right: float) -> float:
    if not math.isfinite(float(left)) or not math.isfinite(float(right)):
        raise ValueError("comparison delta requires finite values")
    return float(left) - float(right)


def _validate(records: dict[str, dict[str, object]]) -> None:
    formal = records["formal_cap5_1800s"]
    enabled = records["exploratory_cap30_600s"]
    control = records["matched_no_root_600s"]
    if (
        formal["status"] != "PARTIAL_ROOT_FEASIBILITY_CUT_EFFECT"
        or formal["configuration"][
            "root_feasibility_cut_max_wall_seconds"
        ]
        != 5.0
        or enabled["evidence_mode"]
        != "EXPLORATORY_CAP_DIAGNOSTIC_NOT_FORMAL_EFFECT"
        or enabled["configuration"][
            "root_feasibility_cut_max_wall_seconds"
        ]
        != 30.0
        or control["evidence_mode"] != "EQUAL_TIME_NO_ROOT_BASELINE"
    ):
        raise ValueError("comparison evidence identity mismatch")
    enabled_config = dict(enabled["configuration"])
    control_config = dict(control["configuration"])
    changed = {
        key
        for key in enabled_config | control_config
        if enabled_config.get(key) != control_config.get(key)
    }
    if changed != {"use_root_perspective_feasibility_cuts"}:
        raise ValueError(f"matched comparison drifted: {sorted(changed)}")
    enabled_row = _row(enabled)
    control_row = _row(control)
    for row in (enabled_row, control_row):
        if (
            row["original_ac_solver_status"] != "COMPLETE"
            or row["original_ac_physical_status"] != "PASS"
        ):
            raise ValueError("independent original-AC gate failed")
    if (
        enabled_row["tap_vector"] != control_row["tap_vector"]
        or enabled_row["upper_bound"] != control_row["upper_bound"]
    ):
        raise ValueError("matched pair did not retain tap and incumbent")


def _build_record(
    records: dict[str, dict[str, object]],
) -> dict[str, object]:
    rows = {name: _row(record) for name, record in records.items()}
    enabled = rows["exploratory_cap30_600s"]
    control = rows["matched_no_root_600s"]
    attempts = enabled["attempt_records"]
    completed = [
        attempt
        for attempt in attempts
        if attempt["status"] == "CERTIFICATE_FAILURE"
    ]
    status_counts = Counter(attempt["status"] for attempt in attempts)
    reason_counts = Counter(
        attempt["failure_reason"] for attempt in attempts
    )
    matched_delta = {
        "convention": "matched_no_root_minus_cap30_enabled",
        "lower_bound": _delta(
            control["lower_bound"],
            enabled["lower_bound"],
        ),
        "upper_bound": _delta(
            control["upper_bound"],
            enabled["upper_bound"],
        ),
        "gap_percentage_points": _delta(
            control["gap_percent"],
            enabled["gap_percent"],
        ),
        "main_and_preprocessing_wall_seconds": _delta(
            control["main_and_preprocessing_wall_seconds"],
            enabled["main_and_preprocessing_wall_seconds"],
        ),
        "master_iterations": (
            control["master_iterations"] - enabled["master_iterations"]
        ),
        "unique_tap_vectors_evaluated": (
            control["unique_tap_vectors_evaluated"]
            - enabled["unique_tap_vectors_evaluated"]
        ),
        "spatial_nodes": (
            control["spatial_nodes"] - enabled["spatial_nodes"]
        ),
        "model_solve_count": (
            control["model_solve_count"] - enabled["model_solve_count"]
        ),
        "feasibility_no_good_cuts": (
            control["feasibility_no_good_cuts"]
            - enabled["feasibility_no_good_cuts"]
        ),
        "root_cut_work_seconds": _delta(
            control["root_cut_work_seconds"],
            enabled["root_cut_work_seconds"],
        ),
    }
    return {
        "schema_version": (
            "case14_root_feasibility_cut_short_comparison_v1"
        ),
        "status": "PARTIAL_ROOT_FEASIBILITY_CUT_NOT_EFFECTIVE",
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "material_passport": {
            "origin_skill": "academic-research-suite/experiment-agent",
            "origin_mode": "post-run evidence synthesis",
            "verification_status": "VERIFIED_INPUTS_PARTIAL_CLAIM",
            "version_label": (
                "case14_root_feasibility_cut_short_comparison_v1"
            ),
        },
        "physical_identity": {
            "case": "pglib_opf_case14_ieee",
            "meshed": True,
            "pst_branch_indices": [0, 2, 5, 9],
            "all_psts_on_cycles": True,
            "pst_count": 4,
            "positions_per_pst": 13,
            "tap_step_degrees": 2.5,
            "tap_range_degrees": [-15.0, 15.0],
            "direct_tap_cost": 0.0,
            "factorized_selector_binaries": 52,
            "cartesian_size_metadata_only": 28561,
        },
        "input_evidence": {
            name: {
                "path": str(path.relative_to(ROOT)),
                "sha256": expected_sha256,
            }
            for name, (path, expected_sha256) in INPUTS.items()
        },
        "analysis_source": {
            "path": str(Path(__file__).resolve().relative_to(ROOT)),
            "sha256": _sha256(Path(__file__).resolve()),
        },
        "rows": rows,
        "matched_600s_delta": matched_delta,
        "cap_diagnostic": {
            "cap5_formal_result": (
                "Five of five attempts ended at the root-cut time limit; "
                "per-attempt numerical telemetry is PARTIAL because that "
                "artifact predates attempt-record serialization."
            ),
            "cap30_attempt_status_counts": dict(status_counts),
            "cap30_failure_reason_counts": dict(reason_counts),
            "cap30_completed_certificate_attempts": len(completed),
            "cap30_completed_primal_slacks": [
                attempt["primal_slack"] for attempt in completed
            ],
            "cap30_completed_anchor_values": [
                attempt["anchor_value"] for attempt in completed
            ],
            "required_positive_anchor_margin": 1e-7,
            "cap30_completed_attempts_have_positive_slack": any(
                attempt["primal_slack"] > 1e-7 for attempt in completed
            ),
            "cap30_completed_attempts_exclude_anchor": any(
                attempt["anchor_value"] > 1e-7 for attempt in completed
            ),
            "time_only_failure_hypothesis": "REJECTED",
        },
        "mechanism_analysis": {
            "observed": [
                "At 5 seconds, every recorded root-cut attempt timed out.",
                "At 30 seconds, three attempts completed all recovery profiles but returned zero artificial slack and a nonpositive certified anchor value.",
                "The completed dual gaps were small, so the rejection was anchor_not_excluded rather than a loose dual-gap gate.",
                "The matched no-root control selected the same tap and incumbent, with a 0.009393 higher lower bound and a 0.000271 percentage-point lower gap.",
            ],
            "implementation_facts": [
                "The fixed-tap Kocuk root enables OBBT, edge-minor cuts, angle envelopes, cycle McCormick cuts, discretized cycle McCormick cuts, and cycle SDP cuts.",
                "The globally transferable perspective feasibility model receives global parametric OBBT rows and root SDP rows, while fixed-tap-dependent root McCormick rows are deliberately not transferred.",
                "A selector feasibility cut is accepted only when its certified affine value excludes the selected anchor by more than 1e-7.",
            ],
            "inference": (
                "The fixed-tap root infeasibility is being proved by a "
                "tighter constraint system than the globally transferable "
                "perspective feasibility model. Once the latter is solved, "
                "its zero artificial slack shows that it is feasible at the "
                "anchor, so no valid separating selector cut exists in that "
                "relaxation. The principal blocker is therefore missing "
                "globally parameterized conflict information, not merely "
                "insufficient wall time or an overly strict dual-gap test."
            ),
        },
        "recommendation": {
            "current_safe_policy": (
                "Keep exact no-good fallback and leave the experimental root "
                "cut disabled for this frozen case14 setting; do not weaken "
                "the positive anchor-margin gate."
            ),
            "next_cut_design": [
                "Expose the tap dependence of the fixed-tap OBBT and McCormick tightening explicitly in selector variables, then derive a Farkas or perspective certificate from that fully parameterized model.",
                "Alternatively derive a solver-backed conflict cut over a proven subset of tap choices; use a generalized no-good only when an IIS or conflict certificate proves that the subset alone is infeasible.",
                "Validate every proposed generalized cut over independent feasible taps and retain no-good fallback whenever the certificate is absent or numerically weak.",
            ],
            "not_recommended": [
                "Increasing the root-cut cap again without changing the certificate model.",
                "Accepting zero-slack or nonpositive-anchor rows by relaxing the gate.",
                "Claiming convergence, economic, or certificate superiority from these runs.",
            ],
        },
        "paper_usable_conclusion": (
            "PARTIAL: On the frozen meshed IEEE 14-bus case with four "
            "zero-cost 13-position PSTs, the solver-backed root-feasibility "
            "extension accepted no globally valid cut. Raising the per-attempt "
            "cap from 5 s to 30 s converted three timeouts into completed "
            "certificate checks, but each had zero artificial slack and a "
            "nonpositive anchor margin. A matched 600 s no-root control chose "
            "the same AC-feasible tap and incumbent and achieved a marginally "
            "stronger lower bound. Thus the present globally transferable "
            "root model lacks the tap-dependent conflict information used to "
            "prove fixed-tap infeasibility; exact no-good fallback remains "
            "necessary, and no root-cut advantage is claimed."
        ),
    }


def _render(record: dict[str, object]) -> str:
    rows = record["rows"]
    delta = record["matched_600s_delta"]
    cap = record["cap_diagnostic"]
    mechanism = record["mechanism_analysis"]
    recommendation = record["recommendation"]
    labels = (
        ("formal_cap5_1800s", "Root cut, cap 5 s, 1800 s"),
        ("exploratory_cap30_600s", "Root cut, cap 30 s, 600 s"),
        ("matched_no_root_600s", "No root cut, 600 s"),
    )
    table = []
    for key, label in labels:
        row = rows[key]
        table.append(
            "| "
            + " | ".join(
                (
                    label,
                    str(tuple(row["tap_vector"])),
                    f"{row['upper_bound']:.6f}",
                    f"{row['lower_bound']:.6f}",
                    f"{row['gap_percent']:.6f}",
                    str(row["unique_tap_vectors_evaluated"]),
                    str(row["root_cut_attempts"]),
                    str(row["root_cuts_accepted"]),
                    f"{row['root_cut_work_seconds']:.3f}",
                    row["original_ac_physical_status"],
                )
            )
            + " |"
        )
    lines = [
        "## Material Passport",
        "",
        "- Origin Skill: academic-research-suite/experiment-agent",
        "- Origin Mode: post-run evidence synthesis",
        f"- Origin Date: {record['generated_at_utc']}",
        "- Verification Status: VERIFIED_INPUTS_PARTIAL_CLAIM",
        "- Version Label: case14_root_feasibility_cut_short_comparison_v1",
        "",
        "# Case14 4×13 Root-Feasibility-Cut Short Comparison",
        "",
        f"Status: `{record['status']}`",
        "",
        "| Run | Tap | UB | LB | Gap (%) | Unique taps | Root attempts | Accepted | Root work (s) | Original AC |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
        *table,
        "",
        "The two 600-second rows differ only in the root-feasibility-cut switch.",
        f"The no-root row changed LB by `{delta['lower_bound']:.9f}` and gap by "
        f"`{delta['gap_percentage_points']:.9f}` percentage points relative to "
        "the cap-30 enabled row; both retained the same tap and UB.",
        "Runtime is recorded as fact only, not as a speed claim.",
        "",
        "## Failure mechanism",
        "",
        f"The 30-second probe produced `{cap['cap30_attempt_status_counts']}` and "
        f"failure reasons `{cap['cap30_failure_reason_counts']}`.",
        f"Completed primal slacks were `{cap['cap30_completed_primal_slacks']}`; "
        f"completed certified anchor values were `{cap['cap30_completed_anchor_values']}`.",
        "The required anchor margin was `1e-7`, so none excluded its anchor.",
        "",
        mechanism["inference"],
        "",
        "## Recommended direction",
        "",
        recommendation["current_safe_policy"],
        "",
        *(
            f"- {item}" for item in recommendation["next_cut_design"]
        ),
        "",
        "Do not increase the cap again or relax the anchor gate without changing",
        "the globally parameterized certificate model.",
        "",
        "## Paper-usable conclusion",
        "",
        record["paper_usable_conclusion"],
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite comparison artifacts")
    records = _read_inputs()
    _validate(records)
    result = _build_record(records)
    OUTPUT.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    report.write_text(_render(result), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": result["status"],
                "output": str(OUTPUT.relative_to(ROOT)),
                "matched_600s_delta": result["matched_600s_delta"],
                "time_only_failure_hypothesis": result[
                    "cap_diagnostic"
                ]["time_only_failure_hypothesis"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
