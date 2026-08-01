#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas_v2 import (
    _production_rank_root_master_taps,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _root_record,
)
from experiments.run_case30_13tap_alternative_placement_funnel import (
    _cycle_projection_rank,
)
from experiments.run_case30_pst4_13tap_compatibility_screen import (
    _build_study,
    _strict_root,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


PREREGISTRATION = (
    ROOT
    / "experiments/case30_pst4_13tap_placement_root_atlas_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_pst4_13tap_placement_root_atlas_execution_amendment.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results/experiments/case30_pst4_13tap_placement_root_atlas_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_protocol() -> tuple[dict[str, object], str, str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_ROOT_ATLAS":
        raise ValueError("case30 placement root atlas is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_ROOT_ATLAS_EXECUTION":
        raise ValueError("case30 root-atlas execution amendment is not frozen")
    if amendment["preregistration_sha256"] != registration_sha:
        raise ValueError("case30 root-atlas preregistration drifted")
    if amendment["runner_sha256"] != _sha256(Path(__file__)):
        raise ValueError("case30 root-atlas runner drifted")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case30 root-atlas source drifted: {source['path']}")
    return registration, registration_sha, hashlib.sha256(amendment_raw).hexdigest()


def _candidate_record(
    registration: dict[str, object],
    factors: tuple[float, ...],
    candidate: dict[str, object],
) -> dict[str, object]:
    physical = build_preregistered_physical_bundle()
    network = physical.study.network
    branches = tuple(int(value) for value in candidate["pst_branch_indices"])
    rank, sigma = _cycle_projection_rank(branches, network)
    endpoints = tuple(
        (network.branches[index].from_bus, network.branches[index].to_bus)
        for index in branches
    )
    expected_endpoints = tuple(tuple(row) for row in candidate["endpoints"])
    if (
        rank != int(candidate["cycle_projection_rank"])
        or not math.isclose(
            sigma,
            float(candidate["minimum_singular_value"]),
            rel_tol=1e-12,
            abs_tol=1e-12,
        )
        or endpoints != expected_endpoints
    ):
        raise ValueError(f"topology identity drifted for placement {branches}")
    study = apply_bus_load_multipliers(
        _build_study(network, branches),
        factors,
    )
    floor, root = _root_record(study, {"root_order_stage": registration["root_stage"]})
    strict = floor is not None and _strict_root(root, registration["root_stage"])
    ranked = (
        _production_rank_root_master_taps(
            study,
            floor,
            int(registration["root_stage"]["ranked_tap_count"]),
        )
        if strict
        else ()
    )
    return {
        "pst_branch_indices": list(branches),
        "endpoints": [list(row) for row in endpoints],
        "cycle_projection_rank": rank,
        "minimum_singular_value": sigma,
        "root": root,
        "strict_root_pass": strict,
        "root_ranked_taps_diagnostic_only": [list(tap) for tap in ranked],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preregistered TRAIN-only case30 four-PST strict-root atlas."
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite root-atlas result: {output}")
    registration, registration_sha, amendment_sha = _load_protocol()
    physical = build_preregistered_physical_bundle()
    scope = registration["physical_scope"]
    scenario = physical.scenarios.scenarios[int(scope["training_source_index"])]
    if (
        scenario.name != scope["training_profile"]
        or scenario.factor_sha256 != scope["training_factor_sha256"]
    ):
        raise ValueError("case30 root-atlas TRAIN profile identity drifted")
    factors = tuple(float(value) for value in scenario.bus_load_multipliers)
    started = time.perf_counter()
    records = tuple(
        _candidate_record(registration, factors, candidate)
        for candidate in registration["candidate_placements"]
    )
    ordered = sorted(
        records,
        key=lambda row: (
            not row["strict_root_pass"],
            -float(row["root"].get("floor_value", -math.inf)),
            -float(row["minimum_singular_value"]),
            tuple(row["pst_branch_indices"]),
        ),
    )
    strict = tuple(row for row in ordered if row["strict_root_pass"])
    gate = registration["selection_rule"]
    go = len(strict) >= int(gate["minimum_strict_placements_to_continue"])
    advanced = strict[: int(gate["number_advanced"])] if go else ()
    result = {
        "schema_version": "case30_pst4_13tap_placement_root_atlas_training_v1",
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_AC_M_TRAINING" if go else "NO_GO",
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "candidate_records": list(records),
        "selection_order": [row["pst_branch_indices"] for row in ordered],
        "advanced_placements": [row["pst_branch_indices"] for row in advanced],
        "strict_placement_count": len(strict),
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "strict_placement_count": len(strict),
        "advanced_placements": result["advanced_placements"],
        "root_floors": {
            str(tuple(row["pst_branch_indices"])): row["root"].get("floor_value")
            for row in records
        },
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if go else 2


if __name__ == "__main__":
    raise SystemExit(main())
