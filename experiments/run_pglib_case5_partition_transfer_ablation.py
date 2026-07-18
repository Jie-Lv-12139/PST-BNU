from __future__ import annotations

import json
from pathlib import Path

from pst_decomp.matpower_partition_transfer_ablation import (
    load_partition_transfer_truth_reference,
    render_matpower_partition_transfer_ablation,
    run_matpower_partition_transfer_ablation,
)
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


REFERENCE = Path("results/experiments/pglib_case5_pst2_comparators.json")
RAW_OUTPUT = Path(
    "results/experiments/pglib_case5_pst2_partition_transfer_ablation.json"
)
REPORT_OUTPUT = Path(
    "results/experiments/pglib_case5_pst2_partition_transfer_ablation.md"
)


def main() -> None:
    reference_payload = json.loads(REFERENCE.read_text(encoding="utf-8"))
    named = build_named_publication_study(
        "case5",
        pst_count=2,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=REFERENCE,
    )
    study = named.study
    truth = load_partition_transfer_truth_reference(study, REFERENCE)
    result = run_matpower_partition_transfer_ablation(
        study,
        truth_reference=truth,
        target_tap_vectors=study.tap_vectors(),
        initial_tap_vector=(0, 0),
        max_wall_seconds=420.0,
        oracle_ac_time_limit_seconds=60.0,
        max_spatial_nodes=255,
    )
    if tuple(reference_payload["truth_tap_vector"]) != truth.truth_tap_vector:
        raise RuntimeError("truth reference changed during ablation")
    RAW_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    RAW_OUTPUT.write_text(result.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_matpower_partition_transfer_ablation(result),
        encoding="utf-8",
    )
    print(RAW_OUTPUT)
    print(REPORT_OUTPUT)


if __name__ == "__main__":
    main()
