#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

import experiments.run_case30_13tap_profile_a_deterministic_m as profile_runner
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_benefit_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_profile_a_benefit_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_json(path: Path, expected_sha: str) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha:
        raise ValueError(f"case30 profile-A benefit input drifted: {path}")
    return json.loads(raw.decode("utf-8"))


def _load_registration() -> tuple[dict, str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_BENEFIT_CERTIFICATE":
        raise ValueError("case30 profile-A benefit protocol is not frozen")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 profile-A benefit runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 profile-A benefit input drifted: {item['path']}"
            )
    return registration, hashlib.sha256(raw).hexdigest()


def _single_benchmark_row(record: dict) -> dict:
    rows = record.get("benchmark", {}).get("rows")
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError("profile-A M artifact must contain one benchmark row")
    return rows[0]


def _single_tap_audit_row(record: dict) -> dict:
    rows = record.get("selected_tap_original_ac_audit", {}).get("tap_rows")
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError("profile-A M artifact must contain one AC audit row")
    return rows[0]


def _zero_feasibility_row(record: dict, factor_sha: str) -> dict:
    matches = [
        row for row in record.get("ac_rows", [])
        if row.get("tap_vector") == [0, 0]
        and row.get("scenario_factor_sha256") == factor_sha
    ]
    if len(matches) != 1:
        raise ValueError("profile-A zero feasibility row is not unique")
    return matches[0]


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _render(record: dict) -> str:
    certificate = record["certified_benefit"]
    return "\n".join((
        "# Case30 Profile-A Original-AC Benefit Certificate",
        "",
        f"Status: `{record['status']}`",
        f"Selected tap: `{tuple(record['selected_tap_vector'])}`",
        f"Certified relative benefit: `>{certificate['relative_lower_bound']:.2%}`",
        f"Selected AC upper bound: `{certificate['selected_ac_upper_bound']}`",
        f"Zero-tap objective ceiling: `{certificate['zero_tap_objective_ceiling']}`",
        f"Absolute benefit lower bound: `{certificate['absolute_lower_bound']}`",
        f"M interval width: `{certificate['m_certificate_width']}`",
        f"Benefit/width ratio: `{certificate['benefit_to_m_width_ratio']}`",
        "",
        "This post-M certificate changes no first-stage decision, recourse",
        "model, cut, bound, or solver architecture.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case30 profile-A benefit certificate"
        )
    registration, registration_sha = _load_registration()
    sources = registration["source_artifacts"]
    m_record = _load_json(
        ROOT / sources["profile_a_m"]["path"],
        sources["profile_a_m"]["sha256"],
    )
    zero_record = _load_json(
        ROOT / sources["zero_feasibility"]["path"],
        sources["zero_feasibility"]["sha256"],
    )
    source_protocol = _load_json(
        ROOT / sources["profile_a_protocol"]["path"],
        sources["profile_a_protocol"]["sha256"],
    )
    physical = build_preregistered_physical_bundle(
        ROOT / source_protocol["base_physical_protocol"]["path"]
    )
    scenario_set = profile_runner._single_scenario_set(
        physical,
        source_protocol,
    )
    identity = registration["scenario_identity"]
    if scenario_set.fingerprint != identity["scenario_set_fingerprint"]:
        raise ValueError("case30 profile-A benefit scenario drifted")
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != identity["factor_sha256"]:
        raise ValueError("case30 profile-A benefit factor drifted")

    m_row = _single_benchmark_row(m_record)
    selected_ac = _single_tap_audit_row(m_record)
    zero_feasible = _zero_feasibility_row(
        zero_record,
        identity["factor_sha256"],
    )
    evidence = registration["frozen_evidence"]
    selected_tap = tuple(int(value) for value in evidence["selected_tap"])
    selected_upper = float(evidence["selected_ac_upper_bound"])
    m_lower = float(evidence["m_lower_bound"])
    m_upper = float(evidence["m_upper_bound"])
    m_width = m_upper - m_lower
    if tuple(m_row["tap_vector"]) != selected_tap:
        raise ValueError("case30 profile-A selected tap drifted")
    if tuple(selected_ac["tap_vector"]) != selected_tap:
        raise ValueError("case30 profile-A selected AC tap drifted")
    if abs(float(selected_ac["upper_bound"]) - selected_upper) > 1e-9:
        raise ValueError("case30 profile-A selected AC upper bound drifted")
    if abs(float(m_row["lower_bound"]) - m_lower) > 1e-9:
        raise ValueError("case30 profile-A M lower bound drifted")
    if abs(float(m_row["upper_bound"]) - m_upper) > 1e-9:
        raise ValueError("case30 profile-A M upper bound drifted")

    certificate = registration["certificate"]
    beta = float(certificate["relative_benefit_threshold"])
    ceiling = float(certificate["zero_tap_objective_ceiling"])
    if abs(ceiling - selected_upper / (1.0 - beta)) > 1e-9:
        raise ValueError("case30 profile-A benefit ceiling rule drifted")
    started = time.perf_counter()
    result = solve_fixed_tap_acopf(
        scenario.study,
        (0, 0),
        time_limit_seconds=float(certificate["time_limit_seconds"]),
        relative_gap_tolerance=float(
            certificate["relative_gap_tolerance"]
        ),
        solve_options=MatpowerACOPFSolveOptions(
            objective_ceiling=ceiling,
            bound_focus=True,
            threads=int(certificate["threads"]),
        ),
    )
    wall_seconds = time.perf_counter() - started
    required_status = certificate["required_solver_status"]
    ceiling_infeasible = result.status == required_status
    absolute_benefit = ceiling - selected_upper if ceiling_infeasible else None
    checks = {
        "zero_tap_prior_original_ac_feasible": (
            zero_feasible["physical_status"] == "PASS"
            and float(zero_feasible["max_power_balance_residual_mva"]) <= 1e-6
            and float(zero_feasible["max_limit_violation"]) <= 1e-6
        ),
        "selected_tap_original_ac_feasible": (
            selected_ac["physical_status"] == "PASS"
            and float(selected_ac["ac_balance_residual"]) <= 1e-6
            and float(selected_ac["max_limit_violation"]) <= 1e-6
        ),
        "zero_objective_ceiling_infeasible": ceiling_infeasible,
        "relative_benefit_above_five_percent": ceiling_infeasible,
        "benefit_exceeds_m_certificate_width": (
            absolute_benefit is not None
            and absolute_benefit > m_width + 1e-6
        ),
        "far_tap_selection": max(abs(value) for value in selected_tap) >= 4,
        "strict_luo": m_row["strict_luo_status"] == "PASS",
        "integrated_kocuk_luo": (
            m_row["integrated_kocuk_luo_status"] == "PASS"
        ),
        "final_spatial_certificate": (
            m_row["branching_certificate_status"] == "PASS"
        ),
        "factorized_nonenumeration": (
            m_row["selector_encoding"] == "factorized_per_pst_one_hot"
            and m_row["selector_binary_count"] == 26
            and not m_row["active_path_materialized_tap_vectors"]
            and not m_row["active_path_uses_exhaustive_truth"]
            and m_row["full_oracle_and_reference_tap_fraction"] <= 0.5
        ),
        "zero_direct_tap_cost": m_row["tap_cost"] == 0.0,
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case30_13tap_profile_a_benefit_v1",
        "status": (
            "PASS_CASE30_PROFILE_A_BENEFIT_CERTIFICATE"
            if passed else "PARTIAL_CASE30_PROFILE_A_BENEFIT_CERTIFICATE"
        ),
        "claim_scope": "POST_M_PROFILE_A_ORIGINAL_AC_VALUE_CERTIFICATE",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "source_artifacts": sources,
        "selected_tap_vector": list(selected_tap),
        "zero_tap_vector": [0, 0],
        "zero_ceiling_solve": {
            "status": result.status,
            "solver_status_code": result.solver_status_code,
            "objective": _finite_or_none(result.objective),
            "lower_bound": _finite_or_none(result.lower_bound),
            "runtime_seconds": _finite_or_none(result.runtime_seconds),
        },
        "certified_benefit": {
            "relative_lower_bound": beta,
            "strict_inequality": ceiling_infeasible,
            "selected_ac_upper_bound": selected_upper,
            "zero_tap_objective_ceiling": ceiling,
            "absolute_lower_bound": absolute_benefit,
            "m_certificate_width": m_width,
            "benefit_to_m_width_ratio": (
                absolute_benefit / m_width
                if absolute_benefit is not None and m_width > 0.0
                else None
            ),
            "proof": (
                "J0 > U_selected/(1-beta) implies "
                "(J0-U_selected)/J0 > beta"
            ),
        },
        "scientific_checks": checks,
        "diagnostics": {
            "raw_m_wrapper_status": m_record["status"],
            "partition_reference_failures": m_record["diagnostics"][
                "partition_reference_failures"
            ],
            "pareto_rows": m_record["diagnostics"]["pareto_rows"],
        },
        "information_boundary": registration["information_boundary"],
        "wall_seconds": wall_seconds,
        "case_closed": False,
        "project_complete": False,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "zero_ceiling_status": result.status,
        "relative_benefit_lower_bound": beta if ceiling_infeasible else None,
        "absolute_benefit_lower_bound": absolute_benefit,
        "m_certificate_width": m_width,
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
