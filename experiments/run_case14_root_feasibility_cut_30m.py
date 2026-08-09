#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import json
import math
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import run_pglib_robust_ac_audit


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_root_feasibility_cut_30m_preregistration_v1.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_root_feasibility_cut_30m_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _finite_delta(left, right):
    return (
        float(left) - float(right)
        if math.isfinite(float(left)) and math.isfinite(float(right))
        else None
    )


def _finite_or_none(value):
    return float(value) if math.isfinite(float(value)) else None


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_json_safe(item) for item in value)
    return value


def _load_inputs():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_30M_ROOT_FEASIBILITY_RUN":
        raise ValueError("root-feasibility preregistration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    scenario_spec = registration["frozen_scenario"]
    scenario = json.loads(
        (ROOT / scenario_spec["path"]).read_text(encoding="utf-8")
    )
    branches = tuple(int(value) for value in registration["pst"]["branch_indices"])
    study = build_case14_study(branches)
    if (
        study.network.source_sha256 != registration["network"]["sha256"]
        or non_load_case_fingerprint(study.network)
        != registration["network"]["non_load_fingerprint"]
        or study.selector_layout.block_sizes != (13, 13, 13, 13)
        or study.tap_vector_count != 28561
        or study.tap_cost((0, 0, 0, 0)) != 0.0
        or any(
            device.branch_index not in frozenset(case14_cycle_branches())
            for device in study.pst_devices
        )
    ):
        raise ValueError("case14 4x13 physical identity drifted")

    generator_configuration = {
        "source_factor_sha256": scenario["factor_sha256"],
        "seed": int(scenario["generator"]["seed"]),
        "relative_log_sigma": float(
            scenario["generator"]["relative_log_sigma"]
        ),
        "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
        "non_load_network_data": "unchanged",
    }
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="INTEGRATION",
        scenario_names=(scenario["scenario_name"],),
        bus_load_multiplier_rows=(scenario["bus_load_multipliers"],),
        nominal_probabilities=(1.0,),
        generator_name="case14_zero_infeasible_restoration_formal_v1",
        generator_configuration=generator_configuration,
    )
    if scenario_set.fingerprint != scenario_spec["scenario_set_fingerprint"]:
        raise ValueError("frozen case14 scenario fingerprint drifted")
    return registration, study, scenario_set


def _selector_coverage_audit(study, cuts, selected_tap, reference_tap):
    layout = study.selector_layout
    index_by_tap = tuple(
        {tap: block.start + local for local, tap in enumerate(values)}
        for block, values in zip(
            (
                layout.block_slice(index)
                for index in range(len(layout.block_sizes))
            ),
            layout.tap_values_by_device,
        )
    )
    cut_counts = [0 for _ in cuts]
    union_count = 0
    for tap in itertools.product(*layout.tap_values_by_device):
        indices = tuple(
            index_by_tap[device][value]
            for device, value in enumerate(tap)
        )
        excluded = False
        for cut_index, cut in enumerate(cuts):
            value = cut.constant + sum(
                cut.coefficients[index] for index in indices
            )
            if value > 1e-7:
                cut_counts[cut_index] += 1
                excluded = True
        union_count += int(excluded)

    def max_violation(tap):
        if tap is None:
            return None
        y = layout.encode(tap)
        return max((cut.value(y) for cut in cuts), default=0.0)

    anchor_margins = tuple(
        cut.value(layout.encode(cut.selected_tap_vector)) for cut in cuts
    )
    return {
        "audit_scope": (
            "post_run_selector_geometry_only_never_passed_to_master_or_ac_oracle"
        ),
        "cartesian_selector_vectors_checked": study.tap_vector_count,
        "individual_excluded_counts": cut_counts,
        "union_excluded_count": union_count,
        "union_excluded_fraction": union_count / study.tap_vector_count,
        "multi_tap_cut_count": sum(value > 1 for value in cut_counts),
        "max_single_cut_excluded_count": max(cut_counts, default=0),
        "median_single_cut_excluded_count": (
            statistics.median(cut_counts) if cut_counts else 0.0
        ),
        "min_recomputed_anchor_margin": min(anchor_margins, default=None),
        "selected_tap_max_cut_value": max_violation(selected_tap),
        "prior_ac_feasible_tap_max_cut_value": max_violation(reference_tap),
    }


def _run_selected_ac_audit(scenario_set, tap, config):
    if not tap:
        return None
    return run_pglib_robust_ac_audit(
        scenario_set.studies,
        tap_vectors=(tap,),
        scenario_names=scenario_set.scenario_names,
        scenario_load_multipliers=scenario_set.aggregate_load_multipliers,
        nominal_probabilities=scenario_set.nominal_probabilities,
        total_variation_radius=0.0,
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(
            config["selected_ac_time_limit_seconds"]
        ),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=1,
        parallel_backend="sequential",
        solver_threads_per_worker=int(config["core_budget"]),
    )


def _selected_ac_pass(audit, tolerance):
    if audit is None or len(audit.tap_rows) != 1:
        return False
    row = audit.tap_rows[0]
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and math.isfinite(row.lower_bound)
        and math.isfinite(row.upper_bound)
        and row.gap_percent <= 100.0 * tolerance * 1.01 + 1e-9
        and all(
            scenario.physical_status == "PASS"
            for scenario in row.scenario_rows
        )
    )


def _reference_summary(reference):
    row = reference["benchmark"]["rows"][0]
    return {
        "artifact_path": (
            "results/experiments/"
            "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json"
        ),
        "tap_vector": row["tap_vector"],
        "lower_bound": row["lower_bound"],
        "upper_bound": row["upper_bound"],
        "gap_percent": row["gap_percent"],
        "wall_seconds": row["wall_seconds"],
        "master_iterations": row["master_iterations"],
        "unique_tap_vectors_evaluated": row[
            "unique_tap_vectors_evaluated"
        ],
        "feasibility_no_good_cut_count": row["cuts_by_family"].get(
            "feasibility_no_good",
            0,
        ),
        "comparison_scope": (
            "historical_5424s_reference_not_an_equal_time_speed_comparison"
        ),
    }


def _environment():
    def git(*args):
        return subprocess.run(
            ("git", *args),
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    return {
        "python": sys.version,
        "platform": platform.platform(),
        "git_branch": git("branch", "--show-current"),
        "git_commit": git("rev-parse", "HEAD"),
        "tracked_worktree_dirty_before_output": bool(
            git("status", "--short", "--untracked-files=no")
        ),
    }


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    effect = record["root_feasibility_effect"]
    checks = record["checks"]
    return "\n".join((
        "# Case14 4x13 Root Feasibility Cut Probe",
        "",
        f"Status: `{record['status']}`",
        f"Tap: `{tuple(row['tap_vector'])}`",
        f"Interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"Gap: `{row['gap_percent']}%`",
        f"Main-loop wall budget: `{record['configuration']['main_wall_seconds']} s`",
        f"Root attempts / accepted / no-good fallback: "
        f"`{effect['attempted']} / {effect['accepted']} / "
        f"{effect['fallback_no_goods']}`",
        f"Post-run union selector vectors excluded: "
        f"`{effect['selector_coverage']['union_excluded_count']}`",
        f"Largest one-cut selector coverage: "
        f"`{effect['selector_coverage']['max_single_cut_excluded_count']}`",
        f"Independent original AC: `{checks['selected_tap_original_ac']}`",
        "",
        "The selector-coverage audit is post-run geometry only. Its Cartesian",
        "vectors and the historical reference tap were never passed to the",
        "Luo master, fixed-tap oracle, or cut generator.",
        "",
        "The historical 5424-second row is reported only as a non-equal-time",
        "reference; no speedup claim is made from that comparison.",
        "",
        benchmark_report,
    ))


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite root-feasibility artifact")
    registration, study, scenario_set = _load_inputs()
    config = registration["configuration"]
    evidence_mode = registration.get("evidence_mode", "FORMAL_EFFECT")
    root_feasibility_cut_enabled = config.get(
        "use_root_perspective_feasibility_cuts",
        True,
    )
    if not isinstance(root_feasibility_cut_enabled, bool):
        raise ValueError(
            "use_root_perspective_feasibility_cuts must be a boolean"
        )
    started_at = _utc_now()
    total_start = time.perf_counter()
    benchmark = run_pglib_publication_benchmark(
        study,
        methods=("M",),
        load_scenario_set=scenario_set,
        total_variation_radius=0.0,
        require_branching_certificate=False,
        max_spatial_nodes=int(config["max_spatial_nodes"]),
        comparison_core_budget=int(config["core_budget"]),
        luo_max_wall_seconds=float(config["main_wall_seconds"]),
        luo_relative_gap_tolerance=float(config["relative_gap_tolerance"]),
        oracle_ac_time_limit_seconds=float(
            config["oracle_ac_time_limit_seconds"]
        ),
        obbt_solver_name="GUROBI_NATIVE",
        obbt_solver_threads=int(config["core_budget"]),
        perspective_obbt_wall_fraction=float(
            config["perspective_obbt_wall_fraction"]
        ),
        perspective_anchor_interaction_order=1,
        fractional_reanchor_interaction_order=1,
        spatial_continuation_wall_fraction=float(
            config["spatial_continuation_wall_fraction"]
        ),
        branching_certificate_wall_fraction=0.0,
        partition_reference_max_rounds=int(
            config["partition_reference_max_rounds"]
        ),
        partition_transfer_mode="full",
        use_root_perspective_feasibility_cuts=(
            root_feasibility_cut_enabled
        ),
        root_feasibility_cut_max_wall_seconds=float(
            config["root_feasibility_cut_max_wall_seconds"]
        ),
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1e6,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": registration.get(
                "claim_scope",
                "ROOT_FEASIBILITY_CUT_30M_EFFECT_PROBE",
            ),
            "root_feasibility_cut_enabled": str(
                root_feasibility_cut_enabled
            ).lower(),
            "root_feasibility_cut_max_wall_seconds": float(
                config["root_feasibility_cut_max_wall_seconds"]
            ),
            "historical_reference_is_equal_time": "false",
            "post_run_cartesian_selector_audit_enters_master": "false",
            "preregistration_sha256": _sha256(PREREGISTRATION),
        },
    )
    main_finished_wall = time.perf_counter() - total_start
    row, = benchmark.rows
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    checkpoint = OUTPUT.parent / f"{OUTPUT.stem}_benchmark_checkpoint.json"
    checkpoint.write_text(
        json.dumps(
            _json_safe({
                "status": "BENCHMARK_COMPLETE_POST_RUN_AUDITS_PENDING",
                "recorded_at_utc": _utc_now(),
                "main_and_preprocessing_wall_seconds": main_finished_wall,
                "benchmark": benchmark.to_record(),
            }),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )

    reference_path = ROOT / registration["historical_reference"]["path"]
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    reference_summary = _reference_summary(reference)
    reference_tap = tuple(reference_summary["tap_vector"])
    selected_tap = tuple(row.tap_vector) if row.tap_vector else None
    coverage = _selector_coverage_audit(
        study,
        row.root_feasibility_cut_records,
        selected_tap,
        reference_tap,
    )
    ac_audit = _run_selected_ac_audit(
        scenario_set,
        selected_tap,
        config,
    )

    cuts = tuple(row.root_feasibility_cut_records)
    certificate_rows_pass = all(
        cut.anchor_margin > 1e-7
        and (
            cut.dual_objective_gap <= 1e-4
            or cut.dual_relative_gap <= 1e-6
        )
        for cut in cuts
    )
    checks = {
        "real_4x13_model_and_solver_invocation": (
            row.cartesian_tap_vector_count == 28561
            and row.selector_binary_count == 52
            and row.wall_seconds > 0.0
            and bool(row.termination_reason)
        ),
        "real_4x13_solver_run": (
            row.cartesian_tap_vector_count == 28561
            and row.selector_binary_count == 52
            and (
                row.wall_seconds >= 0.95 * float(config["main_wall_seconds"])
                or row.termination_reason == "gap_tolerance"
            )
        ),
        "root_feasibility_feature_enabled": row.root_feasibility_cut_enabled,
        "at_least_one_root_cut_accepted": row.root_feasibility_cuts > 0,
        "accepted_certificates_pass": certificate_rows_pass,
        "accepted_cuts_exclude_their_anchors": (
            coverage["min_recomputed_anchor_margin"] is not None
            and coverage["min_recomputed_anchor_margin"] > 1e-7
        ),
        "at_least_one_cut_stronger_than_no_good": (
            coverage["max_single_cut_excluded_count"] > 1
        ),
        "selected_tap_satisfies_all_root_cuts": (
            coverage["selected_tap_max_cut_value"] is not None
            and coverage["selected_tap_max_cut_value"] <= 1e-7
        ),
        "prior_ac_feasible_tap_satisfies_all_root_cuts": (
            coverage["prior_ac_feasible_tap_max_cut_value"] <= 1e-7
        ),
        "selected_tap_original_ac": _selected_ac_pass(
            ac_audit,
            float(config["relative_gap_tolerance"]),
        ),
        "no_cartesian_selector_vectors_entered_active_path": (
            not row.active_path_materialized_tap_vectors
            and not row.active_path_uses_exhaustive_truth
        ),
    }
    material = (
        checks["at_least_one_root_cut_accepted"]
        and checks["accepted_certificates_pass"]
        and checks["at_least_one_cut_stronger_than_no_good"]
    )
    if evidence_mode == "PIPELINE_SMOKE_NOT_EVIDENCE":
        status = (
            "PASS_PIPELINE_SMOKE_NOT_EVIDENCE"
            if checks["real_4x13_model_and_solver_invocation"]
            and checks["root_feasibility_feature_enabled"]
            and ac_audit is not None
            and checks["no_cartesian_selector_vectors_entered_active_path"]
            else "PARTIAL_PIPELINE_SMOKE_NOT_EVIDENCE"
        )
    elif evidence_mode == "EXPLORATORY_CAP_DIAGNOSTIC_NOT_FORMAL_EFFECT":
        status = (
            "PASS_EXPLORATORY_ROOT_CUT_ACCEPTED_NOT_FORMAL_EFFECT"
            if checks["real_4x13_solver_run"]
            and checks["root_feasibility_feature_enabled"]
            and checks["at_least_one_root_cut_accepted"]
            and checks["accepted_certificates_pass"]
            and checks["accepted_cuts_exclude_their_anchors"]
            and checks["selected_tap_original_ac"]
            and checks["no_cartesian_selector_vectors_entered_active_path"]
            else "PARTIAL_EXPLORATORY_ROOT_CUT_CAP_DIAGNOSTIC"
        )
    elif evidence_mode == "EQUAL_TIME_NO_ROOT_BASELINE":
        status = (
            "PASS_EQUAL_TIME_NO_ROOT_BASELINE"
            if checks["real_4x13_solver_run"]
            and not checks["root_feasibility_feature_enabled"]
            and checks["selected_tap_original_ac"]
            and checks["no_cartesian_selector_vectors_entered_active_path"]
            else "PARTIAL_EQUAL_TIME_NO_ROOT_BASELINE"
        )
    else:
        status = (
            "COMPLETE_MATERIAL_ROOT_FEASIBILITY_CUT_EFFECT"
            if material and all(checks.values())
            else "PARTIAL_ROOT_FEASIBILITY_CUT_EFFECT"
        )
    effect = {
        "attempted": row.root_feasibility_cut_attempts,
        "accepted": row.root_feasibility_cuts,
        "fallback_no_goods": row.root_feasibility_cut_fallback_no_goods,
        "acceptance_rate": (
            row.root_feasibility_cuts / row.root_feasibility_cut_attempts
            if row.root_feasibility_cut_attempts else 0.0
        ),
        "solver_failures": row.root_feasibility_cut_solver_failures,
        "certificate_failures": row.root_feasibility_cut_certificate_failures,
        "time_limits": row.root_feasibility_cut_time_limits,
        "work_seconds": row.root_feasibility_cut_work_seconds,
        "configured_max_wall_seconds": (
            row.root_feasibility_cut_max_wall_seconds
        ),
        "max_dual_objective_gap": (
            row.root_feasibility_cut_max_dual_objective_gap
        ),
        "max_dual_relative_gap": (
            row.root_feasibility_cut_max_dual_relative_gap
        ),
        "min_anchor_margin": row.root_feasibility_cut_min_anchor_margin,
        "failure_reasons": list(row.root_feasibility_cut_failure_reasons),
        "attempt_records": list(
            row.root_feasibility_cut_attempt_records
        ),
        "selector_coverage": coverage,
    }
    record = {
        "schema_version": registration.get(
            "output_schema_version",
            "case14_root_feasibility_cut_30m_v1",
        ),
        "evidence_mode": evidence_mode,
        "status": status,
        "started_at_utc": started_at,
        "finished_at_utc": _utc_now(),
        "main_and_preprocessing_wall_seconds": main_finished_wall,
        "total_wall_seconds_including_independent_ac": (
            time.perf_counter() - total_start
        ),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "configuration": config,
        "environment": _environment(),
        "benchmark": benchmark.to_record(),
        "root_feasibility_effect": effect,
        "independent_original_ac": (
            None if ac_audit is None else ac_audit.to_record()
        ),
        "historical_reference": reference_summary,
        "non_equal_time_deltas": {
            "lower_bound": _finite_delta(
                row.lower_bound,
                reference_summary["lower_bound"],
            ),
            "gap_percentage_points": _finite_delta(
                row.gap_percent,
                reference_summary["gap_percent"],
            ),
            "warning": (
                "diagnostic_only_new_1800s_vs_historical_5424s_no_speed_claim"
            ),
        },
        "checks": checks,
        "conclusion": (
            "SMOKE_NOT_EVIDENCE: the end-to-end artifact pipeline completed; "
            "no algorithm-effect claim is authorized."
            if evidence_mode == "PIPELINE_SMOKE_NOT_EVIDENCE"
            else "EXPLORATORY_NOT_FORMAL_EFFECT: this post-failure budget "
            "diagnostic tests whether the previous five-second root-cut cap "
            "was binding; it does not authorize an algorithm superiority claim."
            if evidence_mode == "EXPLORATORY_CAP_DIAGNOSTIC_NOT_FORMAL_EFFECT"
            else "CONTROL_BASELINE: root-feasibility cuts were disabled under "
            "the preregistered comparison budget; this row is evidence only "
            "when interpreted with its matched enabled run."
            if evidence_mode == "EQUAL_TIME_NO_ROOT_BASELINE"
            else "The certified root-feasibility cut materially dominates "
            "exact no-good exclusion on this run."
            if material
            else "PARTIAL: the run did not demonstrate a material certified "
            "root-feasibility-cut advantage over exact no-good exclusion."
        ),
    }
    safe_record = _json_safe(record)
    OUTPUT.write_text(
        json.dumps(safe_record, indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    report.write_text(
        _render(record, render_pglib_publication_benchmark_report(benchmark)),
        encoding="utf-8",
    )
    print(json.dumps(_json_safe({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": status,
        "tap_vector": list(row.tap_vector),
        "lower_bound": _finite_or_none(row.lower_bound),
        "upper_bound": _finite_or_none(row.upper_bound),
        "gap_percent": _finite_or_none(row.gap_percent),
        "root_attempted": row.root_feasibility_cut_attempts,
        "root_accepted": row.root_feasibility_cuts,
        "root_fallback_no_goods": row.root_feasibility_cut_fallback_no_goods,
        "union_excluded_count": coverage["union_excluded_count"],
        "checks": checks,
    }), indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
