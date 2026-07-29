#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import multiprocessing
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from experiments.run_case57_13tap_continuation_training_v2 import (
    _best_physical,
    _branch_magnitudes,
    _mechanism,
    _row,
    _warm_start,
)
from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case57_pst4_13tap_congestion_migration_ac_screen_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case57_pst4_13tap_congestion_migration_ac_screen_v1.json"
)
TAPS = tuple(range(-6, 7))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORIGINAL_AC_SCREEN":
        raise ValueError("case57 congestion-migration screen is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case57 frozen source drifted: {path}")
    return registration, hashlib.sha256(raw).hexdigest()


def _profiles(registration, network):
    rows = []
    for spec in registration["pressure_ladder"]:
        profile = build_structured_pressure_profiles(
            network,
            load_scales=(float(spec["load_scale"]),),
            redistribution_amplitudes=(
                float(spec["redistribution_amplitude"]),
            ),
            target_bus_sets=(tuple(spec["target_bus_set"]),),
        )[0]
        if profile.factor_sha256 != spec["factor_sha256"]:
            raise ValueError(
                f"case57 pressure factor drifted: {spec['profile_id']}"
            )
        rows.append({
            "profile_id": spec["profile_id"],
            "load_scale": profile.load_scale,
            "redistribution_amplitude": spec["redistribution_amplitude"],
            "target_bus_set": list(spec["target_bus_set"]),
            "bus_load_multipliers": list(profile.bus_load_multipliers),
            "factor_sha256": profile.factor_sha256,
            "candidate_tap_vectors": [
                list(tap) for tap in spec["candidate_tap_vectors"]
            ],
            "dc_design_evidence": spec["dc_design_evidence"],
        })
    return tuple(rows)


def _study(branches) -> MatpowerPSTCase:
    network = load_pglib_case(
        ROOT / "data/pglib/v23.07/pglib_opf_case57_ieee.m"
    )
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(int(branch), TAPS, 2.5) for branch in branches
        ),
    )
    if study.tap_vector_count != 28561:
        raise ValueError("case57 screen requires four PSTs by 13 positions")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("case57 screen requires zero direct tap cost")
    return study


def _solve(profile_id, factors, branches, tap, warm, time_limit, threads):
    study = apply_bus_load_multipliers(_study(branches), factors)
    try:
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=0.01,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=int(threads),
            ),
            warm_start=warm,
        )
    except Exception as exc:  # pragma: no cover - solver/process boundary
        return {
            "profile_name": profile_id,
            "pst_branch_indices": list(branches),
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": 0.0,
            "physical_status": "PARTIAL",
            "pg_mw": [],
            "qg_mvar": [],
            "vm": [],
            "va_deg": [],
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
            "worker_error": f"{type(exc).__name__}: {exc}",
        }
    return _row(profile_id, branches, tap, result)


def _solve_task(task):
    profile_id, factors, branches, tap, warm, time_limit, threads = task
    return _solve(
        profile_id,
        factors,
        branches,
        tap,
        warm,
        time_limit,
        threads,
    )


def _parallel(tasks, *, workers, threads_per_worker):
    ordered = tuple(
        (*task, int(threads_per_worker))
        for task in tasks
    )
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_task, ordered))


def _finite(value) -> bool:
    return value is not None and math.isfinite(float(value))


def _strongest_lower_bound(rows) -> float | None:
    finite = tuple(
        float(row["lower_bound"])
        for row in rows
        if row is not None and _finite(row["lower_bound"])
    )
    return max(finite, default=None)


def _loading_ratio(row, network) -> float | None:
    if row is None or not row["branch_from_mva"]:
        return None
    return max(
        magnitude / branch.rate_a_mva
        for magnitude, branch in zip(_branch_magnitudes(row), network.branches)
        if branch.rate_a_mva > 0.0
    )


def _comparison(
    *,
    profile,
    zero_rows,
    candidate_rows,
    network,
    gates,
):
    zero = _best_physical(zero_rows)
    candidate = _best_physical(candidate_rows)
    zero_lower = _strongest_lower_bound(zero_rows)
    candidate_lower = _strongest_lower_bound(candidate_rows)
    if zero is None or candidate is None:
        return {
            "profile_id": profile["profile_id"],
            "tap_vector": (
                None if candidate is None else candidate["tap_vector"]
            ),
            "zero": zero,
            "candidate": candidate,
            "gate_pass": False,
            "failure_reason": "missing_physical_zero_or_candidate",
        }

    apparent = (
        float(zero["objective"]) - float(candidate["objective"])
    ) / abs(float(zero["objective"]))
    zero_certified_gap = (
        None
        if zero_lower is None
        else max(
            0.0,
            (float(zero["objective"]) - zero_lower)
            / abs(float(zero["objective"])),
        )
    )
    certified_relative_advantage = (
        None
        if zero_lower is None
        else (
            zero_lower - float(candidate["objective"])
        ) / abs(float(zero["objective"]))
    )
    mechanism = _mechanism(zero, candidate, network)
    zero_loading = _loading_ratio(zero, network)
    candidate_loading = _loading_ratio(candidate, network)
    nonzero_taps = sum(int(value != 0) for value in candidate["tap_vector"])
    candidate_gap = candidate["relative_gap"]
    gate_pass = (
        apparent >= float(gates["minimum_relative_improvement"])
        and certified_relative_advantage is not None
        and certified_relative_advantage
        >= float(gates["minimum_certified_relative_advantage"])
        and zero_certified_gap is not None
        and zero_certified_gap <= float(gates["maximum_zero_certified_gap"])
        and _finite(candidate_gap)
        and float(candidate_gap) <= float(gates["maximum_candidate_gap"])
        and max(abs(int(value)) for value in candidate["tap_vector"])
        >= int(gates["far_tap_minimum_index"])
        and nonzero_taps >= int(gates["minimum_nonzero_tap_count"])
        and zero_loading is not None
        and zero_loading >= float(gates["minimum_zero_loading_ratio"])
        and mechanism["positive_cheap_bus1_bus8_increase_mw"]
        >= float(gates["minimum_positive_cheap_generation_increase_mw"])
        and mechanism["expensive_bus12_decrease_mw"]
        >= float(gates["minimum_expensive_generation_decrease_mw"])
        and mechanism["maximum_top_branch_flow_change_mva"]
        >= float(gates["minimum_top_branch_flow_change_mva"])
    )
    return {
        "profile_id": profile["profile_id"],
        "load_scale": profile["load_scale"],
        "redistribution_amplitude": profile["redistribution_amplitude"],
        "factor_sha256": profile["factor_sha256"],
        "tap_vector": candidate["tap_vector"],
        "zero": zero,
        "candidate": candidate,
        "zero_strongest_lower_bound": zero_lower,
        "candidate_strongest_lower_bound": candidate_lower,
        "apparent_relative_improvement": apparent,
        "zero_certified_gap": zero_certified_gap,
        "certified_relative_advantage": certified_relative_advantage,
        "zero_maximum_loading_ratio": zero_loading,
        "candidate_maximum_loading_ratio": candidate_loading,
        "nonzero_tap_count": nonzero_taps,
        "mechanism": mechanism,
        "gate_pass": gate_pass,
        "failure_reason": None if gate_pass else "one_or_more_frozen_gates_failed",
    }


def _render(record) -> str:
    selected = record["selected_candidate"]
    return "\n".join((
        "# Case57 Four-PST 13-Position Congestion-Migration AC Screen",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Selected profile: `{None if selected is None else selected['profile_id']}`",
        f"Selected tap: `{None if selected is None else selected['tap_vector']}`",
        (
            "Apparent improvement: "
            f"`{None if selected is None else selected['apparent_relative_improvement']}`"
        ),
        (
            "Certified relative advantage: "
            f"`{None if selected is None else selected['certified_relative_advantage']}`"
        ),
        "",
        "This is a training-only original-AC gate. It does not establish a",
        "Kocuk-Luo closure and cannot pass screened tap truth to a future master.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case57 congestion-migration AC result"
        )
    registration, registration_sha = _load_registration()
    network = load_pglib_case(
        ROOT / registration["network"]["source_path"]
    )
    if non_load_case_fingerprint(network) != registration["network"][
        "non_load_case_fingerprint"
    ]:
        raise ValueError("case57 non-load network data drifted")
    profiles = _profiles(registration, network)
    solver = registration["solver"]
    gates = registration["go_gate"]
    branches = tuple(registration["pst"]["branch_indices"])
    started = time.perf_counter()

    zero_rows = []
    previous_zero = None
    for profile in profiles:
        zero = _solve(
            profile["profile_id"],
            profile["bus_load_multipliers"],
            branches,
            (0, 0, 0, 0),
            _warm_start(previous_zero),
            solver["screen_zero_time_limit_seconds"],
            solver["screen_zero_threads"],
        )
        zero_rows.append(zero)
        if zero["physical_status"] == "PASS":
            previous_zero = zero

    candidate_rows = []
    for profile, zero in zip(profiles, zero_rows):
        if zero["physical_status"] != "PASS":
            candidate_rows.append(())
            continue
        tasks = tuple(
            (
                profile["profile_id"],
                profile["bus_load_multipliers"],
                branches,
                tuple(tap),
                _warm_start(zero),
                solver["screen_candidate_time_limit_seconds"],
            )
            for tap in profile["candidate_tap_vectors"]
        )
        candidate_rows.append(_parallel(
            tasks,
            workers=solver["screen_candidate_workers"],
            threads_per_worker=solver["screen_candidate_threads_per_worker"],
        ))

    released = []
    for profile, zero, candidates in zip(
        profiles,
        zero_rows,
        candidate_rows,
    ):
        best = _best_physical(candidates)
        if best is None or zero["physical_status"] != "PASS":
            continue
        apparent = (
            float(zero["objective"]) - float(best["objective"])
        ) / abs(float(zero["objective"]))
        if apparent >= float(
            gates["confirmation_release_minimum_relative_improvement"]
        ):
            released.append((profile, zero, best))

    confirmation_tasks = []
    for profile, zero, candidate in released:
        confirmation_tasks.extend((
            (
                profile["profile_id"],
                profile["bus_load_multipliers"],
                branches,
                (0, 0, 0, 0),
                _warm_start(zero),
                solver["confirmation_time_limit_seconds"],
            ),
            (
                profile["profile_id"],
                profile["bus_load_multipliers"],
                branches,
                tuple(candidate["tap_vector"]),
                _warm_start(candidate),
                solver["confirmation_time_limit_seconds"],
            ),
        ))
    confirmations = _parallel(
        confirmation_tasks,
        workers=solver["confirmation_workers"],
        threads_per_worker=solver["confirmation_threads_per_worker"],
    )

    confirmation_by_key = {}
    for row in confirmations:
        confirmation_by_key[
            (row["profile_name"], tuple(row["tap_vector"]))
        ] = row

    comparisons = []
    released_by_profile = {
        profile["profile_id"]: (profile, zero, candidate)
        for profile, zero, candidate in released
    }
    for profile, zero, candidates in zip(
        profiles,
        zero_rows,
        candidate_rows,
    ):
        released_row = released_by_profile.get(profile["profile_id"])
        if released_row is None:
            best = _best_physical(candidates)
            comparisons.append(_comparison(
                profile=profile,
                zero_rows=(zero,),
                candidate_rows=(() if best is None else (best,)),
                network=network,
                gates=gates,
            ))
            continue
        _profile, _zero, candidate = released_row
        zero_confirmation = confirmation_by_key.get(
            (profile["profile_id"], (0, 0, 0, 0))
        )
        candidate_confirmation = confirmation_by_key.get(
            (profile["profile_id"], tuple(candidate["tap_vector"]))
        )
        comparisons.append(_comparison(
            profile=profile,
            zero_rows=tuple(
                row for row in (zero, zero_confirmation) if row is not None
            ),
            candidate_rows=tuple(
                row
                for row in (candidate, candidate_confirmation)
                if row is not None
            ),
            network=network,
            gates=gates,
        ))

    all_rows = (
        *zero_rows,
        *(row for group in candidate_rows for row in group),
        *confirmations,
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in all_rows
    )
    passing = tuple(
        row for row in comparisons if row["gate_pass"]
    )
    selected = min(
        passing,
        key=lambda row: (
            row["redistribution_amplitude"],
            -row["certified_relative_advantage"],
            tuple(row["tap_vector"]),
        ),
        default=None,
    )
    go = (
        selected is not None
        and worker_failures == int(gates["worker_failures"])
    )
    record = {
        "schema_version": "case57_pst4_13tap_congestion_migration_ac_screen_v1",
        "status": (
            "GO_ROOT_PREREGISTRATION"
            if go
            else "NO_GO_PARTIAL_NOT_CLOSURE"
        ),
        "screen_result": "GO" if go else "NO_GO",
        "claim_scope": "TRAINING_ONLY_ORIGINAL_AC_NOT_KOCUK_LUO_CLOSURE",
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "network": {
            "name": network.name,
            "dataset_version": network.dataset_version,
            "source_sha256": network.source_sha256,
            "non_load_case_fingerprint": non_load_case_fingerprint(network),
        },
        "pst": registration["pst"],
        "pressure_profiles": list(profiles),
        "screen_zero_rows": zero_rows,
        "screen_candidate_rows": [
            list(rows) for rows in candidate_rows
        ],
        "released_profile_ids": [
            profile["profile_id"] for profile, _zero, _candidate in released
        ],
        "confirmation_rows": list(confirmations),
        "comparisons": comparisons,
        "selected_candidate": selected,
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
        "selected_profile": (
            None if selected is None else selected["profile_id"]
        ),
        "selected_tap": None if selected is None else selected["tap_vector"],
        "apparent_relative_improvement": (
            None
            if selected is None
            else selected["apparent_relative_improvement"]
        ),
        "certified_relative_advantage": (
            None
            if selected is None
            else selected["certified_relative_advantage"]
        ),
        "worker_failure_count": worker_failures,
        "original_ac_call_count": len(all_rows),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if go else 2


if __name__ == "__main__":
    raise SystemExit(main())
