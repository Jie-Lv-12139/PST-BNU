#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from experiments.run_case57_pst4_13tap_congestion_migration_ac_screen import (
    _comparison,
    _parallel,
    _sha256,
    _solve,
    _warm_start,
)
from pst_decomp.case14_congestion_protocol import non_load_case_fingerprint
from pst_decomp.matpower_case import load_pglib_case


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case57_pst4_13tap_sign_corrected_ac_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case57_pst4_13tap_sign_corrected_ac_v1.json"
)


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_SIGN_CORRECTED_AC":
        raise ValueError("case57 sign-corrected path is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case57 sign-corrected source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _render(record) -> str:
    comparison = record["comparison"]
    return "\n".join((
        "# Case57 Four-PST 13-Position Sign-Corrected AC Gate",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Completed path depth: `{record['completed_path_depth']}`",
        f"Target physical: `{record['target_physical']}`",
        (
            "Apparent improvement: "
            f"`{comparison.get('apparent_relative_improvement')}`"
        ),
        (
            "Certified relative advantage: "
            f"`{comparison.get('certified_relative_advantage')}`"
        ),
        "",
        "This corrects a preregistered phase-sign error. It does not change",
        "the physical case, solver, gates, or formal information firewall.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case57 sign-corrected AC result"
        )
    registration, registration_sha = _load_registration()
    zero_source = registration["zero_authorization_source"]
    prior = json.loads(
        (ROOT / zero_source["path"]).read_text(encoding="utf-8")
    )
    network = load_pglib_case(
        ROOT / registration["network"]["source_path"]
    )
    if non_load_case_fingerprint(network) != registration["network"][
        "non_load_case_fingerprint"
    ]:
        raise ValueError("case57 non-load network data drifted")

    profile = registration["profile"]
    prior_profile = next(
        row
        for row in prior["pressure_profiles"]
        if row["profile_id"] == profile["profile_id"]
    )
    if prior_profile["factor_sha256"] != profile["factor_sha256"]:
        raise ValueError("case57 sign-corrected factors drifted")
    zero = next(
        row
        for row in prior["screen_zero_rows"]
        if row["profile_name"] == profile["profile_id"]
    )
    if zero["physical_status"] != "PASS":
        raise ValueError("case57 sign-corrected path lacks physical zero")

    solver = registration["solver"]
    branches = tuple(registration["pst"]["branch_indices"])
    factors = tuple(prior_profile["bus_load_multipliers"])
    started = time.perf_counter()
    path_rows = []
    previous = zero
    for tap in registration["path"]["tap_vectors"]:
        row = _solve(
            profile["profile_id"],
            factors,
            branches,
            tuple(tap),
            _warm_start(previous),
            solver["path_step_time_limit_seconds"],
            solver["path_step_threads"],
        )
        path_rows.append(row)
        if row["physical_status"] != "PASS":
            break
        previous = row

    target_tap = tuple(registration["path"]["target_tap_vector"])
    target = next(
        (
            row
            for row in path_rows
            if tuple(row["tap_vector"]) == target_tap
            and row["physical_status"] == "PASS"
        ),
        None,
    )
    confirmation_rows = ()
    if target is not None:
        confirmation_rows = _parallel(
            (
                (
                    profile["profile_id"],
                    factors,
                    branches,
                    (0, 0, 0, 0),
                    _warm_start(zero),
                    solver["confirmation_time_limit_seconds"],
                ),
                (
                    profile["profile_id"],
                    factors,
                    branches,
                    target_tap,
                    _warm_start(target),
                    solver["confirmation_time_limit_seconds"],
                ),
            ),
            workers=solver["confirmation_workers"],
            threads_per_worker=solver["confirmation_threads_per_worker"],
        )

    zero_confirmation = next(
        (
            row
            for row in confirmation_rows
            if tuple(row["tap_vector"]) == (0, 0, 0, 0)
        ),
        None,
    )
    target_confirmation = next(
        (
            row
            for row in confirmation_rows
            if tuple(row["tap_vector"]) == target_tap
        ),
        None,
    )
    comparison = _comparison(
        profile=profile,
        zero_rows=tuple(
            row for row in (zero, zero_confirmation) if row is not None
        ),
        candidate_rows=tuple(
            row for row in (target, target_confirmation) if row is not None
        ),
        network=network,
        gates=registration["go_gate"],
    )
    all_rows = (*path_rows, *confirmation_rows)
    worker_failures = sum(
        row["worker_error"] is not None for row in all_rows
    )
    go = (
        comparison["gate_pass"]
        and worker_failures
        == int(registration["go_gate"]["worker_failures"])
    )
    record = {
        "schema_version": "case57_pst4_13tap_sign_corrected_ac_v1",
        "status": (
            "GO_ROOT_PREREGISTRATION"
            if go
            else "NO_GO_PARTIAL_NOT_CLOSURE"
        ),
        "screen_result": "GO" if go else "NO_GO",
        "claim_scope": "SIGN_CORRECTED_TRAINING_AC_NOT_KOCUK_LUO_CLOSURE",
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "zero_authorization_source_sha256": _sha256(
            ROOT / zero_source["path"]
        ),
        "sign_audit_source_sha256": _sha256(
            ROOT / registration["sign_audit_source"]["path"]
        ),
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_sha256": network.source_sha256,
            "non_load_case_fingerprint": non_load_case_fingerprint(network),
        },
        "pst": registration["pst"],
        "profile": {
            **profile,
            "bus_load_multipliers": list(factors),
        },
        "path_rows": path_rows,
        "completed_path_depth": sum(
            row["physical_status"] == "PASS" for row in path_rows
        ),
        "target_physical": target is not None,
        "confirmation_rows": list(confirmation_rows),
        "comparison": comparison,
        "worker_failure_count": worker_failures,
        "original_ac_call_count": len(all_rows),
        "cartesian_tap_vectors_evaluated": 0,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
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
        "completed_path_depth": record["completed_path_depth"],
        "target_physical": record["target_physical"],
        "apparent_relative_improvement": comparison.get(
            "apparent_relative_improvement"
        ),
        "certified_relative_advantage": comparison.get(
            "certified_relative_advantage"
        ),
        "worker_failure_count": worker_failures,
        "original_ac_call_count": len(all_rows),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if go else 2


if __name__ == "__main__":
    raise SystemExit(main())
