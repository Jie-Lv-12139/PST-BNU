#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from case5_cycle_signature_dc_support import (
    canonical_cycle_signatures,
    load_profile,
    solve_profile_task,
)
from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT / "experiments" / "case5_canonical_far_dc_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case5_canonical_far_dc_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Case5 canonical cycle-signature DC far-tap case screen."
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite DC screen: {output}")

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "PREREGISTERED_TRAINING_DC_QUOTIENT_SCREEN":
        raise ValueError("case5 canonical DC registration is inactive")
    for source in registration["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    grid = registration["load_grid"]
    profiles = [
        load_profile(
            total_scale=scale,
            bus_4_share=share_4,
            bus_2_fraction_of_remainder=fraction_2,
        )
        for scale in grid["total_scales"]
        for share_4 in grid["bus_4_shares"]
        for fraction_2 in grid["bus_2_fractions_of_remainder"]
    ]
    if len(profiles) != int(grid["profile_count"]):
        raise ValueError("case5 DC load-grid size drifted")
    signatures = canonical_cycle_signatures()
    if len(signatures) != int(registration["quotient_domain"]["signature_count"]):
        raise ValueError("case5 canonical signature count drifted")

    tasks = [(profile, registration["dc_gate"]) for profile in profiles]
    started = time.perf_counter()
    with ProcessPoolExecutor(
        max_workers=min(int(args.workers), len(tasks)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        rows = tuple(pool.map(solve_profile_task, tasks))
    passing = [row for row in rows if row["dc_gate_pass"]]
    selected = max(
        passing,
        key=lambda row: (
            row["best_far_over_best_near_advantage"],
            row["zero_to_best_far_improvement"],
            row["best_far"]["maximum_loading_ratio"],
            row["profile_id"],
        ),
        default=None,
    )
    status = (
        "GO_PREREGISTER_ORIGINAL_AC"
        if selected is not None
        else "NO_GO"
    )
    artifact = {
        "schema_version": "case5_canonical_far_dc_training_v1",
        "status": status,
        "scientific_scope": (
            "TRAINING_ONLY_DC_QUOTIENT_CASE_DESIGN_NOT_OPTIMIZATION_TRUTH"
        ),
        "placement": registration["placement"],
        "tap_domain": registration["tap_domain"],
        "quotient_domain": {
            **registration["quotient_domain"],
            "cartesian_tap_domain_expanded": False,
        },
        "profile_count": len(rows),
        "dc_solve_count": len(rows) * len(signatures),
        "runtime_seconds": time.perf_counter() - started,
        "passing_profile_count": len(passing),
        "selected_profile": selected,
        "profiles": rows,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(artifact, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": status,
                "output": str(output),
                "profile_count": len(rows),
                "signature_count": len(signatures),
                "dc_solve_count": len(rows) * len(signatures),
                "passing_profile_count": len(passing),
                "selected_profile": selected,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
