from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from pst_decomp.matpower_luo_support import scale_matpower_loads
from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


PLACEMENT = Path(
    "results/experiments/"
    "pglib_case57_pst4_comparators_validation-"
    "case57-pst4-tap3-unit-placement60s.json"
)
DETERMINISTIC_M = Path(
    "results/experiments/"
    "pglib_case57_pst4_comparators_"
    "case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json"
)
DIRECT = Path(
    "results/experiments/"
    "pglib_case57_pst4_direct_discrete_acopf_comparator_"
    "b3start_gap0p5_v1.json"
)
OUTPUT = Path(
    "results/experiments/"
    "pglib_case57_pst4_multiscenario3_two_candidate_ac_screen_v1.json"
)
MULTIPLIERS = (0.98, 1.0, 1.02)
PROBABILITIES = (0.25, 0.5, 0.25)
RADIUS = 0.1


def main() -> None:
    named = build_named_publication_study(
        "case57",
        pst_count=4,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=PLACEMENT,
    )
    study = named.study
    deterministic_record = json.loads(DETERMINISTIC_M.read_text(encoding="utf-8"))
    direct_record = json.loads(DIRECT.read_text(encoding="utf-8"))
    deterministic_tap = tuple(deterministic_record["rows"][0]["tap_vector"])
    direct_tap = tuple(
        direct_record["direct_comparator_result"]["tap_vector"]
    )
    tap_vectors = ((0, 0, 0, 0), deterministic_tap, direct_tap)
    if len(frozenset(tap_vectors)) != 3:
        raise RuntimeError("case57 screen requires three distinct frozen taps")
    scenario_studies = tuple(
        scale_matpower_loads(study, multiplier)
        for multiplier in MULTIPLIERS
    )
    audit = run_pglib_robust_ac_audit(
        scenario_studies,
        tap_vectors=tap_vectors,
        scenario_names=("load_0p98", "load_1p00", "load_1p02"),
        scenario_load_multipliers=MULTIPLIERS,
        nominal_probabilities=PROBABILITIES,
        total_variation_radius=RADIUS,
        audit_kind="TRUTH",
        ac_time_limit_seconds=60.0,
        budget_policy="PER_TAP_SCENARIO",
        parallel_workers=2,
        parallel_backend="spawn_process",
        solver_threads_per_worker=2,
    )
    rows = {row.tap_vector: row for row in audit.tap_rows}
    zero = rows[(0, 0, 0, 0)]
    candidates = (rows[deterministic_tap], rows[direct_tap])
    candidate_summaries = tuple(
        _candidate_summary(zero, row)
        for row in candidates
    )
    authorized = any(
        row["physical_pass"]
        and row["robust_objective_improvement"] > 1e-4
        and row["all_scenarios_improve"]
        for row in candidate_summaries
    )
    payload = {
        "status": "PASS_PHYSICAL_PRESCREEN" if authorized else "STOP_NEGATIVE_SCREEN",
        "claim_scope": "CASE57_MULTISCENARIO3_PHYSICAL_AUTHORIZATION_ONLY",
        "heavy_m_run_authorized": authorized,
        "case": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": [
            device.branch_index for device in study.pst_devices
        ],
        "pst_on_cycle": all(
            device.branch_index in frozenset(cycle_branch_indices(study.network))
            for device in study.pst_devices
        ),
        "tap_domains": [
            list(device.tap_values) for device in study.pst_devices
        ],
        "tap_cost": study.tap_cost((0, 0, 0, 0)),
        "scenario_load_multipliers": list(MULTIPLIERS),
        "nominal_probabilities": list(PROBABILITIES),
        "total_variation_radius": RADIUS,
        "screen_taps": [list(tap) for tap in tap_vectors],
        "zero_tap": _tap_summary(zero),
        "candidate_taps": list(candidate_summaries),
        "audit": audit.to_record(),
        "resource_policy": {
            "parallel_workers": 2,
            "solver_threads_per_worker": 2,
            "maximum_concurrent_threads": 4,
            "per_tap_scenario_time_limit_seconds": 60.0,
        },
        "provenance": {
            "placement": _reference(PLACEMENT),
            "deterministic_m": _reference(DETERMINISTIC_M),
            "independent_direct_miqcp": _reference(DIRECT),
        },
        "firewall": (
            "The screen authorizes compute only. No screened tap, objective, "
            "bound, or AC point is supplied to the M master or its oracles."
        ),
        "forbidden_claims": [
            "global robust optimality over all 81 tap vectors",
            "case57 multiscenario Kocuk-Luo closure",
            "tap uniqueness",
        ],
    }
    safe_payload = _json_safe(payload)
    OUTPUT.write_text(
        json.dumps(safe_payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        _render(safe_payload),
        encoding="utf-8",
    )
    print({
        "status": payload["status"],
        "authorized": authorized,
        "zero_robust_objective": zero.upper_bound,
        "candidates": [
            {
                "tap": row["tap_vector"],
                "robust_improvement": row["robust_objective_improvement"],
                "all_scenarios_improve": row["all_scenarios_improve"],
            }
            for row in candidate_summaries
        ],
        "wall_seconds": audit.wall_seconds,
    })
    print(OUTPUT)
    print(OUTPUT.with_suffix(".md"))


def _candidate_summary(zero, candidate):
    improvements = [
        zero_row.upper_bound - candidate_row.upper_bound
        for zero_row, candidate_row in zip(
            zero.scenario_rows,
            candidate.scenario_rows,
        )
    ]
    return {
        **_tap_summary(candidate),
        "scenario_objective_improvements": improvements,
        "robust_objective_improvement": zero.upper_bound - candidate.upper_bound,
        "all_scenarios_improve": all(value > 1e-4 for value in improvements),
    }


def _tap_summary(row):
    return {
        "tap_vector": list(row.tap_vector),
        "solver_status": row.solver_status,
        "physical_status": row.physical_status,
        "physical_pass": row.physical_status == "PASS",
        "robust_upper_bound": row.upper_bound,
        "robust_lower_bound": row.lower_bound,
        "gap_percent": row.gap_percent,
        "ac_balance_residual": row.ac_balance_residual,
        "max_limit_violation": row.max_limit_violation,
        "scenario_objectives": [
            scenario.upper_bound for scenario in row.scenario_rows
        ],
    }


def _reference(path):
    raw = path.read_bytes()
    return {
        "path": str(path),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _render(payload):
    lines = [
        "# Case57 Three-Scenario Physical Prescreen",
        "",
        f"Status: {payload['status']}",
        f"Heavy M run authorized: {payload['heavy_m_run_authorized']}",
        "",
        "| Tap | Physical | Robust AC objective | Improvement vs zero | "
        "All scenarios improve |",
        "|---|---|---:|---:|---|",
    ]
    zero = payload["zero_tap"]
    lines.append(
        f"| `{zero['tap_vector']}` | {zero['physical_status']} | "
        f"{_format_float(zero['robust_upper_bound'])} | 0 | - |"
    )
    for row in payload["candidate_taps"]:
        lines.append(
            f"| `{row['tap_vector']}` | {row['physical_status']} | "
            f"{_format_float(row['robust_upper_bound'])} | "
            f"{_format_float(row['robust_objective_improvement'])} | "
            f"{row['all_scenarios_improve']} |"
        )
    lines.extend((
        "",
        "This is a compute-authorization screen only. It is not a global "
        "robust tap audit and supplies no warm start, cut, bound, or AC point "
        "to the Kocuk-Luo method.",
        "",
    ))
    return "\n".join(lines)


def _format_float(value):
    return "NA" if value is None else f"{value:.6f}"


if __name__ == "__main__":
    main()
