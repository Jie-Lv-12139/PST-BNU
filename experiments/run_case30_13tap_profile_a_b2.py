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
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_b2_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_profile_a_b2_execution_amendment.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_profile_a_b2_v1.json"
)
SOLVER_LOG = OUTPUT.with_suffix(".gurobi.log")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _load_registration() -> tuple[dict, str, dict]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_INDEPENDENT_B2":
        raise ValueError("case30 profile-A B2 protocol is not frozen")
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_EXECUTION":
        raise ValueError("case30 profile-A B2 amendment is not frozen")
    if amendment["base_preregistration_sha256"] != hashlib.sha256(raw).hexdigest():
        raise ValueError("case30 profile-A B2 base protocol drifted")
    if (
        amendment["failed_pre_solve_invocation"]["runner_sha256"]
        != registration["runner"]["sha256"]
    ):
        raise ValueError("case30 profile-A B2 failed runner identity drifted")
    if _sha256(Path(__file__)) != amendment["corrected_runner_sha256"]:
        raise ValueError("case30 profile-A B2 corrected runner drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 profile-A B2 input drifted: {item['path']}"
            )
    source_path = ROOT / registration["scenario_source"]["path"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 profile-A source protocol is not frozen")
    return registration, hashlib.sha256(raw).hexdigest(), source


def _finite(value) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError, OverflowError):
        return False


def _render(record: dict, benchmark_report: str) -> str:
    row = record["benchmark"]["rows"][0]
    return "\n".join((
        "# Case30 Profile-A Independent B2 Comparator",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Original AC residual: `{row['ac_balance_residual']}`",
        f"Cartesian product materialized: `{row['active_path_materialized_tap_vectors']}`",
        "",
        "B2 reads the public case, frozen placement, tap domain, and profile-A",
        "factor only. It does not read the M artifact, tap, bounds, cuts, or",
        "AC state.",
        "",
        benchmark_report,
    ))


def main() -> int:
    if OUTPUT.exists() or SOLVER_LOG.exists():
        raise FileExistsError(
            "refusing to overwrite case30 profile-A B2 artifacts"
        )
    registration, registration_sha, source = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / source["base_physical_protocol"]["path"]
    )
    if (
        physical.scenarios.fingerprint
        != source["scenario"]["source_scenario_set_fingerprint"]
    ):
        raise ValueError("case30 profile-A source scenario set drifted")
    scenario_set = profile_runner._single_scenario_set(physical, source)
    expected = registration["scenario_identity"]
    if scenario_set.fingerprint != expected["scenario_set_fingerprint"]:
        raise ValueError("case30 profile-A B2 scenario fingerprint drifted")
    if (
        scenario_set.scenarios[0].factor_sha256
        != expected["factor_sha256"]
    ):
        raise ValueError("case30 profile-A B2 factor drifted")

    budget = registration["solver_budget"]
    started = time.perf_counter()
    benchmark = run_pglib_publication_benchmark(
        physical.study,
        methods=("B2",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        direct_use_pobbt=True,
        direct_pobbt_time_limit_seconds=float(
            budget["pobbt_time_limit_seconds"]
        ),
        direct_time_limit_seconds=float(
            budget["misocp_time_limit_seconds"]
        ),
        direct_ac_time_limit_seconds=float(
            budget["ac_recovery_time_limit_seconds"]
        ),
        direct_solver_log_path=str(SOLVER_LOG),
        direct_numeric_focus=int(budget["numeric_focus"]),
        direct_relative_gap_tolerance=float(
            budget["relative_gap_tolerance"]
        ),
        comparison_core_budget=int(budget["threads"]),
        require_nonzero_truth=False,
        run_configuration={
            "campaign": "CASE30_PROFILE_A_INDEPENDENT_B2",
            "protocol_sha256": registration_sha,
            "input_scope": "public_case_frozen_factor_and_placement_only",
            "m_artifact_opened": "false",
            "m_tap_bound_cut_or_state_injected": "false",
            "warm_start_used": "false",
            "cartesian_tap_vectors_materialized": "false",
        },
    )
    row, = benchmark.rows
    acceptance = registration["scientific_acceptance"]
    gap_limit_percent = 100.0 * float(
        budget["relative_gap_tolerance"]
    )
    checks = {
        "method_row_pass": row.status == "PASS",
        "finite_ordered_interval": (
            _finite(row.lower_bound)
            and _finite(row.upper_bound)
            and float(row.lower_bound) <= float(row.upper_bound) + 1e-6
        ),
        "gap_at_most_two_percent": (
            _finite(row.gap_percent)
            and float(row.gap_percent) <= gap_limit_percent + 1e-6
        ),
        "selected_tap_original_ac": (
            _finite(row.objective)
            and _finite(row.ac_balance_residual)
            and _finite(row.max_limit_violation)
            and float(row.ac_balance_residual)
            <= float(acceptance["physical_tolerance"])
            and float(row.max_limit_violation)
            <= float(acceptance["physical_tolerance"])
        ),
        "factorized_selector": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count
            == int(acceptance["selector_binary_count"])
        ),
        "cartesian_product_not_materialized": (
            not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.cartesian_tap_vector_count
            == int(acceptance["analytical_cartesian_count"])
        ),
        "zero_direct_tap_cost": row.tap_cost == 0.0,
        "worker_failures_zero": (
            row.scenario_parallel_worker_failure_count == 0
        ),
    }
    passed = all(checks.values())
    record = {
        "schema_version": "case30_13tap_profile_a_b2_v1",
        "status": (
            "PASS_CASE30_PROFILE_A_INDEPENDENT_B2"
            if passed else "PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2"
        ),
        "claim_scope": "SAME_FACTOR_INDEPENDENT_B2_COMPARATOR_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "information_firewall": registration["information_firewall"],
        "scenario_identity": expected,
        "benchmark": benchmark.to_record(),
        "scientific_checks": checks,
        "diagnostics": {
            "far_tap": (
                bool(row.tap_vector)
                and max(abs(value) for value in row.tap_vector) >= 4
            ),
            "perspective_obbt_solver_failures": row.cuts_by_family_dict.get(
                "perspective_obbt_solver_failure", 0
            ),
            "solver_log_path": str(SOLVER_LOG.relative_to(ROOT)),
            "solver_log_sha256": (
                _sha256(SOLVER_LOG) if SOLVER_LOG.exists() else None
            ),
        },
        "wall_seconds": time.perf_counter() - started,
        "case_closed": False,
        "project_complete": False,
    }
    _atomic_write(OUTPUT, record)
    OUTPUT.with_suffix(".md").write_text(
        _render(
            record,
            render_pglib_publication_benchmark_report(benchmark),
        ),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": record["status"],
        "tap_vector": list(row.tap_vector),
        "lower_bound": row.lower_bound,
        "upper_bound": row.upper_bound,
        "gap_percent": row.gap_percent,
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
