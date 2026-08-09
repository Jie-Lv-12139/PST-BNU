#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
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
    / "case14_root_conflict_pipeline_smoke_v1_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_root_conflict_pipeline_smoke_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    if registration["status"] != "FROZEN_BEFORE_PIPELINE_SMOKE":
        raise ValueError("root-conflict smoke preregistration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    scenario_spec = registration["frozen_scenario"]
    scenario_path = ROOT / scenario_spec["path"]
    if _sha256(scenario_path) != scenario_spec["sha256"]:
        raise ValueError("frozen scenario drifted")
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    branches = tuple(registration["pst"]["branch_indices"])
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
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="INTEGRATION",
        scenario_names=(scenario["scenario_name"],),
        bus_load_multiplier_rows=(scenario["bus_load_multipliers"],),
        nominal_probabilities=(1.0,),
        generator_name="case14_zero_infeasible_restoration_formal_v1",
        generator_configuration={
            "source_factor_sha256": scenario["factor_sha256"],
            "seed": int(scenario["generator"]["seed"]),
            "relative_log_sigma": float(
                scenario["generator"]["relative_log_sigma"]
            ),
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "non_load_network_data": "unchanged",
        },
    )
    if scenario_set.fingerprint != scenario_spec["scenario_set_fingerprint"]:
        raise ValueError("frozen scenario fingerprint drifted")
    return registration, study, scenario_set


def _selector_coverage(study, cuts):
    counts = []
    union = 0
    for _ in cuts:
        counts.append(0)
    for tap in study.iter_tap_vectors():
        y = study.selector_layout.encode(tap)
        excluded = False
        for index, cut in enumerate(cuts):
            if cut.value(y) > 1e-9:
                counts[index] += 1
                excluded = True
        union += int(excluded)
    return {
        "scope": "post_run_geometry_only_never_passed_to_master_or_oracle",
        "cartesian_vectors_checked_post_run": study.tap_vector_count,
        "individual_excluded_counts": counts,
        "union_excluded_count": union,
        "max_single_cut_excluded_count": max(counts, default=0),
        "audit_status": (
            "PASS"
            if counts
            and all(count > 1 for count in counts)
            and union >= max(counts)
            else "NOT_APPLICABLE_OR_FAIL"
        ),
    }


def _independent_ac_audit(scenario_set, tap, config):
    if tap is None:
        return None
    return run_pglib_robust_ac_audit(
        scenario_set.studies,
        tap_vectors=(tap,),
        scenario_names=scenario_set.scenario_names,
        scenario_load_multipliers=scenario_set.aggregate_load_multipliers,
        nominal_probabilities=scenario_set.nominal_probabilities,
        total_variation_radius=0.0,
        audit_kind="BASELINE",
        ac_time_limit_seconds=float(config["selected_ac_time_limit_seconds"]),
        budget_policy="PER_TAP_SCENARIO",
        global_gap_tolerance=float(config["relative_gap_tolerance"]),
        physical_tolerance=1e-6,
        parallel_workers=1,
        parallel_backend="sequential",
        solver_threads_per_worker=int(config["core_budget"]),
    )


def _ac_pass(audit):
    if audit is None or len(audit.tap_rows) != 1:
        return False
    row = audit.tap_rows[0]
    return (
        row.solver_status == "COMPLETE"
        and row.physical_status == "PASS"
        and all(
            scenario.physical_status == "PASS"
            for scenario in row.scenario_rows
        )
    )


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    effect = record["root_conflict_effect"]
    checks = record["checks"]
    return "\n".join((
        "# Case14 4x13 Root-Conflict Pipeline Smoke",
        "",
        f"Status: `{record['status']}`",
        f"M tap / objective: `{tuple(row['tap_vector'])}` / `{row['objective']}`",
        f"M interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"M gap: `{row['gap_percent']}%`",
        f"Conflict attempts / accepted / fallback: "
        f"`{effect['attempted']} / {effect['accepted']} / "
        f"{effect['fallback_no_goods']}`",
        f"Certified completions / excluded selectors: "
        f"`{effect['certified_completions']} / "
        f"{effect['excluded_pure_selectors']}`",
        f"Largest exact one-cut coverage: "
        f"`{effect['selector_coverage']['max_single_cut_excluded_count']}`",
        f"Independent original AC: `{checks['independent_original_ac']}`",
        "",
        "This is an integration smoke, not an equal-time effect comparison.",
        "No speed, gap, or economic-superiority claim is made from this row.",
        "",
        benchmark_report,
    )) + "\n"


def main() -> int:
    report_path = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report_path.exists():
        raise FileExistsError("refusing to overwrite root-conflict smoke")
    registration, study, scenario_set = _load_inputs()
    config = registration["configuration"]
    started = time.perf_counter()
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
        use_root_perspective_feasibility_cuts=False,
        use_root_conflict_cuts=True,
        root_conflict_completion_max_wall_seconds=float(
            config["root_conflict_completion_max_wall_seconds"]
        ),
        root_conflict_total_max_wall_seconds=float(
            config["root_conflict_total_max_wall_seconds"]
        ),
        root_conflict_dropped_device_indices=tuple(
            config["root_conflict_dropped_device_indices"]
        ),
        root_conflict_min_certified_completions=int(
            config["root_conflict_min_certified_completions"]
        ),
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1e6,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": "ROOT_CONFLICT_PIPELINE_SMOKE_ONLY",
            "post_run_cartesian_selector_audit_enters_master": "false",
            "preregistration_sha256": _sha256(PREREGISTRATION),
        },
    )
    row, = benchmark.rows
    selector_coverage = _selector_coverage(study, row.root_conflict_cut_records)
    ac_audit = _independent_ac_audit(
        scenario_set,
        tuple(row.tap_vector) if row.tap_vector else None,
        config,
    )
    ac_pass = _ac_pass(ac_audit)
    pipeline_pass = (
        row.root_conflict_cut_attempts >= 1
        and row.root_conflict_cuts >= 1
        and row.root_conflict_excluded_pure_selectors >= 2
        and selector_coverage["audit_status"] == "PASS"
        and ac_pass
    )
    status = (
        "PASS_ROOT_CONFLICT_PIPELINE_SMOKE"
        if pipeline_pass
        else "PARTIAL_ROOT_CONFLICT_PIPELINE_SMOKE"
    )
    record = {
        "schema_version": registration["output_schema_version"],
        "status": status,
        "role": registration["role"],
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "configuration": config,
        "wall_seconds": time.perf_counter() - started,
        "benchmark": benchmark.to_record(),
        "root_conflict_effect": {
            "attempted": row.root_conflict_cut_attempts,
            "accepted": row.root_conflict_cuts,
            "fallback_no_goods": row.root_conflict_cut_fallback_no_goods,
            "work_seconds": row.root_conflict_cut_work_seconds,
            "certified_completions": row.root_conflict_certified_completions,
            "excluded_pure_selectors": (
                row.root_conflict_excluded_pure_selectors
            ),
            "attempt_records": row.root_conflict_cut_attempt_records,
            "cut_records": row.root_conflict_cut_records,
            "selector_coverage": selector_coverage,
        },
        "independent_original_ac": (
            ac_audit.to_record() if ac_audit is not None else None
        ),
        "checks": {
            "conflict_component_reached": row.root_conflict_cut_attempts >= 1,
            "conflict_cut_entered_master": row.root_conflict_cuts >= 1,
            "strictly_stronger_than_no_good": (
                row.root_conflict_excluded_pure_selectors >= 2
            ),
            "selector_geometry": selector_coverage["audit_status"],
            "independent_original_ac": "PASS" if ac_pass else "PARTIAL",
            "full_cartesian_truth_entered_active_path": False,
        },
        "material_passport": {
            "data_sources": [
                registration["network"]["path"],
                registration["frozen_scenario"]["path"],
            ],
            "transformations": [
                "standard zero-tap-then-master Luo trajectory",
                "strict fixed-tap root completion certificates",
                "certified-subset selector conflict",
                "independent original-AC re-optimization",
                "post-run selector geometry audit",
            ],
            "solver_backed": True,
            "manual_edits_to_results": False,
            "paper_effect_claim_ready": False,
        },
        "conclusion": (
            "The solver-backed conflict component entered the real Luo master, "
            "excluded multiple certified pure selector vectors, and the final "
            "tap passed an independent original-AC audit. A matched formal run "
            "is still required for effect claims."
            if pipeline_pass
            else "PARTIAL: at least one required integration component did not "
            "complete, so no root-conflict effectiveness claim is made."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(_json_safe(record), indent=2) + "\n",
        encoding="utf-8",
    )
    report_path.write_text(
        _render(record, render_pglib_publication_benchmark_report(benchmark)),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "tap": list(row.tap_vector),
        "attempted": row.root_conflict_cut_attempts,
        "accepted": row.root_conflict_cuts,
        "excluded": row.root_conflict_excluded_pure_selectors,
        "ac": "PASS" if ac_pass else "PARTIAL",
        "output": str(OUTPUT),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
