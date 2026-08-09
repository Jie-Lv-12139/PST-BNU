#!/usr/bin/env python3
from __future__ import annotations

import itertools
import json

try:
    from experiments import run_case14_root_conflict_pipeline_smoke_v1 as base
except ImportError:
    import run_case14_root_conflict_pipeline_smoke_v1 as base


base.PREREGISTRATION = (
    base.ROOT
    / "experiments"
    / "case14_root_conflict_pipeline_smoke_postprocess_v3_preregistration.json"
)
OUTPUT = (
    base.ROOT
    / "results"
    / "experiments"
    / "case14_root_conflict_pipeline_smoke_postprocess_v3.json"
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


def _render(record):
    row = record["benchmark"]["rows"][0]
    effect = record["root_conflict_effect"]
    return "\n".join((
        "# Case14 4x13 Root-Conflict Pipeline Smoke Postprocess",
        "",
        f"Status: `{record['status']}`",
        f"M tap: `{tuple(row['tap_vector'])}`",
        f"M interval: `[{row['lower_bound']}, {row['upper_bound']}]`",
        f"M termination: `{row['termination_reason']}`",
        f"Conflict attempts / cuts: "
        f"`{effect['attempted']} / {effect['accepted']}`",
        f"Certified completions / exact selector coverage: "
        f"`{effect['certified_completions']} / "
        f"{effect['selector_coverage']['union_excluded_count']}`",
        f"Independent original AC: "
        f"`{record['checks']['independent_original_ac']}`",
        "",
        "The 240-second smoke reached and inserted a strict multi-point",
        "root-conflict cut, but it ended before producing an AC incumbent.",
        "Accordingly, the pipeline result is PARTIAL and supports no effect,",
        "economic, or final-feasibility claim.",
    )) + "\n"


def main() -> int:
    report_path = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report_path.exists():
        raise FileExistsError("refusing to overwrite postprocessed smoke")
    registration, study, scenario_set = base._load_inputs()
    checkpoint_path = base.ROOT / registration["checkpoint"]["path"]
    if base._sha256(checkpoint_path) != registration["checkpoint"]["sha256"]:
        raise ValueError("benchmark checkpoint drifted")
    checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    benchmark = checkpoint["benchmark"]
    row, = benchmark["rows"]
    cut_records = tuple(row["root_conflict_cut_records"])
    coverage = _selector_coverage(study, cut_records)
    tap = tuple(row["tap_vector"]) if row["tap_vector"] else None
    ac_audit = base._independent_ac_audit(
        scenario_set,
        tap,
        registration["configuration"],
    )
    ac_pass = base._ac_pass(ac_audit)
    pipeline_pass = (
        row["root_conflict_cut_attempts"] >= 1
        and row["root_conflict_cuts"] >= 1
        and row["root_conflict_excluded_pure_selectors"] >= 2
        and coverage["audit_status"] == "PASS"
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
        "preregistration_path": str(
            base.PREREGISTRATION.relative_to(base.ROOT)
        ),
        "preregistration_sha256": base._sha256(base.PREREGISTRATION),
        "checkpoint_path": registration["checkpoint"]["path"],
        "checkpoint_sha256": registration["checkpoint"]["sha256"],
        "configuration": registration["configuration"],
        "benchmark": benchmark,
        "root_conflict_effect": {
            "attempted": row["root_conflict_cut_attempts"],
            "accepted": row["root_conflict_cuts"],
            "fallback_no_goods": row[
                "root_conflict_cut_fallback_no_goods"
            ],
            "work_seconds": row["root_conflict_cut_work_seconds"],
            "certified_completions": row[
                "root_conflict_certified_completions"
            ],
            "excluded_pure_selectors": row[
                "root_conflict_excluded_pure_selectors"
            ],
            "attempt_records": row["root_conflict_cut_attempt_records"],
            "cut_records": cut_records,
            "selector_coverage": coverage,
        },
        "independent_original_ac": (
            ac_audit.to_record() if ac_audit is not None else None
        ),
        "checks": {
            "benchmark_checkpoint_valid": True,
            "conflict_component_reached": (
                row["root_conflict_cut_attempts"] >= 1
            ),
            "conflict_cut_entered_master": row["root_conflict_cuts"] >= 1,
            "strictly_stronger_than_no_good": (
                row["root_conflict_excluded_pure_selectors"] >= 2
            ),
            "selector_geometry": coverage["audit_status"],
            "selected_tap_available": tap is not None,
            "independent_original_ac": "PASS" if ac_pass else "PARTIAL",
            "full_cartesian_truth_entered_active_path": False,
        },
        "material_passport": {
            "data_sources": [
                registration["network"]["path"],
                registration["frozen_scenario"]["path"],
                registration["checkpoint"]["path"],
            ],
            "transformations": [
                "validate immutable benchmark checkpoint",
                "stream post-run selector geometry",
                "independent original AC only when checkpoint has a tap",
            ],
            "solver_benchmark_rerun": False,
            "manual_edits_to_results": False,
            "paper_effect_claim_ready": False,
        },
        "conclusion": (
            "The strict multi-point conflict entered the real master and its "
            "selector coverage passed, but the 240-second benchmark produced "
            "no AC incumbent. The end-to-end result remains PARTIAL and a "
            "longer preregistered run is required."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    report_path.write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "tap": list(tap) if tap is not None else None,
        "accepted": row["root_conflict_cuts"],
        "excluded": row["root_conflict_excluded_pure_selectors"],
        "ac": "PASS" if ac_pass else "PARTIAL",
        "output": str(OUTPUT),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
