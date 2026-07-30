#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from experiments.case14_ac_sensitivity_support import parallel_ac_diagnostics
from experiments.case14_dc_congestion_support import (
    solve_dc_opf,
    total_preserving_transfer,
)
from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas import (
    _strict_root,
)
from experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas_v2 import (
    _production_rank_root_master_taps,
)
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    ZERO,
    _exact_infeasible,
    _maximum_loading,
    _physical,
    _root_record,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    load_case14_network,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_bus3_corridor_alignment_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_bus3_corridor_alignment_training_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )


def _profile_factors(
    network,
    *,
    total_scale: float,
    transfer_share: float,
) -> tuple[float, ...]:
    transfer = total_preserving_transfer(
        network,
        recipient_buses=(3,),
        transfer_share=transfer_share,
    )
    return tuple(float(total_scale) * value for value in transfer)


def _dc_record(solution) -> dict[str, object]:
    return {
        "status": solution.status,
        "objective": solution.objective,
        "generation_mw": list(solution.generation_mw),
        "pst_shift_deg": [list(row) for row in solution.pst_shift_deg],
        "maximum_loading_ratio": solution.maximum_loading_ratio,
        "balance_residual_mw": solution.balance_residual_mw,
    }


def _candidate_order(records, limit_per_class: int):
    zero_infeasible = sorted(
        (
            record
            for record in records
            if record["root_face_dc"]["status"] == "OPTIMAL"
            and record["zero_dc"]["status"] == "INFEASIBLE"
        ),
        key=lambda record: (
            -float(record["root_face_dc"]["maximum_loading_ratio"]),
            float(record["total_scale"]),
            float(record["transfer_share"]),
        ),
    )
    zero_feasible = sorted(
        (
            record
            for record in records
            if record["root_face_dc"]["status"] == "OPTIMAL"
            and record["zero_dc"]["status"] == "OPTIMAL"
            and record["dc_root_face_benefit"] is not None
            and float(record["dc_root_face_benefit"]) > 0.0
        ),
        key=lambda record: (
            -float(record["dc_root_face_benefit"]),
            -float(record["root_face_dc"]["maximum_loading_ratio"]),
            float(record["total_scale"]),
            float(record["transfer_share"]),
        ),
    )
    selected = []
    selected_names = set()
    for pool in (zero_infeasible, zero_feasible):
        for record in pool[:limit_per_class]:
            if record["profile_name"] not in selected_names:
                selected.append(record)
                selected_names.add(record["profile_name"])
    return tuple(selected)


def _best_by_objective(taps, rows):
    return (
        min(taps, key=lambda tap: float(rows[tap]["objective"]))
        if taps
        else None
    )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Design a case14 bus-3 corridor transfer that aligns original "
            "AC feasibility with the unchanged perspective-root master basin."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite bus-3 alignment result: {output}"
        )

    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_TRAINING_FUNNEL":
        raise ValueError("case14 bus-3 alignment registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")

    network = load_case14_network()
    pst = registration["pst"]
    branches = tuple(int(value) for value in pst["branch_indices"])
    root_face = tuple(int(value) for value in pst["root_aligned_far_tap"])
    inward = tuple(int(value) for value in pst["inward_tap"])
    if (
        branches != (0, 1, 2, 7)
        or root_face != (0, 0, -6, 0)
        or inward != (0, 0, -3, 0)
    ):
        raise ValueError("case14 bus-3 corridor identity drifted")

    grid = registration["training_grid"]
    dc_records = []
    fixed_zero = {
        branch: (0.0, 0.0)
        for branch in branches
    }
    fixed_root = dict(fixed_zero)
    fixed_root[branches[2]] = (
        float(root_face[2]) * float(pst["step_degrees"]),
        float(root_face[2]) * float(pst["step_degrees"]),
    )
    started = time.perf_counter()
    for total_scale in grid["total_scales"]:
        for transfer_share in grid["transfer_shares"]:
            factors = _profile_factors(
                network,
                total_scale=float(total_scale),
                transfer_share=float(transfer_share),
            )
            zero_dc = solve_dc_opf(
                network,
                factors,
                phase_bounds_deg=fixed_zero,
            )
            root_dc = solve_dc_opf(
                network,
                factors,
                phase_bounds_deg=fixed_root,
            )
            benefit = (
                (
                    float(zero_dc.objective) - float(root_dc.objective)
                )
                / abs(float(zero_dc.objective))
                if zero_dc.objective is not None
                and root_dc.objective is not None
                and abs(float(zero_dc.objective)) > 1e-12
                else None
            )
            dc_records.append({
                "profile_name": (
                    f"bus3_corridor_s{float(total_scale):.2f}"
                    f"_r{float(transfer_share):.2f}"
                ),
                "total_scale": float(total_scale),
                "transfer_share": float(transfer_share),
                "bus_load_multipliers": list(factors),
                "zero_dc": _dc_record(zero_dc),
                "root_face_dc": _dc_record(root_dc),
                "dc_root_face_benefit": benefit,
            })

    selected_dc = _candidate_order(
        dc_records,
        int(registration["dc_stage"]["maximum_per_zero_class"]),
    )
    root_gate = registration["root_order_stage"]
    candidate_records = []
    ranked_by_profile = {}
    for dc_record in selected_dc:
        factors = tuple(
            float(value) for value in dc_record["bus_load_multipliers"]
        )
        study = apply_bus_load_multipliers(
            build_case14_study(branches),
            factors,
        )
        floor, root = _root_record(study, registration)
        strict = floor is not None and _strict_root(root, root_gate)
        ranked = (
            _production_rank_root_master_taps(
                study,
                floor,
                int(root_gate["ranked_tap_count"]),
            )
            if strict
            else ()
        )
        ranked_by_profile[dc_record["profile_name"]] = ranked
        candidate_records.append({
            "profile_name": dc_record["profile_name"],
            "total_scale": dc_record["total_scale"],
            "transfer_share": dc_record["transfer_share"],
            "bus_load_multipliers": dc_record["bus_load_multipliers"],
            "dc_zero_status": dc_record["zero_dc"]["status"],
            "dc_root_face_benefit": dc_record["dc_root_face_benefit"],
            "order1_root": {**root, "strict_pass": strict},
            "root_ranked_taps": [list(tap) for tap in ranked],
        })

    solver = registration["solver"]
    strict_candidates = tuple(
        record
        for record in candidate_records
        if record["order1_root"]["strict_pass"]
    )
    tasks = []
    for record in strict_candidates:
        factors = tuple(
            float(value) for value in record["bus_load_multipliers"]
        )
        ranked = ranked_by_profile[record["profile_name"]]
        taps = tuple(dict.fromkeys((ZERO, root_face, inward, *ranked)))
        tasks.extend(
            (
                record["profile_name"],
                factors,
                branches,
                tap,
                float(solver["time_limit_seconds"]),
                float(solver["relative_gap_tolerance"]),
            )
            for tap in taps
        )
    ac_rows = parallel_ac_diagnostics(
        tuple(tasks),
        min(int(args.workers), int(solver["workers"])),
    )
    ac_by_profile_tap = {
        (
            str(row["profile_name"]),
            tuple(int(value) for value in row["tap_vector"]),
        ): row
        for row in ac_rows
    }

    gap_tolerance = float(solver["relative_gap_tolerance"])
    gate = registration["decision_gate"]
    profile_assessments = []
    for record in candidate_records:
        name = record["profile_name"]
        ranked = ranked_by_profile[name]
        if not record["order1_root"]["strict_pass"]:
            profile_assessments.append({
                **record,
                "ac_status": "NOT_RUN_NONSTRICT_ROOT",
                "checks": {"strict_root": False},
                "pass": False,
            })
            continue
        rows = {
            tap: ac_by_profile_tap[(name, tap)]
            for tap in tuple(dict.fromkeys((ZERO, root_face, inward, *ranked)))
        }
        physical_ranked = tuple(
            tap for tap in ranked if _physical(rows[tap], gap_tolerance)
        )
        physical_near = tuple(
            tap
            for tap in physical_ranked
            if max(abs(value) for value in tap) < 4
        )
        physical_far = tuple(
            tap
            for tap in physical_ranked
            if max(abs(value) for value in tap) >= 4
        )
        first_physical_rank = next(
            (
                index + 1
                for index, tap in enumerate(ranked)
                if tap in physical_ranked
            ),
            None,
        )
        best_far = _best_by_objective(physical_far, rows)
        best_near = _best_by_objective(physical_near, rows)
        zero_physical = _physical(rows[ZERO], gap_tolerance)
        zero_infeasible = _exact_infeasible(rows[ZERO])
        comparator_tap = ZERO if zero_physical else best_near
        observed_advantage = None
        conservative_margin = None
        required_advantage = (
            float(gate["minimum_far_over_zero_advantage"])
            if zero_physical
            else float(gate["minimum_far_over_near_advantage"])
        )
        if best_far is not None and comparator_tap is not None:
            comparator_objective = float(rows[comparator_tap]["objective"])
            far_objective = float(rows[best_far]["objective"])
            observed_advantage = (
                comparator_objective - far_objective
            ) / abs(comparator_objective)
            comparator_lower_bounds = (
                (float(rows[ZERO]["lower_bound"]),)
                if zero_physical and rows[ZERO]["lower_bound"] is not None
                else tuple(
                    float(rows[tap]["lower_bound"])
                    for tap in physical_near
                    if rows[tap]["lower_bound"] is not None
                )
            )
            if (
                comparator_lower_bounds
                and len(comparator_lower_bounds)
                == (1 if zero_physical else len(physical_near))
            ):
                conservative_margin = (
                    min(comparator_lower_bounds) - far_objective
                )
        best_far_loading = (
            _maximum_loading(network, rows[best_far])
            if best_far is not None
            else None
        )
        checks = {
            "strict_root": True,
            "zero_resolved": zero_physical or zero_infeasible,
            "root_face_physical": _physical(
                rows[root_face],
                gap_tolerance,
            ),
            "first_physical_rank_within_limit": (
                first_physical_rank is not None
                and first_physical_rank
                <= int(gate["maximum_first_physical_rank"])
            ),
            "physical_ranked_breadth": len(physical_ranked)
            >= int(gate["minimum_physical_ranked_taps"]),
            "physical_far_exists": best_far is not None,
            "comparator_exists": comparator_tap is not None,
            "observed_advantage": (
                observed_advantage is not None
                and observed_advantage >= required_advantage
            ),
            "solver_backed_advantage": (
                conservative_margin is not None
                and conservative_margin > 0.0
            ),
            "far_loading_material": (
                best_far_loading is not None
                and best_far_loading
                >= float(gate["minimum_far_loading_ratio"])
            ),
            "worker_failures_zero": all(
                row["worker_error"] is None for row in rows.values()
            ),
        }
        profile_assessments.append({
            **record,
            "ac_status": "COMPLETE",
            "zero_physical": zero_physical,
            "zero_exact_infeasible": zero_infeasible,
            "root_face_ac": rows[root_face],
            "inward_ac": rows[inward],
            "root_ranked_ac_rows": [rows[tap] for tap in ranked],
            "physical_root_ranked_taps": [
                list(tap) for tap in physical_ranked
            ],
            "physical_near_taps": [list(tap) for tap in physical_near],
            "physical_far_taps": [list(tap) for tap in physical_far],
            "first_physical_rank": first_physical_rank,
            "best_far_tap": None if best_far is None else list(best_far),
            "comparator_tap": (
                None if comparator_tap is None else list(comparator_tap)
            ),
            "observed_advantage": observed_advantage,
            "required_advantage": required_advantage,
            "conservative_comparator_lower_minus_far_upper": (
                conservative_margin
            ),
            "best_far_maximum_loading_ratio": best_far_loading,
            "checks": checks,
            "pass": all(checks.values()),
        })

    passing = tuple(
        record for record in profile_assessments if record["pass"]
    )
    passing = tuple(sorted(
        passing,
        key=lambda record: (
            float(record["total_scale"]),
            float(record["transfer_share"]),
        ),
    ))
    selected = passing[0] if passing else None
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    result = {
        "schema_version": "case14_13tap_bus3_corridor_alignment_training_v1",
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_SCENARIO_PREREGISTRATION"
            if selected is not None
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": pst,
        "training_grid": grid,
        "dc_records": dc_records,
        "dc_selected_profiles": [
            record["profile_name"] for record in selected_dc
        ],
        "profile_assessments": profile_assessments,
        "selected_profile": selected,
        "worker_failure_count": worker_failures,
        "noncartesian_check": {
            "analytical_size": pst["cartesian_size_metadata_only"],
            "cartesian_domain_materialized": False,
            "maximum_dc_solves": registration["dc_stage"][
                "maximum_dc_solves"
            ],
            "maximum_root_anchor_solves": registration["root_order_stage"][
                "maximum_root_anchor_solves"
            ],
            "maximum_original_ac_calls": registration["solver"][
                "maximum_original_ac_calls"
            ],
        },
        "information_firewall": registration["information_firewall"],
        "authorization": (
            "A PASS authorizes only a separately preregistered held-out "
            "factor-only formal scenario and unchanged original-AC/order-two "
            "gate. No training tap, rank, objective, bound, state, or cut "
            "may enter M."
        ),
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "wall_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
    }
    _write(output, result)
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "screen_result": result["screen_result"],
        "dc_selected_profiles": result["dc_selected_profiles"],
        "strict_root_profiles": [
            record["profile_name"] for record in strict_candidates
        ],
        "passing_profiles": [
            record["profile_name"] for record in passing
        ],
        "selected_profile": (
            None if selected is None else selected["profile_name"]
        ),
        "worker_failure_count": worker_failures,
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if selected is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
