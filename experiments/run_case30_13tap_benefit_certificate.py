#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.pst_13tap_physical import ROOT
from pst_decomp.pst_13tap_physical_final_v4 import (
    build_physical_final_v4_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_benefit_certificate_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_original_ac_benefit_certificate_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _finite_or_none(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _load_json(path: Path, expected_hash: str, schema: str):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_hash:
        raise ValueError(f"frozen validation input hash mismatch: {path.name}")
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != schema:
        raise ValueError(f"frozen validation input schema mismatch: {path.name}")
    return record


def _load_registration():
    raw = REGISTRATION.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("schema_version") != (
        "case30_13tap_benefit_certificate_preregistration_v1"
    ):
        raise ValueError("case30 benefit-certificate schema mismatch")
    if record.get("status") != (
        "PREREGISTERED_AFTER_FINAL_M_BEFORE_INDEPENDENT_BENEFIT_CERTIFICATE"
    ):
        raise ValueError("case30 benefit certificate is not frozen")
    for frozen in record["frozen_inputs"].values():
        if _sha256(ROOT / frozen["path"]) != frozen["sha256"]:
            raise ValueError(
                f"case30 benefit frozen input mismatch: {frozen['path']}"
            )
    return record, hashlib.sha256(raw).hexdigest()


def _single_benchmark_row(record, label):
    rows = record.get("benchmark", {}).get("rows")
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError(f"{label} must contain exactly one benchmark row")
    return rows[0]


def _single_audit_row(record, key, label):
    rows = record.get(key, {}).get("tap_rows")
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError(f"{label} must contain exactly one AC audit row")
    return rows[0]


def _solve_zero_ceiling_task(task):
    scenario_index, scenario, zero, ceiling, time_limit, gap, threads = task
    start = time.perf_counter()
    try:
        result = solve_fixed_tap_acopf(
            scenario.study,
            zero,
            time_limit_seconds=time_limit,
            relative_gap_tolerance=gap,
            solve_options=MatpowerACOPFSolveOptions(
                objective_ceiling=ceiling,
                bound_focus=True,
                threads=threads,
            ),
        )
    except Exception as exc:  # pragma: no cover - process boundary
        return {
            "scenario_index": scenario_index,
            "scenario_name": scenario.name,
            "status": "WORKER_FAILURE",
            "solver_status_code": None,
            "objective": None,
            "lower_bound": None,
            "runtime_seconds": time.perf_counter() - start,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    return {
        "scenario_index": scenario_index,
        "scenario_name": scenario.name,
        "status": result.status,
        "solver_status_code": result.solver_status_code,
        "objective": _finite_or_none(result.objective),
        "lower_bound": _finite_or_none(result.lower_bound),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "worker_error": None,
    }


def _render(record):
    benefit = record["certified_benefit"]
    return "\n".join((
        "# Case30 13-Position Original-AC Benefit Certificate",
        "",
        f"Status: `{record['status']}`",
        f"Selected tap: `{tuple(record['selected_tap_vector'])}`",
        f"Objective ceiling: `{benefit['zero_tap_objective_ceiling']}`",
        f"Selected AC upper bound: `{benefit['selected_ac_upper_bound']}`",
        f"Certified benefit lower bound: `{benefit['lower_bound']}`",
        f"M certificate width: `{benefit['M_certificate_width']}`",
        "",
        "This post-M validation certificate does not alter or rerun M. It does",
        "not repair strict Luo, integrated Kocuk--Luo, or B2 status.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 benefit certificate")
    registration, registration_sha256 = _load_registration()
    frozen = registration["frozen_inputs"]
    m_record = _load_json(
        ROOT / frozen["final_m_artifact"]["path"],
        frozen["final_m_artifact"]["sha256"],
        frozen["final_m_artifact"]["schema_version"],
    )
    b2_record = _load_json(
        ROOT / frozen["independent_b2_artifact"]["path"],
        frozen["independent_b2_artifact"]["sha256"],
        frozen["independent_b2_artifact"]["schema_version"],
    )
    m_row = _single_benchmark_row(m_record, "M")
    m_ac = _single_audit_row(
        m_record,
        "selected_tap_original_ac_audit",
        "M selected tap",
    )
    zero_ac = _single_audit_row(
        b2_record,
        "zero_tap_original_ac_audit",
        "independent zero tap",
    )
    evidence = registration["frozen_M_evidence"]
    selected_tap = tuple(evidence["selected_tap_vector"])
    zero = tuple(registration["certificate"]["zero_tap_vector"])
    selected_upper = float(evidence["selected_original_ac_upper_bound"])
    m_width = float(evidence["M_certificate_width"])
    if tuple(m_row["tap_vector"]) != selected_tap:
        raise ValueError("frozen M selected tap mismatch")
    if abs(float(m_ac["upper_bound"]) - selected_upper) > 1e-9:
        raise ValueError("frozen selected AC upper bound mismatch")
    if tuple(m_ac["tap_vector"]) != selected_tap:
        raise ValueError("frozen selected AC tap mismatch")
    if tuple(zero_ac["tap_vector"]) != zero:
        raise ValueError("frozen zero AC tap mismatch")
    if abs(float(m_row["upper_bound"]) - float(evidence["M_upper_bound"])) > 1e-9:
        raise ValueError("frozen M upper bound mismatch")
    if abs(float(m_row["lower_bound"]) - float(evidence["M_lower_bound"])) > 1e-9:
        raise ValueError("frozen M lower bound mismatch")
    bundle = build_physical_final_v4_bundle()
    certificate = registration["certificate"]
    ceiling = float(certificate["objective_ceiling"])
    if abs(
        ceiling
        - selected_upper
        - float(certificate["registered_margin"])
    ) > 1e-9:
        raise ValueError("registered objective-ceiling rule mismatch")
    tasks = tuple(
        (
            index,
            scenario,
            zero,
            ceiling,
            float(certificate["time_limit_seconds_per_scenario"]),
            float(certificate["relative_gap_tolerance"]),
            int(certificate["solver_threads_per_worker"]),
        )
        for index, scenario in enumerate(bundle.physical.scenarios.scenarios)
    )
    start = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=int(certificate["parallel_workers"]),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        rows = tuple(pool.map(_solve_zero_ceiling_task, tasks))
    wall_seconds = time.perf_counter() - start
    required_status = str(certificate["required_solver_status"])
    all_infeasible = all(row["status"] == required_status for row in rows)
    worker_failures = sum(row["worker_error"] is not None for row in rows)
    benefit_lower = ceiling - selected_upper if all_infeasible else None
    scientific_checks = {
        "all_scenario_objective_ceiling_infeasibility": all_infeasible,
        "zero_tap_original_ac_feasible": (
            zero_ac["physical_status"] == "PASS"
            and math.isfinite(float(zero_ac["upper_bound"]))
        ),
        "selected_tap_original_ac_feasible": (
            m_ac["physical_status"] == "PASS"
            and math.isfinite(float(m_ac["upper_bound"]))
            and float(m_ac["ac_balance_residual"]) <= 1e-6
            and float(m_ac["max_limit_violation"]) <= 1e-6
        ),
        "far_tap_selection": (
            max(abs(value) for value in selected_tap)
            >= int(
                registration["scientific_acceptance"][
                    "far_tap_minimum_max_abs_index"
                ]
            )
        ),
        "benefit_lower_bound_exceeds_M_certificate_width": (
            benefit_lower is not None and benefit_lower > m_width + 1e-6
        ),
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": float(evidence["direct_tap_cost"]) == 0.0,
    }
    passed = all(scientific_checks.values())
    record = {
        "schema_version": "case30_13tap_original_ac_benefit_certificate_v1",
        "status": (
            "PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE"
            if passed else "PARTIAL_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE"
        ),
        "claim_scope": registration["claim_scope"],
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha256,
        "selected_tap_vector": list(selected_tap),
        "zero_tap_vector": list(zero),
        "scenario_rows": list(rows),
        "certified_benefit": {
            "zero_tap_objective_ceiling": ceiling,
            "selected_ac_upper_bound": selected_upper,
            "lower_bound": benefit_lower,
            "M_certificate_width": m_width,
            "benefit_to_M_width_ratio": (
                benefit_lower / m_width
                if benefit_lower is not None and m_width > 0.0 else None
            ),
            "logic": (
                "each_zero_tap_scenario_optimum_exceeds_the_common_ceiling_"
                "therefore_every_admissible_distribution_has_robust_value_"
                "above_the_ceiling"
            ),
        },
        "scientific_checks": scientific_checks,
        "worker_failures": worker_failures,
        "wall_seconds": wall_seconds,
        "solver_work_seconds": sum(row["runtime_seconds"] for row in rows),
        "claim_boundary": registration["claim_boundary"],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": record["status"],
        "scenario_statuses": [row["status"] for row in rows],
        "benefit_lower_bound": benefit_lower,
        "M_certificate_width": m_width,
        "wall_seconds": wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
