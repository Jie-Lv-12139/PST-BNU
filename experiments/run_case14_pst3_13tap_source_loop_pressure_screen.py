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

from experiments.case14_dc_congestion_support import solve_dc_opf
from experiments.run_case14_13tap_zero_infeasible_root_order_boundary import (
    _exact_infeasible,
    _maximum_loading,
    _root_record,
)
from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    TAPS,
    ZERO,
    _parallel,
    _physical,
    _rank_root_taps,
    _sha256,
    build_bridge_study,
)
from experiments.run_pst_cycle_identifiability_audit import (
    _cycle_projection,
)
from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
)
from pst_decomp.matpower_uncertainty import apply_bus_load_multipliers
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_source_loop_pressure_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_source_loop_pressure_training_v1.json"
)


def _strict_root(record, gate) -> bool:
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


def _phase_bounds(
    branches: tuple[int, ...],
    tap: tuple[int, ...],
) -> dict[int, tuple[float, float]]:
    return {
        int(branch): (2.5 * int(value), 2.5 * int(value))
        for branch, value in zip(branches, tap)
    }


def _profiles(registration, network) -> tuple[dict[str, object], ...]:
    rows = []
    for family in registration["pressure_families"]:
        profiles = build_structured_pressure_profiles(
            network,
            load_scales=tuple(family["load_scales"]),
            redistribution_amplitudes=tuple(
                family["redistribution_amplitudes"]
            ),
            target_bus_sets=(tuple(family["target_bus_ids"]),),
        )
        if len(profiles) != int(family["profile_count"]):
            raise ValueError(
                f"case14 source-loop profile count drifted: "
                f"{family['family_id']}"
            )
        amplitudes = tuple(
            float(value)
            for value in family["redistribution_amplitudes"]
        )
        for profile in profiles:
            amplitude = next(
                value
                for value in amplitudes
                if f"amp{value:.4f}" in profile.name
            )
            rows.append({
                "profile_id": (
                    f"{family['family_id']}__{profile.name}"
                ),
                "family_id": family["family_id"],
                "target_bus_ids": family["target_bus_ids"],
                "load_scale": float(profile.load_scale),
                "redistribution_amplitude": amplitude,
                "downstream_fixed_taps": family[
                    "downstream_fixed_taps"
                ],
                "bus_load_multipliers": list(
                    profile.bus_load_multipliers
                ),
                "factor_sha256": profile.factor_sha256,
            })
    return tuple(rows)


def _relative_improvement(
    baseline: float,
    candidate: float,
) -> float:
    return (float(baseline) - float(candidate)) / abs(float(baseline))


def _dc_screen(registration, network) -> tuple[
    tuple[dict[str, object], ...],
    int,
]:
    branches = tuple(registration["physical_scope"]["pst_branch_indices"])
    gate = registration["dc_stage"]
    rows = []
    solve_count = 0
    for profile in _profiles(registration, network):
        factors = tuple(profile["bus_load_multipliers"])
        zero = solve_dc_opf(network, factors)
        solve_count += 1
        fixed_rows = []
        downstream = tuple(profile["downstream_fixed_taps"])
        for source_tap in TAPS:
            tap = (int(source_tap), *downstream)
            solution = solve_dc_opf(
                network,
                factors,
                phase_bounds_deg=_phase_bounds(branches, tap),
            )
            solve_count += 1
            if solution.status == "OPTIMAL":
                fixed_rows.append((float(solution.objective), tap, solution))
        best = min(fixed_rows, default=None)
        zero_feasible = zero.status == "OPTIMAL"
        zero_infeasible = zero.status == "INFEASIBLE"
        fixed_feasible = best is not None
        best_objective = None if best is None else best[0]
        best_tap = None if best is None else best[1]
        best_solution = None if best is None else best[2]
        improvement = (
            _relative_improvement(zero.objective, best_objective)
            if zero_feasible and fixed_feasible
            else None
        )
        loading = (
            None
            if best_solution is None
            else float(best_solution.maximum_loading_ratio)
        )
        mode = (
            "ZERO_INFEASIBLE_RESTORATION"
            if zero_infeasible and fixed_feasible
            else "ZERO_FEASIBLE_VALUE"
            if (
                zero_feasible
                and fixed_feasible
                and improvement is not None
                and improvement
                >= float(
                    gate["minimum_zero_feasible_relative_improvement"]
                )
            )
            else "NO_DC_ADMISSION"
        )
        passing = (
            mode != "NO_DC_ADMISSION"
            and loading is not None
            and loading >= float(gate["minimum_fixed_loading_ratio"])
            and best_tap is not None
            and max(abs(value) for value in best_tap)
            >= int(gate["far_tap_minimum_index"])
            and sum(int(value != 0) for value in best_tap)
            >= int(gate["minimum_active_devices"])
        )
        rows.append({
            **profile,
            "zero_dc_status": zero.status,
            "zero_dc_objective": (
                float(zero.objective) if zero_feasible else None
            ),
            "best_fixed_tap": (
                None if best_tap is None else list(best_tap)
            ),
            "best_fixed_dc_objective": best_objective,
            "best_fixed_dc_relative_improvement": improvement,
            "best_fixed_dc_maximum_loading_ratio": loading,
            "dc_admission_mode": mode,
            "dc_admission_pass": passing,
        })
    if solve_count > int(gate["maximum_dc_solve_count"]):
        raise ValueError("case14 source-loop DC budget drifted")
    return tuple(rows), solve_count


def _retained_dc_rows(
    rows: tuple[dict[str, object], ...],
    limit: int,
) -> tuple[dict[str, object], ...]:
    passing = tuple(row for row in rows if row["dc_admission_pass"])
    selected: dict[str, dict[str, object]] = {}

    value_rows = tuple(
        row
        for row in passing
        if row["dc_admission_mode"] == "ZERO_FEASIBLE_VALUE"
    )
    if value_rows:
        row = min(
            value_rows,
            key=lambda value: (
                -float(value["best_fixed_dc_relative_improvement"]),
                -float(value["best_fixed_dc_maximum_loading_ratio"]),
                value["family_id"],
                float(value["load_scale"]),
                float(value["redistribution_amplitude"]),
                tuple(value["best_fixed_tap"]),
                value["factor_sha256"],
            ),
        )
        selected[row["factor_sha256"]] = row

    restoration_rows = tuple(
        row
        for row in passing
        if row["dc_admission_mode"] == "ZERO_INFEASIBLE_RESTORATION"
    )
    if restoration_rows:
        row = min(
            restoration_rows,
            key=lambda value: (
                float(value["load_scale"]),
                float(value["redistribution_amplitude"]),
                -float(value["best_fixed_dc_maximum_loading_ratio"]),
                value["family_id"],
                tuple(value["best_fixed_tap"]),
                value["factor_sha256"],
            ),
        )
        selected[row["factor_sha256"]] = row

    ordered = sorted(
        passing,
        key=lambda value: (
            0
            if value["dc_admission_mode"]
            == "ZERO_INFEASIBLE_RESTORATION"
            else 1,
            -float(value["best_fixed_dc_relative_improvement"] or 0.0),
            -float(value["best_fixed_dc_maximum_loading_ratio"]),
            float(value["load_scale"]),
            float(value["redistribution_amplitude"]),
            value["family_id"],
            tuple(value["best_fixed_tap"]),
            value["factor_sha256"],
        ),
    )
    for row in ordered:
        selected.setdefault(row["factor_sha256"], row)
        if len(selected) >= int(limit):
            break
    return tuple(selected.values())[: int(limit)]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Case14 full-rank source-loop DC/root/original-AC pressure "
            "compatibility screen."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite case14 source-loop screen: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_PRESSURE_SCREEN":
        raise ValueError("case14 source-loop registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 source-loop source drifted: {source['path']}"
            )

    branches = tuple(registration["physical_scope"]["pst_branch_indices"])
    base_study = build_bridge_study(branches)
    projection = _cycle_projection(base_study.network, branches)
    singular = np.linalg.svd(projection, compute_uv=False)
    sigma = min(float(value) for value in singular if value > 1e-9)
    if (
        int(np.linalg.matrix_rank(projection, tol=1e-9)) != 3
        or abs(
            sigma
            - float(
                registration["physical_scope"][
                    "cycle_projection_minimum_singular_value"
                ]
            )
        )
        > 1e-12
    ):
        raise ValueError("case14 source-loop topology drifted")

    started = time.perf_counter()
    dc_rows, dc_solve_count = _dc_screen(
        registration,
        base_study.network,
    )
    retained = _retained_dc_rows(
        dc_rows,
        int(registration["dc_stage"]["retained_candidate_limit"]),
    )
    root_gate = registration["root_order_stage"]
    ac_gate = registration["original_ac_stage"]
    if len(retained) > int(root_gate["maximum_root_count"]):
        raise ValueError("case14 source-loop root budget drifted")

    working = []
    tasks = []
    for index, dc in enumerate(retained, start=1):
        factors = tuple(dc["bus_load_multipliers"])
        study = apply_bus_load_multipliers(
            build_bridge_study(branches),
            factors,
        )
        floor, root = _root_record(study, registration)
        strict = floor is not None and _strict_root(root, root_gate)
        ranked = (
            _rank_root_taps(
                study,
                floor,
                int(root_gate["ranked_tap_count"]),
            )
            if strict
            else ()
        )
        sentinel = tuple(dc["best_fixed_tap"])
        taps = tuple(dict.fromkeys((ZERO, sentinel, *ranked)))
        label = f"case14_source_loop_{index:02d}"
        for tap in taps:
            tasks.append((
                label,
                factors,
                branches,
                tap,
                float(ac_gate["time_limit_seconds"]),
                float(ac_gate["relative_gap_tolerance"]),
            ))
        working.append({
            "label": label,
            "dc": dc,
            "study": study,
            "floor": floor,
            "root": root,
            "strict_root": strict,
            "ranked": ranked,
            "sentinel": sentinel,
            "requested": taps,
        })
    if len(tasks) > int(ac_gate["maximum_total_calls"]):
        raise ValueError("case14 source-loop AC budget drifted")
    ac_rows = _parallel(
        tuple(tasks),
        min(int(args.workers), int(ac_gate["workers"])),
    )
    by_label_tap = {
        (
            str(row["label"]),
            tuple(int(value) for value in row["tap_vector"]),
        ): row
        for row in ac_rows
    }

    decision = registration["decision_gate"]
    gap_tolerance = float(ac_gate["relative_gap_tolerance"])
    profile_records = []
    for item in working:
        label = item["label"]
        ranked = item["ranked"]
        sentinel = item["sentinel"]
        zero = by_label_tap.get((label, ZERO))
        sentinel_row = by_label_tap.get((label, sentinel))
        ranked_rows = tuple(
            by_label_tap[(label, tap)] for tap in ranked
        )
        physical_ranked = tuple(
            tap
            for tap, row in zip(ranked, ranked_rows)
            if _physical(row, gap_tolerance)
        )
        physical_multi_far = tuple(
            tap
            for tap in physical_ranked
            if (
                max(abs(value) for value in tap)
                >= int(decision["far_tap_minimum_index"])
                and sum(int(value != 0) for value in tap)
                >= int(decision["minimum_active_devices"])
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
        best_tap = min(
            physical_ranked,
            key=lambda tap: float(by_label_tap[(label, tap)]["objective"]),
            default=None,
        )
        best_objective = (
            None
            if best_tap is None
            else float(by_label_tap[(label, best_tap)]["objective"])
        )
        sentinel_physical = (
            sentinel_row is not None
            and _physical(sentinel_row, gap_tolerance)
        )
        sentinel_objective = (
            float(sentinel_row["objective"])
            if sentinel_physical
            else None
        )
        best_vs_sentinel = (
            None
            if best_objective is None or sentinel_objective is None
            else (
                best_objective - sentinel_objective
            ) / abs(sentinel_objective)
        )
        zero_physical = (
            zero is not None and _physical(zero, gap_tolerance)
        )
        zero_exact_infeasible = (
            zero is not None and _exact_infeasible(zero)
        )
        zero_outcome_resolved = zero_physical or zero_exact_infeasible
        certified_value = (
            zero_physical
            and best_objective is not None
            and zero["lower_bound"] is not None
            and float(zero["lower_bound"])
            > best_objective
            / (
                1.0
                - float(decision["zero_feasible_certified_improvement"])
            )
        )
        claim_mode = (
            "ZERO_INFEASIBLE_RESTORATION"
            if zero_exact_infeasible and best_objective is not None
            else "ZERO_FEASIBLE_CERTIFIED_VALUE"
            if certified_value
            else "NO_AC_VALUE_OR_RESTORATION"
        )
        root_gap = (
            None
            if item["floor"] is None or best_objective is None
            else max(
                0.0,
                (
                    best_objective
                    - float(item["floor"].floor_value)
                )
                / abs(best_objective),
            )
        )
        best_loading = (
            None
            if best_tap is None
            else _maximum_loading(
                item["study"].network,
                by_label_tap[(label, best_tap)],
            )
        )
        unresolved = tuple(
            tap
            for tap in item["requested"]
            if (
                not _physical(
                    by_label_tap[(label, tap)],
                    gap_tolerance,
                )
                and not _exact_infeasible(
                    by_label_tap[(label, tap)]
                )
            )
        )
        checks = {
            "strict_root": item["strict_root"],
            "zero_outcome_resolved": zero_outcome_resolved,
            "dc_sentinel_original_ac_physical": sentinel_physical,
            "first_physical_rank_within_limit": (
                first_physical_rank is not None
                and first_physical_rank
                <= int(decision["maximum_first_physical_rank"])
            ),
            "physical_root_ranked_breadth": (
                len(physical_ranked)
                >= int(decision["minimum_physical_root_ranked_taps"])
            ),
            "physical_multi_active_far_breadth": (
                len(physical_multi_far)
                >= int(
                    decision["minimum_physical_multi_active_far_taps"]
                )
            ),
            "best_ranked_near_dc_sentinel": (
                best_vs_sentinel is not None
                and best_vs_sentinel
                <= float(
                    decision[
                        "maximum_best_ranked_vs_dc_sentinel_degradation"
                    ]
                )
            ),
            "root_floor_not_catastrophic": (
                root_gap is not None
                and root_gap
                <= float(decision["maximum_root_relative_gap"])
            ),
            "loading_material": (
                best_loading is not None
                and best_loading
                >= float(decision["minimum_loading_ratio"])
            ),
            "physical_value_or_restoration": (
                claim_mode != "NO_AC_VALUE_OR_RESTORATION"
            ),
            "all_ac_outcomes_resolved": len(unresolved) == 0,
            "zero_direct_tap_cost": item["study"].tap_cost(ZERO) == 0.0,
            "cartesian_domain_not_materialized": True,
        }
        profile_records.append({
            "profile_id": item["dc"]["profile_id"],
            "family_id": item["dc"]["family_id"],
            "factor_sha256": item["dc"]["factor_sha256"],
            "bus_load_multipliers": item["dc"]["bus_load_multipliers"],
            "load_scale": item["dc"]["load_scale"],
            "redistribution_amplitude": item["dc"][
                "redistribution_amplitude"
            ],
            "dc_admission_mode": item["dc"]["dc_admission_mode"],
            "dc_sentinel_tap": list(sentinel),
            "root": item["root"],
            "root_ranked_taps": [list(tap) for tap in ranked],
            "original_ac_rows": [
                by_label_tap[(label, tap)]
                for tap in item["requested"]
            ],
            "zero_tap_physical": zero_physical,
            "zero_tap_exact_infeasible": zero_exact_infeasible,
            "zero_tap_outcome": (
                "PHYSICAL"
                if zero_physical
                else "EXACT_INFEASIBLE"
                if zero_exact_infeasible
                else "UNRESOLVED"
            ),
            "physical_root_ranked_taps": [
                list(tap) for tap in physical_ranked
            ],
            "physical_multi_active_far_taps": [
                list(tap) for tap in physical_multi_far
            ],
            "first_physical_rank": first_physical_rank,
            "best_physical_root_ranked_tap": (
                None if best_tap is None else list(best_tap)
            ),
            "best_physical_root_ranked_objective": best_objective,
            "best_ranked_vs_dc_sentinel_degradation": best_vs_sentinel,
            "root_relative_gap": root_gap,
            "best_ranked_maximum_loading_ratio": best_loading,
            "claim_mode": claim_mode,
            "unresolved_taps": [list(tap) for tap in unresolved],
            "checks": checks,
            "profile_pass": all(checks.values()),
        })

    passing = tuple(
        row for row in profile_records if row["profile_pass"]
    )
    selected = min(
        passing,
        key=lambda row: (
            0
            if row["claim_mode"] == "ZERO_INFEASIBLE_RESTORATION"
            else 1,
            float(row["load_scale"]),
            float(row["redistribution_amplitude"]),
            float(row["root_relative_gap"]),
            row["family_id"],
            row["factor_sha256"],
        ),
        default=None,
    )
    worker_failures = sum(
        row["worker_error"] is not None for row in ac_rows
    )
    result = {
        "schema_version": (
            "case14_pst3_13tap_source_loop_pressure_training_v1"
        ),
        "status": "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        "screen_result": (
            "GO_INDEPENDENT_FORMAL_GATE_PREREGISTRATION"
            if selected is not None and worker_failures == 0
            else "NO_GO"
        ),
        "research_question": registration["research_question"],
        "physical_scope": registration["physical_scope"],
        "pst": registration["pst"],
        "pressure_families": registration["pressure_families"],
        "dc_profile_records": list(dc_rows),
        "dc_solve_count": dc_solve_count,
        "retained_dc_profiles": [
            {
                "profile_id": row["profile_id"],
                "family_id": row["family_id"],
                "factor_sha256": row["factor_sha256"],
                "dc_admission_mode": row["dc_admission_mode"],
                "best_fixed_tap": row["best_fixed_tap"],
            }
            for row in retained
        ],
        "profile_records": profile_records,
        "selected_profile": (
            None
            if selected is None
            else {
                "profile_id": selected["profile_id"],
                "family_id": selected["family_id"],
                "factor_sha256": selected["factor_sha256"],
                "bus_load_multipliers": selected[
                    "bus_load_multipliers"
                ],
                "claim_mode": selected["claim_mode"],
                "role": "TRAIN_ANCHOR_ONLY_NOT_FORMAL_TRUTH",
            }
        ),
        "strict_root_count": sum(
            row["checks"]["strict_root"] for row in profile_records
        ),
        "original_ac_call_count": len(ac_rows),
        "worker_failure_count": worker_failures,
        "cartesian_domain_materialized": False,
        "master_called": False,
        "b2_called": False,
        "information_firewall": registration["information_firewall"],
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
        "screen_result": result["screen_result"],
        "dc_solve_count": dc_solve_count,
        "dc_passing_count": sum(
            row["dc_admission_pass"] for row in dc_rows
        ),
        "retained_dc_count": len(retained),
        "strict_root_count": result["strict_root_count"],
        "original_ac_call_count": result["original_ac_call_count"],
        "worker_failure_count": worker_failures,
        "selected_profile": result["selected_profile"],
        "profile_summary": [
            {
                "profile_id": row["profile_id"],
                "claim_mode": row["claim_mode"],
                "physical_ranked_count": len(
                    row["physical_root_ranked_taps"]
                ),
                "root_gap": row["root_relative_gap"],
                "pass": row["profile_pass"],
                "failed_checks": [
                    name
                    for name, value in row["checks"].items()
                    if not value
                ],
            }
            for row in profile_records
        ],
        "wall_seconds": result["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if result["screen_result"].startswith("GO_") else 2


if __name__ == "__main__":
    raise SystemExit(main())
