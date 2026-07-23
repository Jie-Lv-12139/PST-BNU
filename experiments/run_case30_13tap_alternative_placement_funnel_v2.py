#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _formal_factor_record,
    _reference_preflight,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_alternative_placement_funnel_v2_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_alternative_placement_funnel_v2_execution_amendment.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_alternative_placement_funnel_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 placement funnel V2 is not frozen")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_EXECUTION":
        raise ValueError("case30 placement V2 amendment is not frozen")
    if amendment["base_preregistration_sha256"] != registration_sha:
        raise ValueError("case30 placement V2 base registration drifted")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 placement V2 input drifted: {item['path']}")
    if _sha256(Path(__file__)) != amendment["corrected_runner_sha256"]:
        raise ValueError("case30 placement funnel V2 runner drifted")
    source_path = ROOT / registration["v1_provenance"]["result_path"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    if source["screen_result"] != "NO_GO":
        raise ValueError("case30 placement V1 provenance is not frozen NO_GO")
    return (
        registration,
        source,
        registration_sha,
        hashlib.sha256(amendment_raw).hexdigest(),
    )


def _selected_candidate(source, registration):
    target = tuple(registration["continuation_candidate"]["pst_branch_indices"])
    confirmed = tuple(source["ac_screen"]["confirmed_candidates"])
    matches = tuple(
        row for row in confirmed
        if tuple(row["pst_branch_indices"]) == target
    )
    if len(matches) != 1 or not matches[0]["ac_gate_pass"]:
        raise ValueError("case30 placement V2 candidate is not AC-confirmed")
    if confirmed.index(matches[0]) != int(
        registration["continuation_candidate"]["v1_ac_rank_zero_based"]
    ):
        raise ValueError("case30 placement V2 AC rank drifted")
    preflighted = {
        tuple(row["pst_branch_indices"])
        for row in source["reference_preflights"]
    }
    if target in preflighted:
        raise ValueError("case30 placement V2 candidate was already preflighted")
    return matches[0]


def _render(record):
    preflight = record["reference_preflight"]
    return "\n".join((
        "# Case30 Alternative-Placement Funnel V2",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Placement: `{preflight['pst_branch_indices']}`",
        f"Reference failures: `{preflight['diagnostics'].get('partition_reference_failures')}`",
        f"Leaf time limits: `{preflight['diagnostics'].get('leaf_parametric_time_limits')}`",
        "",
        "This continuation tests the one unused AC-confirmed V1 candidate",
        "under the unchanged V1 reference-preflight configuration. It is",
        "training evidence only and does not execute formal M.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 placement funnel V2")
    registration, source, registration_sha, amendment_sha = _load_registration()
    candidate = _selected_candidate(source, registration)
    v1_registration = json.loads(
        (
            ROOT / registration["v1_provenance"]["preregistration_path"]
        ).read_text(encoding="utf-8")
    )
    if (
        registration["unchanged_reference_preflight"]
        != v1_registration["reference_preflight"]
    ):
        raise ValueError("case30 placement V2 preflight settings drifted from V1")
    physical = build_preregistered_physical_bundle(
        ROOT / v1_registration["base_physical_protocol"]["path"]
    )
    started = time.perf_counter()
    preflight = _reference_preflight(
        physical,
        v1_registration,
        candidate,
    )
    passed = bool(preflight["preflight_gate_pass"])
    selected_formal = (
        _formal_factor_record(
            physical,
            v1_registration,
            tuple(candidate["pst_branch_indices"]),
        )
        if passed
        else None
    )
    record = {
        "schema_version": "case30_13tap_alternative_placement_funnel_v2",
        "status": "TRAINING_ONLY_NOT_FORMAL_CLOSURE",
        "screen_result": "GO_FORMAL_PREREGISTRATION" if passed else "NO_GO",
        "claim_scope": "SINGLE_UNUSED_V1_CANDIDATE_REFERENCE_PREFLIGHT",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
        "v1_result_path": registration["v1_provenance"]["result_path"],
        "v1_result_sha256": registration["v1_provenance"]["result_sha256"],
        "continuation_candidate": {
            "pst_branch_indices": candidate["pst_branch_indices"],
            "v1_ac_rank_zero_based": registration["continuation_candidate"][
                "v1_ac_rank_zero_based"
            ],
            "confirmed_relative_improvement": candidate[
                "confirmed_relative_improvement"
            ],
        },
        "reference_preflight": preflight,
        "selected_formal_input": selected_formal,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "placement": candidate["pst_branch_indices"],
        "reference_failures": preflight["diagnostics"].get(
            "partition_reference_failures"
        ),
        "leaf_parametric_time_limits": preflight["diagnostics"].get(
            "leaf_parametric_time_limits"
        ),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
