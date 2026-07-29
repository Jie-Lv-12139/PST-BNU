#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pst_decomp.pglib_publication_benchmark import (  # noqa: E402
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import (  # noqa: E402
    run_pglib_robust_ac_audit,
)
from pst_decomp.pst_13tap_physical import (  # noqa: E402
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_robust_v4_provenance_replication_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_robust_v4_provenance_replication_m_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = REGISTRATION.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if payload.get("schema_version") != (
        "case30_13tap_robust_v4_provenance_replication_"
        "preregistration_v1"
    ):
        raise ValueError("case30 robust provenance registration schema drift")
    if payload.get("status") != "PREREGISTERED_BEFORE_SINGLE_M_REPLICATION":
        raise ValueError("case30 robust provenance registration is inactive")
    for source in payload["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case30 robust source drift: {source['path']}")
    return payload, hashlib.sha256(raw).hexdigest()


def _validate_physical(payload, physical) -> None:
    frozen = payload["physical_scope"]
    if physical.registration_sha256 != frozen["base_protocol_sha256"]:
        raise ValueError("case30 robust base protocol drift")
    if physical.study.network.name != frozen["case"]:
        raise ValueError("case30 robust case identity drift")
    if physical.study.network.source_sha256 != frozen["network_sha256"]:
        raise ValueError("case30 robust network hash drift")
    if tuple(device.branch_index for device in physical.study.pst_devices) != (
        0,
        17,
    ):
        raise ValueError("case30 robust PST placement drift")
    if physical.study.selector_layout.block_sizes != (13, 13):
        raise ValueError("case30 robust selector block drift")
    if physical.study.tap_vector_count != frozen["analytical_cartesian_count"]:
        raise ValueError("case30 robust analytical tap count drift")
    if physical.scenarios.fingerprint != frozen["scenario_set_fingerprint"]:
        raise ValueError("case30 robust scenario fingerprint drift")
    if physical.scenarios.nominal_probabilities != tuple(
        frozen["nominal_probabilities"]
    ):
        raise ValueError("case30 robust nominal probabilities drift")
    if physical.study.tap_cost((0, 0)) != 0.0:
        raise ValueError("case30 robust PST cost drift")


def _selected_ac_audit(physical, tap, config, radius):
    return run_pglib_robust_ac_audit(
        physical.scenarios.studies,
        tap_vectors=(tap,),
        scenario_names=physical.scenarios.scenario_names,
        scenario_load_multipliers=(
            physical.scenarios.aggregate_load_multipliers
        ),
        nominal_probabilities=physical.scenarios.nominal_probabilities,
        total_variation_radius=radius,
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(
            config["selected_tap_ac_audit_time_limit_seconds_per_scenario"]
        ),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=1.0,
        physical_tolerance=1e-6,
        parallel_workers=int(config["scenario_parallel_workers"]),
        parallel_backend="spawn_process",
        solver_threads_per_worker=int(config["ac_solver_threads_per_worker"]),
    )


def _physical_ac_pass(audit) -> bool:
    row, = audit.tap_rows
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and row.max_limit_violation <= 1e-6
        and row.ac_balance_residual <= 1e-6
        and len(row.scenario_rows) == 4
        and all(
            scenario.physical_status == "PASS"
            and scenario.max_limit_violation <= 1e-6
            and scenario.ac_balance_residual <= 1e-6
            for scenario in row.scenario_rows
        )
    )


def _render(record, benchmark_report) -> str:
    row = record["benchmark"]["rows"][0]
    checks = record["hard_gate_checks"]
    lines = [
        "# Case30 Robust V4 Provenance Replication",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Branching certificate: `{row['branching_certificate_status']}`",
        f"Original AC physics: `{checks['selected_tap_original_ac']}`",
        f"Combined access: "
        f"`{row['full_oracle_and_reference_distinct_taps']}/169`",
        "",
        "Optional Pareto/reference construction counts remain diagnostic.",
        "The historical M result was not opened by this replication.",
        "",
        benchmark_report,
    ]
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case30 robust provenance replication"
        )
    registration, registration_sha256 = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["physical_scope"]["base_protocol_path"]
    )
    _validate_physical(registration, physical)
    config = registration["algorithm"]
    radius = float(
        registration["physical_scope"]["total_variation_l1_radius"]
    )
    result = run_pglib_publication_benchmark(
        physical.study,
        methods=("M",),
        load_scenario_set=physical.scenarios,
        total_variation_radius=radius,
        require_branching_certificate=bool(
            config["require_branching_certificate"]
        ),
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["comparison_core_budget"]),
        luo_max_wall_seconds=float(config["luo_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name=str(config["ordinary_obbt_solver"]),
        obbt_solver_threads=int(config["ordinary_obbt_threads"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=int(
            config["perspective_anchor_interaction_order"]
        ),
        fractional_reanchor_interaction_order=int(
            config["fractional_reanchor_interaction_order"]
        ),
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=float(
            config["branching_certificate_wall_fraction"]
        ),
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode=str(config["partition_transfer_mode"]),
        use_leaf_parametric_cuts=bool(config["use_leaf_parametric_cuts"]),
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        luo_initial_tap_policy=str(config["initial_tap_policy"]),
        require_nonzero_truth=False,
        run_configuration={
            "replication_preregistration_sha256": registration_sha256,
            "base_physical_preregistration_sha256": (
                physical.registration_sha256
            ),
            "certificate_provenance_commit": registration["rationale"][
                "correction_commit"
            ],
            "m_input_scope": (
                "replication_preregistration_base_protocol_public_case_only"
            ),
            "historical_m_artifact_opened": "false",
            "historical_b2_artifact_opened": "false",
            "exhaustive_truth_opened": "false",
            "cartesian_tap_vectors_materialized": "false",
            "optional_reference_failure_policy": "diagnostic_only",
        },
    )
    row, = result.rows
    selected_ac = _selected_ac_audit(
        physical,
        row.tap_vector,
        config,
        radius,
    )
    gates = registration["hard_gates"]
    checks = {
        "finite_ordered_M_interval": (
            math.isfinite(row.lower_bound)
            and math.isfinite(row.upper_bound)
            and row.lower_bound <= row.upper_bound + 1e-6
        ),
        "M_gap": (
            math.isfinite(row.gap_percent)
            and row.gap_percent
            <= 100.0 * float(gates["M_relative_gap_at_most"]) + 1e-9
        ),
        "strict_luo": row.strict_luo_status == gates["strict_luo_status"],
        "integrated_kocuk_luo": (
            row.integrated_kocuk_luo_status
            == gates["integrated_kocuk_luo_status"]
        ),
        "branching_certificate": (
            row.branching_certificate_status
            == gates["branching_certificate_status"]
            and row.branching_certificate_solved_nodes
            >= int(gates["minimum_branching_certificate_solved_nodes"])
        ),
        "complete_dual_frontier": (
            row.missing_dual_leaves == int(gates["missing_dual_leaves"])
        ),
        "selected_tap_original_ac": _physical_ac_pass(selected_ac),
        "far_tap": (
            bool(row.tap_vector)
            and max(abs(value) for value in row.tap_vector)
            >= int(gates["minimum_far_tap_absolute_index"])
        ),
        "factorized_nonenumeration": (
            row.selector_encoding == "factorized_per_pst_one_hot"
            and row.selector_binary_count == 26
            and not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
            and row.full_oracle_and_reference_tap_fraction
            <= float(gates["maximum_combined_tap_access_fraction"])
        ),
        "scenario_workers": (
            row.scenario_parallel_worker_failure_count
            == int(gates["scenario_worker_failures"])
        ),
        "zero_tap_cost": row.tap_cost == float(gates["direct_tap_cost"]),
    }
    core_pass = all(checks.values())
    record = {
        "schema_version": (
            "case30_13tap_robust_v4_provenance_replication_m_v1"
        ),
        "status": (
            "PASS_CASE30_ROBUST_V4_CORE"
            if core_pass
            else "PARTIAL_CASE30_ROBUST_V4_NOT_COMPLETE"
        ),
        "claim_scope": (
            "FOUR_SCENARIO_TWO_PST_THIRTEEN_POSITION_ROBUST_CORE"
        ),
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha256,
        "base_physical_preregistration_sha256": (
            physical.registration_sha256
        ),
        "information_firewall": registration["information_firewall"],
        "benchmark": result.to_record(),
        "selected_tap_original_ac_audit": selected_ac.to_record(),
        "hard_gate_checks": checks,
        "diagnostic_only": {
            "benchmark_row_status": row.status,
            "termination_reason": row.termination_reason,
            "partition_reference_failures": row.cuts_by_family_dict.get(
                "partition_reference_failure",
                0,
            ),
            "partition_reference_selection_failures": (
                row.cuts_by_family_dict.get(
                    "partition_reference_selection_failure",
                    0,
                )
            ),
            "pareto_rows": row.cuts_by_family_dict.get(
                "partition_pareto_master",
                0,
            ),
            "combined_tap_access_fraction": (
                row.full_oracle_and_reference_tap_fraction
            ),
            "independent_B2": "NOT_RUN_IN_THIS_REPLICATION",
            "fresh_robust_zero_tap_benefit": "NOT_CLAIMED",
        },
        "claim_boundary": registration["claim_boundary"],
        "project_complete": False,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(
        _render(
            record,
            render_pglib_publication_benchmark_report(result),
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "output": str(OUTPUT.relative_to(ROOT)),
                "status": record["status"],
                "tap_vector": list(row.tap_vector),
                "lower_bound": row.lower_bound,
                "upper_bound": row.upper_bound,
                "gap_percent": row.gap_percent,
                "strict_luo_status": row.strict_luo_status,
                "integrated_kocuk_luo_status": (
                    row.integrated_kocuk_luo_status
                ),
                "branching_certificate_status": (
                    row.branching_certificate_status
                ),
                "combined_tap_access_fraction": (
                    row.full_oracle_and_reference_tap_fraction
                ),
            },
            sort_keys=True,
        )
    )
    return 0 if core_pass else 2


if __name__ == "__main__":
    raise SystemExit(main())
