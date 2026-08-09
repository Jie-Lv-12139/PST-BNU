#!/usr/bin/env python3
from __future__ import annotations

import itertools
import json

try:
    from experiments import run_case14_root_conflict_pipeline_smoke_v1 as runner
except ImportError:
    import run_case14_root_conflict_pipeline_smoke_v1 as runner


runner.PREREGISTRATION = (
    runner.ROOT
    / "experiments"
    / "case14_root_conflict_pipeline_smoke_recovery_v2_preregistration.json"
)
runner.OUTPUT = (
    runner.ROOT
    / "results"
    / "experiments"
    / "case14_root_conflict_pipeline_smoke_recovery_v2.json"
)


def _selector_coverage(study, cuts):
    counts = [0 for _ in cuts]
    union = 0
    for tap in itertools.product(*study.selector_layout.tap_values_by_device):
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


_original_benchmark = runner.run_pglib_publication_benchmark


def _checkpointed_benchmark(*args, **kwargs):
    benchmark = _original_benchmark(*args, **kwargs)
    checkpoint = runner.OUTPUT.with_name(
        f"{runner.OUTPUT.stem}_benchmark_checkpoint.json"
    )
    if checkpoint.exists():
        raise FileExistsError("refusing to overwrite benchmark checkpoint")
    checkpoint.write_text(
        json.dumps(
            runner._json_safe({
                "status": "BENCHMARK_COMPLETE_POST_RUN_AUDITS_PENDING",
                "benchmark": benchmark.to_record(),
            }),
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    return benchmark


runner._selector_coverage = _selector_coverage
runner.run_pglib_publication_benchmark = _checkpointed_benchmark


if __name__ == "__main__":
    raise SystemExit(runner.main())
