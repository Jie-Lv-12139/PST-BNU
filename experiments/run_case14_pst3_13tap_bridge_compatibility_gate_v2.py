#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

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
from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    ZERO,
    _best,
    _parallel,
    _physical,
    _rank_root_taps,
    _sha256,
    _strict_root,
    build_bridge_study,
)
from experiments.run_pst_cycle_identifiability_audit import (
    _cycle_projection,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_v2_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_bridge_compatibility_training_v2.json"
)


def _validate_basis_release(
    registration: dict[str, object],
) -> dict[str, object]:
    release = registration["basis_release"]
    audit = json.loads(
        (ROOT / release["audit_path"]).read_text(encoding="utf-8")
    )
    parent = next(
        row
        for row in audit["records"]
        if row["label"] == release["parent_record_label"]
    )
    if (
        audit["status"] != "PASS_IDENTIFIABILITY_AUDIT"
        or parent["pst_branch_indices"]
        != release["parent_pst_branch_indices"]
        or parent["cycle_projection_rank"]
        != release["parent_cycle_projection_rank"]
        or parent["canonical_tap"] != release["parent_canonical_tap"]
    ):
        raise ValueError("case14 V2 parent basis release drifted")

    network = build_bridge_study(
        tuple(registration["pst"]["branch_indices"])
    ).network
    parent_branches = tuple(release["parent_pst_branch_indices"])
    observed_subsets = []
    for removed in range(len(parent_branches)):
        subset = (
            parent_branches[:removed]
            + parent_branches[removed + 1 :]
        )
        rank = int(
            np.linalg.matrix_rank(
                _cycle_projection(network, subset),
                tol=1e-9,
            )
        )
        observed_subsets.append({
            "removed_device_index": removed,
            "pst_branch_indices": list(subset),
            "cycle_projection_rank": rank,
        })
    expected_subsets = [
        {
            "removed_device_index": row["removed_device_index"],
            "pst_branch_indices": row["pst_branch_indices"],
            "cycle_projection_rank": row["cycle_projection_rank"],
        }
        for row in release["three_branch_subsets"]
    ]
    if observed_subsets != expected_subsets:
        raise ValueError("case14 V2 exhaustive basis ranks drifted")

    parent_projection = _cycle_projection(network, parent_branches)
    target_branches = tuple(release["target_pst_branch_indices"])
    target_projection = _cycle_projection(network, target_branches)
    parent_effect = parent_projection @ np.asarray(
        release["parent_canonical_tap"],
        dtype=float,
    )
    target_effect = target_projection @ np.asarray(
        release["target_tap_vector"],
        dtype=float,
    )
    residual = float(np.max(np.abs(parent_effect - target_effect)))
    if residual > float(
        release["maximum_projection_equivalence_residual"]
    ):
        raise ValueError("case14 V2 target basis lost physical equivalence")
    return {
        "observed_three_branch_subsets": observed_subsets,
        "target_projection_equivalence_residual": residual,
        "target_is_final_untested_full_rank_basis": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Final equivalent-basis case14 three-PST 13-position "
            "root/original-AC compatibility gate."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case14 bridge V2 gate: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_GATE":
        raise ValueError("case14 bridge V2 registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 bridge V2 source drifted: {source['path']}"
            )
    basis_validation = _validate_basis_release(registration)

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
        raise ValueError("case14 bridge V2 training factor drifted")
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
                "case14_pst3_13tap_bridge_training_v2",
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
    requested_taps = (ZERO, sentinel, *ranked)
    unresolved = tuple(
        tap
        for tap in requested_taps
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
        ZERO in by_tap and _physical(by_tap[ZERO], gap_tolerance)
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
        "final_equivalent_basis_audited": basis_validation[
            "target_is_final_untested_full_rank_basis"
        ],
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
            "case14_pst3_13tap_bridge_compatibility_training_v2"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "gate_result": (
            "GO_TRAINING_M_PREFLIGHT"
            if passed
            else "NO_GO_FINAL_EQUIVALENT_BASIS"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "basis_release_validation": basis_validation,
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
            "enter that master. A NO_GO closes further basis checks on the "
            "parent placement."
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
