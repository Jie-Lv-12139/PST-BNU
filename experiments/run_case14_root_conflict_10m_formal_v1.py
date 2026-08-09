#!/usr/bin/env python3
from __future__ import annotations

import itertools
import json
import math
import time

try:
    from experiments import run_case14_root_conflict_pipeline_smoke_v1 as base
except ImportError:
    import run_case14_root_conflict_pipeline_smoke_v1 as base


base.PREREGISTRATION = (
    base.ROOT
    / "experiments"
    / "case14_root_conflict_10m_formal_v1_preregistration.json"
)
OUTPUT = (
    base.ROOT
    / "results"
    / "experiments"
    / "case14_root_conflict_10m_formal_v1.json"
)


def _selector_coverage(study, cut_records):
    counts = [0 for _ in cut_records]
    union = 0
    for tap in itertools.product(*study.selector_layout.tap_values_by_device):
        selected = study.selector_layout.selected_indices(tap)
        excluded = False
        for index, cut in enumerate(cut_records):
            value = float(cut["constant"]) + sum(
                float(cut["coefficients"][selector_index])
                for selector_index in selected
            )
            if value > 1e-9:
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
            and all(
                count == int(cut["excluded_pure_selector_count"])
                for count, cut in zip(counts, cut_records)
            )
            else "NOT_APPLICABLE_OR_FAIL"
        ),
    }


def _family(row, name):
    return int((row.get("cuts_by_family") or {}).get(name, 0))


def _delta(left, right):
    if left is None or right is None:
        return None
    left_value = float(left)
    right_value = float(right)
    if not math.isfinite(left_value) or not math.isfinite(right_value):
        return None
    return left_value - right_value


def _render(record, benchmark_report):
    row = record["benchmark"]["rows"][0]
    control = record["matched_control"]
    comparison = record["comparison"]
    return "\n".join((
        "# Case14 4x13 Root-Conflict 600-Second Formal Comparison",
        "",
        f"Status: `{record['status']}`",
        f"Conflict tap / AC objective: `{tuple(row['tap_vector'])}` / "
        f"`{row['objective']}`",
        f"Conflict LB / gap: `{row['lower_bound']}` / `{row['gap_percent']}%`",
        f"Control tap / AC objective: `{tuple(control['tap_vector'])}` / "
        f"`{control['objective']}`",
        f"Control LB / gap: `{control['lower_bound']}` / "
        f"`{control['gap_percent']}%`",
        f"Conflict-minus-control LB / gap: "
        f"`{comparison['lower_bound_delta']}` / "
        f"`{comparison['gap_delta_percentage_points']} pp`",
        f"Conflict attempts / cuts / exact excluded selectors: "
        f"`{row['root_conflict_cut_attempts']} / "
        f"{row['root_conflict_cuts']} / "
        f"{row['root_conflict_excluded_pure_selectors']}`",
        f"Independent original AC: "
        f"`{record['checks']['independent_original_ac']}`",
        "",
        record["paper_usable_conclusion"],
        "",
        benchmark_report,
    )) + "\n"


def main() -> int:
    report_path = OUTPUT.with_suffix(".md")
    checkpoint_path = OUTPUT.with_name(f"{OUTPUT.stem}_benchmark_checkpoint.json")
    if OUTPUT.exists() or report_path.exists() or checkpoint_path.exists():
        raise FileExistsError("refusing to overwrite formal root-conflict artifact")
    registration, study, scenario_set = base._load_inputs()
    config = registration["configuration"]
    control_spec = registration["matched_control"]
    control_path = base.ROOT / control_spec["path"]
    if base._sha256(control_path) != control_spec["sha256"]:
        raise ValueError("matched control drifted")
    control_artifact = json.loads(control_path.read_text(encoding="utf-8"))
    control_row = control_artifact["benchmark"]["rows"][0]

    started = time.perf_counter()
    benchmark = base.run_pglib_publication_benchmark(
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
        root_conflict_target_certified_completions=int(
            config["root_conflict_target_certified_completions"]
        ),
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=float(
            config["leaf_parametric_wall_fraction"]
        ),
        leaf_artificial_penalty=1e6,
        luo_initial_tap_policy="zero_tap_then_master",
        require_nonzero_truth=False,
        run_configuration={
            "claim_scope": "ROOT_CONFLICT_10M_FORMAL_EFFECT",
            "matched_control_path": control_spec["path"],
            "post_run_cartesian_selector_audit_enters_master": "false",
            "preregistration_sha256": base._sha256(base.PREREGISTRATION),
        },
    )
    benchmark_record = benchmark.to_record()
    checkpoint_path.write_text(
        json.dumps({
            "status": "BENCHMARK_COMPLETE_POST_RUN_AUDITS_PENDING",
            "benchmark": benchmark_record,
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    row_record, = benchmark_record["rows"]
    raw_row, = benchmark.rows
    cut_records = tuple(row_record["root_conflict_cut_records"])
    coverage = _selector_coverage(study, cut_records)
    selected_tap = tuple(raw_row.tap_vector) if raw_row.tap_vector else None
    ac_audit = base._independent_ac_audit(
        scenario_set,
        selected_tap,
        config,
    )
    ac_pass = base._ac_pass(ac_audit)

    comparison = {
        "convention": "root_conflict_minus_matched_no_conflict_control",
        "main_wall_seconds_both": 600.0,
        "objective_delta": _delta(
            row_record["objective"],
            control_row["objective"],
        ),
        "lower_bound_delta": _delta(
            row_record["lower_bound"],
            control_row["lower_bound"],
        ),
        "gap_delta_percentage_points": _delta(
            row_record["gap_percent"],
            control_row["gap_percent"],
        ),
        "wall_seconds_delta": _delta(
            row_record["wall_seconds"],
            control_row["wall_seconds"],
        ),
        "master_iteration_delta": (
            int(row_record["master_iterations"])
            - int(control_row["master_iterations"])
        ),
        "unique_tap_vector_delta": (
            int(row_record["unique_tap_vectors_evaluated"])
            - int(control_row["unique_tap_vectors_evaluated"])
        ),
        "no_good_count_conflict": _family(
            row_record,
            "feasibility_no_good",
        ),
        "no_good_count_control": _family(
            control_row,
            "feasibility_no_good",
        ),
    }
    complete = (
        selected_tap is not None
        and raw_row.root_conflict_cut_attempts >= 1
        and raw_row.root_conflict_cuts >= 1
        and raw_row.root_conflict_excluded_pure_selectors >= 2
        and coverage["audit_status"] == "PASS"
        and ac_pass
        and bool(control_artifact["checks"]["selected_tap_original_ac"])
    )
    status = (
        "COMPLETE_ROOT_CONFLICT_10M_COMPARISON"
        if complete
        else "PARTIAL_ROOT_CONFLICT_10M_COMPARISON"
    )
    gap_delta = comparison["gap_delta_percentage_points"]
    lower_delta = comparison["lower_bound_delta"]
    material_bound_improvement = (
        gap_delta is not None
        and lower_delta is not None
        and gap_delta < -0.01
        and lower_delta > 1e-3
    )
    paper_conclusion = (
        "At the matched 600-second budget, the certified-subset root conflict "
        f"excluded {raw_row.root_conflict_excluded_pure_selectors} pure "
        f"selector vectors, changed the lower bound by {lower_delta}, and "
        f"changed the reported gap by {gap_delta} percentage points relative "
        "to the no-conflict control. The selected tap passed an independent "
        "original-AC audit. This supports a finite-budget bound-strength claim, "
        "not a global-optimality or speed claim."
        if complete and material_bound_improvement
        else "The certified-subset conflict was solver-backed and its selector "
        "coverage was exact, but the matched 600-second comparison did not "
        "show a material simultaneous lower-bound and gap improvement. Treat "
        "the mechanism as valid feasibility compression, not as a performance "
        "advantage."
        if complete
        else "PARTIAL: the matched run did not complete every required conflict, "
        "selected-tap, selector-geometry, and independent-AC check."
    )
    record = {
        "schema_version": registration["output_schema_version"],
        "status": status,
        "role": registration["role"],
        "preregistration_path": str(
            base.PREREGISTRATION.relative_to(base.ROOT)
        ),
        "preregistration_sha256": base._sha256(base.PREREGISTRATION),
        "benchmark_checkpoint_path": str(checkpoint_path.relative_to(base.ROOT)),
        "benchmark_checkpoint_sha256": base._sha256(checkpoint_path),
        "configuration": config,
        "wall_seconds_including_independent_ac": time.perf_counter() - started,
        "benchmark": benchmark_record,
        "matched_control": {
            "path": control_spec["path"],
            "sha256": control_spec["sha256"],
            "tap_vector": control_row["tap_vector"],
            "objective": control_row["objective"],
            "lower_bound": control_row["lower_bound"],
            "upper_bound": control_row["upper_bound"],
            "gap_percent": control_row["gap_percent"],
            "wall_seconds": control_row["wall_seconds"],
            "master_iterations": control_row["master_iterations"],
            "unique_tap_vectors_evaluated": control_row[
                "unique_tap_vectors_evaluated"
            ],
            "independent_original_ac": control_artifact["checks"][
                "selected_tap_original_ac"
            ],
        },
        "comparison": comparison,
        "root_conflict_effect": {
            "attempted": row_record["root_conflict_cut_attempts"],
            "accepted": row_record["root_conflict_cuts"],
            "fallback_no_goods": row_record[
                "root_conflict_cut_fallback_no_goods"
            ],
            "work_seconds": row_record["root_conflict_cut_work_seconds"],
            "certified_completions": row_record[
                "root_conflict_certified_completions"
            ],
            "excluded_pure_selectors": row_record[
                "root_conflict_excluded_pure_selectors"
            ],
            "attempt_records": row_record[
                "root_conflict_cut_attempt_records"
            ],
            "cut_records": cut_records,
            "selector_coverage": coverage,
        },
        "independent_original_ac": (
            ac_audit.to_record() if ac_audit is not None else None
        ),
        "checks": {
            "conflict_component_reached": raw_row.root_conflict_cut_attempts >= 1,
            "conflict_cut_entered_master": raw_row.root_conflict_cuts >= 1,
            "strictly_stronger_than_no_good": (
                raw_row.root_conflict_excluded_pure_selectors >= 2
            ),
            "selector_geometry": coverage["audit_status"],
            "selected_tap_available": selected_tap is not None,
            "independent_original_ac": "PASS" if ac_pass else "PARTIAL",
            "matched_control_original_ac": (
                "PASS"
                if control_artifact["checks"]["selected_tap_original_ac"]
                else "PARTIAL"
            ),
            "material_bound_improvement": material_bound_improvement,
            "full_cartesian_truth_entered_active_path": False,
        },
        "material_passport": {
            "data_sources": [
                registration["network"]["path"],
                registration["frozen_scenario"]["path"],
                control_spec["path"],
            ],
            "transformations": [
                "standard zero-tap-then-master Luo trajectory",
                "anchor-first fixed-order root certificate scan",
                "six-certificate target subset conflict",
                "independent original-AC re-optimization",
                "post-run selector geometry audit",
                "matched 600-second control comparison",
            ],
            "solver_backed": True,
            "manual_edits_to_results": False,
            "paper_effect_claim_ready": complete,
        },
        "paper_usable_conclusion": paper_conclusion,
    }
    OUTPUT.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    report_path.write_text(
        _render(
            record,
            base.render_pglib_publication_benchmark_report(benchmark),
        ),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": status,
        "tap": list(selected_tap) if selected_tap is not None else None,
        "objective": row_record["objective"],
        "lower_bound": row_record["lower_bound"],
        "gap_percent": row_record["gap_percent"],
        "accepted": row_record["root_conflict_cuts"],
        "excluded": row_record["root_conflict_excluded_pure_selectors"],
        "ac": "PASS" if ac_pass else "PARTIAL",
        "output": str(OUTPUT),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
