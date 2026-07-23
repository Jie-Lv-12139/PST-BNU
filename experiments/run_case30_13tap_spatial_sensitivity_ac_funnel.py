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
    _best_physical,
    _build_study,
    _mechanism,
    _parallel,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_spatial_sensitivity_ac_funnel_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_spatial_sensitivity_ac_funnel_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 spatial sensitivity funnel is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 sensitivity input drifted: {item['path']}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 spatial sensitivity runner drifted")
    prior = json.loads(
        (ROOT / registration["no_go_provenance"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    if prior["screen_result"] != "NO_GO":
        raise ValueError("case30 scalar pressure provenance is not NO_GO")
    return registration, hashlib.sha256(raw).hexdigest()


def _compact(row):
    omitted = {
        "pg_mw",
        "qg_mvar",
        "vm",
        "va_deg",
        "branch_from_mva",
        "branch_to_mva",
    }
    return {key: value for key, value in row.items() if key not in omitted}


def _transfer_factors(network, source_factors, recipient_bus_id, shift_mw):
    loads = tuple(
        float(bus.pd_mw) * float(factor)
        for bus, factor in zip(network.buses, source_factors)
    )
    recipient = next(
        index for index, bus in enumerate(network.buses)
        if bus.bus_id == int(recipient_bus_id)
    )
    if loads[recipient] <= 0.0:
        raise ValueError("recipient must be a load bus")
    donor_total = sum(
        value for index, value in enumerate(loads)
        if index != recipient and value > 0.0
    )
    shift = float(shift_mw)
    if shift < 0.0 or shift >= donor_total:
        raise ValueError("invalid pro-rata load transfer")
    factors = list(float(value) for value in source_factors)
    for index, (bus, load) in enumerate(zip(network.buses, loads)):
        if bus.pd_mw <= 0.0:
            continue
        if index == recipient:
            new_load = load + shift
        else:
            new_load = load * (1.0 - shift / donor_total)
        factors[index] = new_load / float(bus.pd_mw)
    return tuple(factors)


def _factor_record(study, factors, role, name, configuration):
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role=role,
        scenario_names=(name,),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_spatial_sensitivity_ac_funnel_v1",
        generator_configuration=configuration,
    )
    row = scenario_set.scenarios[0]
    return {
        "name": row.name,
        "factor_sha256": row.factor_sha256,
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "bus_load_multipliers": list(row.bus_load_multipliers),
    }


def _tagged_parallel(specifications, workers):
    tasks = tuple(row[0] for row in specifications)
    tags = tuple(row[1] for row in specifications)
    solved = _parallel(tasks, workers)
    tagged = []
    for row, tag in zip(solved, tags):
        item = dict(row)
        item.update(tag)
        tagged.append(item)
    return tuple(tagged)


def _relative_gain(reference, candidate):
    return (
        float(reference["objective"]) - float(candidate["objective"])
    ) / abs(float(reference["objective"]))


def _fixed_pair(rows, far_tap, inner_tap):
    far = _best_physical(
        row for row in rows if tuple(row["tap_vector"]) == far_tap
    )
    inner = _best_physical(
        row for row in rows if tuple(row["tap_vector"]) == inner_tap
    )
    return far, inner


def _run_funnel(physical, registration):
    network = physical.study.network
    study = _build_study(network, PAIR)
    source = physical.scenarios.scenarios[
        int(registration["source_profile"]["source_index"])
    ]
    if source.factor_sha256 != registration["source_profile"]["factor_sha256"]:
        raise ValueError("case30 sensitivity source profile drifted")
    source_factors = tuple(source.bus_load_multipliers)
    total_load = sum(bus.pd_mw for bus in network.buses)
    far_tap = tuple(registration["fixed_tap_contrast"]["far_tap"])
    inner_tap = tuple(registration["fixed_tap_contrast"]["inner_tap"])
    config = registration["ac_screen"]

    baseline_specifications = tuple(
        ((
            "sensitivity_baseline",
            source_factors,
            PAIR,
            tap,
            config["sensitivity_time_limit_seconds"],
            config["relative_gap_tolerance"],
            None,
        ), {"stage": "baseline"})
        for tap in (far_tap, inner_tap)
    )
    baseline_rows = _tagged_parallel(
        baseline_specifications,
        config["workers"],
    )
    baseline_far, baseline_inner = _fixed_pair(
        baseline_rows,
        far_tap,
        inner_tap,
    )
    if baseline_far is None or baseline_inner is None:
        return {
            "status": "BASELINE_FIXED_TAP_FAILURE",
            "worker_failure_count": sum(
                row["worker_error"] is not None for row in baseline_rows
            ),
            "baseline_rows": [_compact(row) for row in baseline_rows],
        }
    baseline_contrast = (
        float(baseline_far["objective"]) - float(baseline_inner["objective"])
    )

    bump_mw = float(registration["sensitivity_design"]["bump_mw"])
    load_bus_ids = tuple(
        bus.bus_id for bus in network.buses if bus.pd_mw > 0.0
    )
    sensitivity_records = []
    sensitivity_specifications = []
    factor_by_bus = {}
    for bus_id in load_bus_ids:
        factors = _transfer_factors(network, source_factors, bus_id, bump_mw)
        factor_by_bus[bus_id] = factors
        for tap in (far_tap, inner_tap):
            sensitivity_specifications.append(((
                f"sensitivity_bus_{bus_id}",
                factors,
                PAIR,
                tap,
                config["sensitivity_time_limit_seconds"],
                config["relative_gap_tolerance"],
                None,
            ), {"stage": "sensitivity", "recipient_bus_id": bus_id}))
    sensitivity_rows = _tagged_parallel(
        tuple(sensitivity_specifications),
        config["workers"],
    )
    for bus_id in load_bus_ids:
        rows = tuple(
            row for row in sensitivity_rows
            if row["recipient_bus_id"] == bus_id
        )
        far, inner = _fixed_pair(rows, far_tap, inner_tap)
        if far is None or inner is None:
            continue
        contrast = float(far["objective"]) - float(inner["objective"])
        sensitivity_records.append({
            "recipient_bus_id": bus_id,
            "factor_sha256": _factor_record(
                study,
                factor_by_bus[bus_id],
                "TRAIN",
                f"sensitivity_bus_{bus_id}",
                {"recipient_bus_id": bus_id, "shift_mw": bump_mw},
            )["factor_sha256"],
            "far_row": _compact(far),
            "inner_row": _compact(inner),
            "far_minus_inner_objective": contrast,
            "contrast_directional_slope_per_mw": (
                contrast - baseline_contrast
            ) / bump_mw,
        })
    sensitivity_records.sort(key=lambda row: (
        row["contrast_directional_slope_per_mw"],
        row["recipient_bus_id"],
    ))
    if not sensitivity_records:
        return {
            "status": "NO_PHYSICAL_SENSITIVITY_ROW",
            "worker_failure_count": sum(
                row["worker_error"] is not None
                for row in (*baseline_rows, *sensitivity_rows)
            ),
            "baseline_rows": [_compact(row) for row in baseline_rows],
            "sensitivity_rows": [],
        }
    selected_bus = int(sensitivity_records[0]["recipient_bus_id"])

    share_rows = []
    share_specifications = []
    factor_record_by_share = {}
    for share in registration["transfer_candidates"]["total_load_shares"]:
        shift_mw = float(share) * total_load
        factors = _transfer_factors(
            network,
            source_factors,
            selected_bus,
            shift_mw,
        )
        factor_record_by_share[float(share)] = _factor_record(
            study,
            factors,
            "TRAIN",
            f"transfer_bus_{selected_bus}_share_{float(share):.2f}",
            {
                "recipient_bus_id": selected_bus,
                "total_load_share": float(share),
                "shift_mw": shift_mw,
            },
        )
        for tap in ((0, 0), far_tap, inner_tap):
            share_specifications.append(((
                f"transfer_share_{float(share):.2f}",
                factors,
                PAIR,
                tap,
                config["confirmation_time_limit_seconds"],
                config["relative_gap_tolerance"],
                None,
            ), {
                "stage": "transfer_confirmation",
                "total_load_share": float(share),
                "recipient_bus_id": selected_bus,
            }))
    share_solutions = _tagged_parallel(
        tuple(share_specifications),
        config["workers"],
    )
    gates = registration["training_acceptance"]
    for share in registration["transfer_candidates"]["total_load_shares"]:
        share = float(share)
        rows = tuple(
            row for row in share_solutions
            if row["total_load_share"] == share
        )
        zero = _best_physical(
            row for row in rows if tuple(row["tap_vector"]) == (0, 0)
        )
        far, inner = _fixed_pair(rows, far_tap, inner_tap)
        if zero is None or far is None or inner is None:
            continue
        improvement = _relative_gain(zero, far)
        margin = _relative_gain(inner, far)
        share_rows.append({
            "total_load_share": share,
            "shift_mw": share * total_load,
            "factor_record": factor_record_by_share[share],
            "zero_row": zero,
            "far_row": far,
            "inner_row": inner,
            "zero_to_far_improvement": improvement,
            "far_over_inner_margin": margin,
            "fixed_contrast_gate_pass": (
                improvement >= float(gates["minimum_relative_improvement"])
                and margin >= float(
                    gates["minimum_fixed_far_over_inner_margin"]
                )
            ),
        })
    share_rows.sort(key=lambda row: (
        not row["fixed_contrast_gate_pass"],
        -row["far_over_inner_margin"],
        -row["zero_to_far_improvement"],
        row["total_load_share"],
    ))
    fixed_pass = tuple(
        row for row in share_rows if row["fixed_contrast_gate_pass"]
    )
    selected_share = None if not fixed_pass else fixed_pass[0]

    probe_rows = ()
    selected_probe = None
    if selected_share is not None:
        factors = tuple(
            selected_share["factor_record"]["bus_load_multipliers"]
        )
        probe_specifications = tuple(
            ((
                "selected_transfer_probe",
                factors,
                PAIR,
                tuple(tap),
                config["probe_time_limit_seconds"],
                config["relative_gap_tolerance"],
                selected_share["zero_row"],
            ), {
                "stage": "selected_transfer_probe",
                "total_load_share": selected_share["total_load_share"],
                "recipient_bus_id": selected_bus,
            })
            for tap in config["probe_tap_vectors"]
        )
        probe_rows = _tagged_parallel(
            probe_specifications,
            config["workers"],
        )
        best_far = _best_physical(
            row for row in probe_rows
            if max(abs(value) for value in row["tap_vector"]) >= 4
        )
        best_inner = _best_physical(
            row for row in probe_rows
            if max(abs(value) for value in row["tap_vector"]) <= 3
        )
        if best_far is not None and best_inner is not None:
            mechanism = _mechanism(
                selected_share["zero_row"],
                best_far,
                network,
            )
            margin = _relative_gain(best_inner, best_far)
            improvement = _relative_gain(selected_share["zero_row"], best_far)
            selected_probe = {
                "recipient_bus_id": selected_bus,
                "total_load_share": selected_share["total_load_share"],
                "factor_record": selected_share["factor_record"],
                "zero_row": selected_share["zero_row"],
                "best_far_row": best_far,
                "best_inner_row": best_inner,
                "zero_to_far_improvement": improvement,
                "far_over_inner_margin": margin,
                "mechanism": mechanism,
                "ac_gate_pass": (
                    max(abs(value) for value in best_far["tap_vector"])
                    >= int(gates["far_tap_minimum_index"])
                    and improvement
                    >= float(gates["minimum_relative_improvement"])
                    and margin
                    >= float(gates["minimum_sampled_far_over_inner_margin"])
                    and mechanism["cheap_bus1_generation_change_mw"]
                    >= float(gates["minimum_cheap_generation_increase_mw"])
                    and mechanism["expensive_bus2_generation_change_mw"]
                    <= -float(gates["minimum_expensive_generation_decrease_mw"])
                    and mechanism["maximum_top_branch_flow_change_mva"]
                    >= float(gates["minimum_top_branch_flow_change_mva"])
                ),
            }

    all_solutions = (
        *baseline_rows,
        *sensitivity_rows,
        *share_solutions,
        *probe_rows,
    )
    return {
        "status": "COMPLETE_AC_TRAINING_FUNNEL",
        "source_profile_name": source.name,
        "source_factor_sha256": source.factor_sha256,
        "pst_branch_indices": list(PAIR),
        "baseline_far_minus_inner_objective": baseline_contrast,
        "baseline_rows": [_compact(row) for row in baseline_rows],
        "sensitivity_bump_mw": bump_mw,
        "sensitivity_rows": sensitivity_records,
        "selected_recipient_bus_id": selected_bus,
        "transfer_confirmation_rows": [
            {
                **{key: value for key, value in row.items()
                   if key not in {"zero_row", "far_row", "inner_row"}},
                "zero_row": _compact(row["zero_row"]),
                "far_row": _compact(row["far_row"]),
                "inner_row": _compact(row["inner_row"]),
            }
            for row in share_rows
        ],
        "selected_probe": selected_probe,
        "probe_rows": [_compact(row) for row in probe_rows],
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in all_solutions
        ),
        "load_bus_count": len(load_bus_ids),
        "distinct_probe_tap_count": len(
            frozenset(tuple(tap) for tap in config["probe_tap_vectors"])
        ),
        "analytical_cartesian_count": 169,
    }


def _render(record):
    funnel = record["ac_funnel"]
    selected = funnel.get("selected_probe")
    return "\n".join((
        "# Case30 13-Position Spatial-Sensitivity AC Funnel",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Selected recipient bus: `{funnel.get('selected_recipient_bus_id')}`",
        f"Selected transfer share: `{None if selected is None else selected['total_load_share']}`",
        f"Worker failures: `{funnel['worker_failure_count']}`",
        "",
        "This is adaptive TRAIN case design under a frozen sensitivity rule.",
        "It does not run M or prove a far optimum. GO authorizes one separate",
        "unchanged-V4 M preflight only.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 sensitivity funnel")
    registration, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    started = time.perf_counter()
    funnel = _run_funnel(physical, registration)
    selected = funnel.get("selected_probe")
    passed = (
        funnel.get("status") == "COMPLETE_AC_TRAINING_FUNNEL"
        and funnel.get("worker_failure_count") == 0
        and selected is not None
        and selected["ac_gate_pass"]
    )
    record = {
        "schema_version": "case30_13tap_spatial_sensitivity_ac_funnel_v1",
        "status": "TRAINING_AC_ONLY_NOT_M_CLOSURE",
        "screen_result": (
            "GO_M_PREFLIGHT_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_scope": "ADAPTIVE_SPATIAL_CASE_DESIGN_TRAINING_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "information_firewall": registration["information_firewall"],
        "formal_holdout_rule": registration["formal_holdout_rule"],
        "ac_funnel": funnel,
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
        "selected_recipient_bus_id": funnel.get("selected_recipient_bus_id"),
        "selected_transfer_share": (
            None if selected is None else selected["total_load_share"]
        ),
        "worker_failure_count": funnel.get("worker_failure_count"),
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
