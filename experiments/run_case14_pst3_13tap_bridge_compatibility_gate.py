#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
    _maximum_loading,
    _root_record,
)
from experiments.run_pst_cycle_identifiability_audit import (
    _cycle_projection,
)
from pst_decomp.case14_congestion_protocol import load_case14_network
from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_luo import _initial_master_cuts
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    solve_factorized_master,
)
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_training_v1.json"
)
TAPS = tuple(range(-6, 7))
STEP_DEGREES = 2.5
ZERO = (0, 0, 0)
PHYSICAL_TOLERANCE = 1e-6


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _finite_or_none(value) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def build_bridge_study(
    branches: tuple[int, ...] = (0, 2, 9),
) -> MatpowerPSTCase:
    branch_tuple = tuple(int(value) for value in branches)
    if len(branch_tuple) != 3 or len(frozenset(branch_tuple)) != 3:
        raise ValueError("case14 bridge requires three distinct PSTs")
    network = load_case14_network()
    cycle = frozenset(cycle_branch_indices(network))
    if any(branch not in cycle for branch in branch_tuple):
        raise ValueError("every case14 bridge PST must lie on a cycle")
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch, TAPS, STEP_DEGREES)
            for branch in branch_tuple
        ),
    )
    projection = _cycle_projection(network, branch_tuple)
    rank = int(np.linalg.matrix_rank(projection, tol=1e-9))
    if (
        rank != 3
        or study.tap_vector_count != 2197
        or study.selector_layout.width != 39
        or study.tap_cost(ZERO) != 0.0
    ):
        raise ValueError("case14 bridge physical or selector domain drifted")
    return study


def _solve_ac_task(task) -> dict[str, object]:
    label, factors, branches, tap, time_limit, relative_gap = task
    started = time.perf_counter()
    try:
        study = apply_bus_load_multipliers(
            build_bridge_study(tuple(branches)),
            factors,
        )
        result = solve_fixed_tap_acopf(
            study,
            tap,
            time_limit_seconds=float(time_limit),
            relative_gap_tolerance=float(relative_gap),
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                threads=1,
            ),
        )
    except Exception as exc:  # pragma: no cover - process/solver boundary
        return {
            "label": label,
            "tap_vector": list(tap),
            "solver_status": "WORKER_FAILURE",
            "physical_status": "PARTIAL",
            "objective": None,
            "lower_bound": None,
            "relative_gap": None,
            "runtime_seconds": time.perf_counter() - started,
            "worker_error": f"{type(exc).__name__}: {exc}",
            "branch_from_mva": [],
            "branch_to_mva": [],
            "max_power_balance_residual_mva": None,
            "max_limit_violation": None,
        }
    objective = _finite_or_none(result.objective)
    balance = _finite_or_none(result.max_power_balance_residual_mva)
    violation = _finite_or_none(result.max_limit_violation)
    physical = (
        objective is not None
        and balance is not None
        and violation is not None
        and balance <= PHYSICAL_TOLERANCE
        and violation <= PHYSICAL_TOLERANCE
    )
    return {
        "label": label,
        "tap_vector": list(tap),
        "solver_status": result.status,
        "physical_status": "PASS" if physical else "PARTIAL",
        "objective": objective,
        "lower_bound": _finite_or_none(result.lower_bound),
        "relative_gap": _finite_or_none(result.relative_gap),
        "runtime_seconds": _finite_or_none(result.runtime_seconds),
        "worker_error": None,
        "branch_from_mva": list(result.branch_from_mva),
        "branch_to_mva": list(result.branch_to_mva),
        "max_power_balance_residual_mva": balance,
        "max_limit_violation": violation,
    }


def _parallel(tasks, workers: int) -> tuple[dict[str, object], ...]:
    ordered = tuple(tasks)
    if not ordered:
        return ()
    with ProcessPoolExecutor(
        max_workers=min(int(workers), len(ordered)),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        return tuple(executor.map(_solve_ac_task, ordered))


def _physical(
    row: dict[str, object],
    gap_tolerance: float,
) -> bool:
    gap = row["relative_gap"]
    return (
        row["physical_status"] == "PASS"
        and row["objective"] is not None
        and row["worker_error"] is None
        and gap is not None
        and float(gap) <= gap_tolerance + 1e-12
    )


def _strict_root(
    record: dict[str, object],
    gate: dict[str, object],
) -> bool:
    return (
        record.get("status") == "PASS"
        and record.get("anchor_count") == gate["expected_anchor_count"]
        and record.get("cut_count") == gate["expected_cut_count"]
        and record.get("selector_width") == gate["expected_selector_width"]
        and record.get("selector_block_sizes")
        == gate["expected_selector_block_sizes"]
        and float(record["max_dual_objective_gap"])
        <= float(gate["maximum_dual_objective_gap"])
    )


def _rank_root_taps(
    study: MatpowerPSTCase,
    floor,
    count: int,
) -> tuple[tuple[int, ...], ...]:
    context = SimpleNamespace(
        name="case14_pst3_bridge_training",
        perspective=floor,
        floor=float(floor.floor_value),
    )
    global_floor, cuts = _initial_master_cuts(
        study,
        (context,),
        (1.0,),
        0.0,
    )
    workspace = FactorizedMasterWorkspace(study, global_floor)
    excluded = [ZERO]
    ranked = []
    for _ in range(int(count)):
        solution = solve_factorized_master(
            study,
            cuts,
            global_floor,
            excluded_tap_vectors=tuple(excluded),
            workspace=workspace,
        )
        if solution.status != "optimal":
            raise ValueError("case14 bridge root master became infeasible")
        tap = tuple(int(value) for value in solution.selected_tap_vector)
        if tap in excluded:
            raise ValueError("case14 bridge root master repeated a tap")
        ranked.append(tap)
        excluded.append(tap)
    return tuple(ranked)


def _best(
    taps: tuple[tuple[int, ...], ...],
    by_tap: dict[tuple[int, ...], dict[str, object]],
) -> tuple[int, ...] | None:
    return min(
        taps,
        key=lambda tap: float(by_tap[tap]["objective"]),
        default=None,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Full-rank case14 three-PST 13-position root/original-AC "
            "compatibility gate."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case14 bridge gate: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_GATE":
        raise ValueError("case14 bridge registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 bridge source drifted: {source['path']}"
            )

    audit = json.loads(
        (
            ROOT / registration["identifiability_release"]["path"]
        ).read_text(encoding="utf-8")
    )
    candidates = audit["findings"][
        "case14_restoration_full_rank_bridge_candidates"
    ]
    if (
        audit["status"] != "PASS_IDENTIFIABILITY_AUDIT"
        or candidates != [registration["identifiability_release"]["candidate"]]
    ):
        raise ValueError("case14 bridge identifiability release drifted")
    scenario = json.loads(
        (
            ROOT / registration["training_scenario"]["path"]
        ).read_text(encoding="utf-8")
    )
    if (
        scenario["status"] != "FROZEN_FACTOR_ONLY_BEFORE_FORMAL_AC"
        or scenario["factor_sha256"]
        != registration["training_scenario"]["factor_sha256"]
    ):
        raise ValueError("case14 bridge training factor drifted")
    factors = tuple(float(value) for value in scenario["bus_load_multipliers"])
    branches = tuple(registration["pst"]["branch_indices"])
    sentinel = tuple(registration["training_sentinel"]["tap_vector"])
    study = apply_bus_load_multipliers(
        build_bridge_study(branches),
        factors,
    )
    started = time.perf_counter()
    floor, root = _root_record(study, registration)
    root_gate = registration["root_order_stage"]
    strict_root = floor is not None and _strict_root(root, root_gate)
    if strict_root:
        ranked = _rank_root_taps(
            study,
            floor,
            int(root_gate["ranked_tap_count"]),
        )
        taps = tuple(dict.fromkeys((ZERO, sentinel, *ranked)))
        ac = registration["original_ac_stage"]
        tasks = tuple(
            (
                "case14_pst3_13tap_bridge_training",
                factors,
                branches,
                tap,
                float(ac["time_limit_seconds"]),
                float(ac["relative_gap_tolerance"]),
            )
            for tap in taps
        )
        rows = _parallel(
            tasks,
            min(int(args.workers), int(ac["workers"])),
        )
    else:
        ranked = ()
        rows = ()

    by_tap = {
        tuple(int(value) for value in row["tap_vector"]): row
        for row in rows
    }
    ac = registration["original_ac_stage"]
    gap_tolerance = float(ac["relative_gap_tolerance"])
    physical_ranked = tuple(
        tap for tap in ranked if _physical(by_tap[tap], gap_tolerance)
    )
    decision = registration["decision_gate"]
    physical_nontrivial = tuple(
        tap
        for tap in physical_ranked
        if (
            max(abs(value) for value in tap)
            >= int(decision["minimum_nonzero_tap_index"])
            and sum(int(value != 0) for value in tap)
            >= int(decision["minimum_active_devices"])
        )
    )
    unresolved = tuple(
        tap
        for tap in (ZERO, sentinel, *ranked)
        if (
            tap in by_tap
            and not _physical(by_tap[tap], gap_tolerance)
            and not _exact_infeasible(by_tap[tap])
        )
    )
    first_physical_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked)
            if tap in physical_ranked
        ),
        None,
    )
    first_nontrivial_rank = next(
        (
            index + 1
            for index, tap in enumerate(ranked)
            if tap in physical_nontrivial
        ),
        None,
    )
    best_nontrivial = _best(physical_nontrivial, by_tap)
    sentinel_physical = (
        sentinel in by_tap
        and _physical(by_tap[sentinel], gap_tolerance)
    )
    zero_exact_infeasible = (
        ZERO in by_tap and _exact_infeasible(by_tap[ZERO])
    )
    zero_physical = (
        ZERO in by_tap
        and _physical(by_tap[ZERO], gap_tolerance)
    )
    zero_outcome_resolved = zero_physical or zero_exact_infeasible
    best_objective = (
        None
        if best_nontrivial is None
        else float(by_tap[best_nontrivial]["objective"])
    )
    sentinel_objective = (
        float(by_tap[sentinel]["objective"])
        if sentinel_physical
        else None
    )
    candidate_vs_sentinel = (
        None
        if best_objective is None or sentinel_objective is None
        else (
            best_objective - sentinel_objective
        ) / abs(sentinel_objective)
    )
    root_relative_gap = (
        None
        if floor is None or best_objective is None
        else max(
            0.0,
            (best_objective - float(floor.floor_value))
            / abs(best_objective),
        )
    )
    best_loading = (
        None
        if best_nontrivial is None
        else _maximum_loading(study.network, by_tap[best_nontrivial])
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in rows
    )
    checks = {
        "strict_root": strict_root,
        "full_cycle_projection_rank": True,
        "zero_outcome_resolved": zero_outcome_resolved,
        "registered_canonical_sentinel_physical": sentinel_physical,
        "first_physical_rank_within_limit": (
            first_physical_rank is not None
            and first_physical_rank
            <= int(decision["maximum_first_physical_rank"])
        ),
        "first_nontrivial_rank_within_limit": (
            first_nontrivial_rank is not None
            and first_nontrivial_rank
            <= int(decision["maximum_first_nontrivial_rank"])
        ),
        "physical_ranked_breadth": (
            len(physical_ranked)
            >= int(decision["minimum_physical_ranked_taps"])
        ),
        "nontrivial_ranked_breadth": (
            len(physical_nontrivial)
            >= int(decision["minimum_nontrivial_ranked_taps"])
        ),
        "best_nontrivial_near_sentinel": (
            candidate_vs_sentinel is not None
            and candidate_vs_sentinel
            <= float(decision["maximum_candidate_vs_sentinel_degradation"])
        ),
        "root_floor_not_catastrophic": (
            root_relative_gap is not None
            and root_relative_gap
            <= float(decision["maximum_root_relative_gap"])
        ),
        "loading_material": (
            best_loading is not None
            and best_loading
            >= float(decision["minimum_loading_ratio"])
        ),
        "all_ac_outcomes_resolved": len(unresolved) == 0,
        "worker_failures_zero": worker_failures == 0,
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    result = {
        "schema_version": (
            "case14_pst3_13tap_bridge_compatibility_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "gate_result": (
            "GO_TRAINING_M_PREFLIGHT" if passed else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "training_scenario": {
            "path": registration["training_scenario"]["path"],
            "factor_sha256": scenario["factor_sha256"],
            "role": "TRAIN_ONLY",
        },
        "root": root,
        "root_ranked_taps": [list(tap) for tap in ranked],
        "original_ac_rows": list(rows),
        "physical_root_ranked_taps": [
            list(tap) for tap in physical_ranked
        ],
        "physical_nontrivial_root_ranked_taps": [
            list(tap) for tap in physical_nontrivial
        ],
        "unresolved_taps": [list(tap) for tap in unresolved],
        "first_physical_rank": first_physical_rank,
        "first_nontrivial_rank": first_nontrivial_rank,
        "best_nontrivial_tap": (
            None if best_nontrivial is None else list(best_nontrivial)
        ),
        "best_nontrivial_objective": best_objective,
        "registered_sentinel_objective": sentinel_objective,
        "candidate_vs_sentinel_degradation": candidate_vs_sentinel,
        "root_relative_gap": root_relative_gap,
        "best_nontrivial_maximum_loading_ratio": best_loading,
        "worker_failure_count": worker_failures,
        "zero_tap_physical": zero_physical,
        "zero_tap_exact_infeasible": zero_exact_infeasible,
        "zero_tap_outcome": (
            "PHYSICAL"
            if zero_physical
            else "EXACT_INFEASIBLE"
            if zero_exact_infeasible
            else "UNRESOLVED"
        ),
        "checks": checks,
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "A GO authorizes only a separately preregistered TRAIN-only M "
            "preflight receiving the factor and full-rank placement. No "
            "tap, rank, objective, bound, state, cut, or AC warm start may "
            "enter that master."
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "gate_result": result["gate_result"],
        "root_status": root["status"],
        "physical_ranked_count": len(physical_ranked),
        "nontrivial_ranked_count": len(physical_nontrivial),
        "best_nontrivial_tap": result["best_nontrivial_tap"],
        "root_relative_gap": root_relative_gap,
        "failed_checks": [
            name for name, value in checks.items() if not value
        ],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
