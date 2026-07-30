#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

import experiments.run_case30_pst4_13tap_compatibility_screen as v1
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_v2_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_training_v2.json"
)


def _load_protocol(
    registration: dict[str, object],
) -> dict[str, object]:
    inherited_spec = registration["inherited_protocol"]
    inherited_path = ROOT / inherited_spec["path"]
    if v1._sha256(inherited_path) != inherited_spec["sha256"]:
        raise ValueError("case30 V2 inherited protocol drifted")
    inherited = json.loads(inherited_path.read_text(encoding="utf-8"))
    for field in registration["unchanged_protocol_fields"]:
        if field not in inherited:
            raise ValueError(f"case30 V2 inherited field missing: {field}")
    protocol = dict(inherited)
    protocol["research_question"] = registration["research_question"]
    protocol["candidate_placement"] = registration["candidate_placement"]
    protocol["source_freeze"] = registration["source_freeze"]
    protocol["information_firewall"] = registration["information_firewall"]
    return protocol


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Final bounded case30 four-PST compatibility placement screen "
            "under the unchanged V1 scientific and numerical gates."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite V2 compatibility result: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_SCREEN":
        raise ValueError("case30 V2 compatibility registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if v1._sha256(source_path) != source["sha256"]:
            raise ValueError(
                f"registered V2 compatibility source drifted: {source['path']}"
            )
    prior = json.loads(
        (ROOT / registration["v1_stop_provenance"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    prior_root = prior["candidate_record"]["root"]
    if (
        prior["screen_result"] != "NO_GO"
        or prior_root["status"] != "SOLVER_WARNING"
        or prior_root["max_dual_objective_gap"] <= 1e-4
        or prior["candidate_record"]["ac_rows"]
    ):
        raise ValueError("case30 V2 stop provenance drifted")

    protocol = _load_protocol(registration)
    physical = build_preregistered_physical_bundle()
    source = physical.scenarios.scenarios[
        int(protocol["training_scenario"]["source_index"])
    ]
    if (
        source.name != protocol["training_scenario"]["name"]
        or source.factor_sha256
        != protocol["training_scenario"]["factor_sha256"]
    ):
        raise ValueError("case30 V2 profile-A identity drifted")
    factors = tuple(float(value) for value in source.bus_load_multipliers)
    candidate = protocol["candidate_placement"]
    branches = tuple(int(value) for value in candidate["pst_branch_indices"])
    sentinel = tuple(int(value) for value in candidate["sentinel_tap_vector"])
    started = time.perf_counter()
    record = v1._evaluate(
        protocol,
        factors,
        branches,
        sentinel,
        int(args.workers),
    )
    selected = record if record["candidate_pass"] else None
    result = {
        "schema_version": (
            "case30_pst4_13tap_compatibility_screen_training_v2"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_PREREGISTRATION"
            if selected is not None
            else "NO_GO_FINAL_PLACEMENT_SCREEN"
        ),
        "research_question": registration["research_question"],
        "inherited_protocol": registration["inherited_protocol"],
        "v1_stop_provenance": registration["v1_stop_provenance"],
        "physical_scope": protocol["physical_scope"],
        "pst": protocol["pst"],
        "training_scenario": {
            "name": source.name,
            "factor_sha256": source.factor_sha256,
            "role": "TRAIN_ONLY",
        },
        "candidate_record": record,
        "selected_candidate": selected,
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "GO authorizes only an independently generated factor-only "
            "formal scenario, a separately frozen formal AC/root gate, and "
            "then unchanged M. A V2 NO_GO ends this placement-screen series; "
            "it does not authorize a relaxed root threshold or V3 selector."
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
    }
    v1._write(output, result)
    print(
        json.dumps(
            {
                "output": str(output.relative_to(ROOT)),
                "screen_result": result["screen_result"],
                "root_status": record["root"]["status"],
                "physical_ranked_count": len(
                    record.get("physical_root_ranked_taps", ())
                ),
                "best_multi_far_tap": record.get("best_multi_far_tap"),
                "conservative_improvement": record.get(
                    "conservative_improvement"
                ),
                "root_relative_gap": record.get("root_relative_gap"),
                "failed_checks": [
                    name
                    for name, passed in record["checks"].items()
                    if not passed
                ],
                "wall_seconds": result["wall_seconds"],
            },
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
