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
    / "experiments/case30_13tap_pressure_continuation_ac_funnel_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_pressure_continuation_ac_funnel_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 pressure continuation is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 pressure input drifted: {item['path']}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 pressure continuation runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _pressure_factors(source, alpha):
    return tuple(
        1.0 + float(alpha) * (float(value) - 1.0)
        for value in source.bus_load_multipliers
    )


def _scenario_record(study, source, candidate):
    alpha = float(candidate["alpha"])
    factors = _pressure_factors(source, alpha)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(f"pressure_alpha_{alpha:.1f}",),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_profile_a_pressure_continuation_v1",
        generator_configuration={"alpha": alpha},
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != candidate["factor_sha256"]:
        raise ValueError(f"pressure factor drifted at alpha {alpha}")
    return {
        "alpha": alpha,
        "scenario_name": scenario.name,
        "factor_sha256": scenario.factor_sha256,
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "bus_load_multipliers": list(scenario.bus_load_multipliers),
    }


def _tag_rows(rows, alphas):
    tagged = []
    for row, alpha in zip(rows, alphas):
        tagged_row = dict(row)
        tagged_row["pressure_alpha"] = float(alpha)
        tagged.append(tagged_row)
    return tuple(tagged)


def _run_tagged(tasks, alphas, workers):
    return _tag_rows(_parallel(tasks, workers), alphas)


def _relative_gain(reference, candidate):
    return (
        float(reference["objective"]) - float(candidate["objective"])
    ) / abs(float(reference["objective"]))


def _screen(physical, registration):
    source = physical.scenarios.scenarios[
        int(registration["source_profile"]["source_index"])
    ]
    if source.factor_sha256 != registration["source_profile"]["factor_sha256"]:
        raise ValueError("case30 source profile drifted")
    study = _build_study(physical.study.network, PAIR)
    scenarios = tuple(
        _scenario_record(study, source, candidate)
        for candidate in registration["candidate_pressures"]
    )
    base_total = sum(bus.pd_mw for bus in study.network.buses)
    for scenario in scenarios:
        stressed_total = sum(
            bus.pd_mw * factor
            for bus, factor in zip(
                study.network.buses,
                scenario["bus_load_multipliers"],
            )
        )
        if abs(stressed_total - base_total) > 1e-8:
            raise ValueError("pressure continuation changed total active load")

    config = registration["ac_screen"]
    zero_tasks = tuple(
        (
            f"alpha_{scenario['alpha']:.1f}_short_zero",
            tuple(scenario["bus_load_multipliers"]),
            PAIR,
            (0, 0),
            config["short_time_limit_seconds"],
            config["relative_gap_tolerance"],
            None,
        )
        for scenario in scenarios
    )
    zero_rows = _run_tagged(
        zero_tasks,
        tuple(scenario["alpha"] for scenario in scenarios),
        config["workers"],
    )
    zero_by_alpha = {
        row["pressure_alpha"]: row
        for row in zero_rows
        if row["physical_status"] == "PASS"
    }
    probes = tuple(
        tuple(int(value) for value in tap)
        for tap in config["probe_tap_vectors"]
    )
    probe_tasks = []
    probe_alphas = []
    for scenario in scenarios:
        alpha = scenario["alpha"]
        if alpha not in zero_by_alpha:
            continue
        for tap in probes:
            probe_tasks.append((
                f"alpha_{alpha:.1f}_short_probe",
                tuple(scenario["bus_load_multipliers"]),
                PAIR,
                tap,
                config["short_time_limit_seconds"],
                config["relative_gap_tolerance"],
                zero_by_alpha[alpha],
            ))
            probe_alphas.append(alpha)
    probe_rows = _run_tagged(
        tuple(probe_tasks),
        tuple(probe_alphas),
        config["workers"],
    )

    short_candidates = []
    for scenario in scenarios:
        alpha = scenario["alpha"]
        zero = zero_by_alpha.get(alpha)
        rows = tuple(
            row for row in probe_rows
            if row["pressure_alpha"] == alpha
        )
        far = _best_physical(
            row for row in rows
            if max(abs(value) for value in row["tap_vector"]) >= 4
        )
        inner = _best_physical(
            row for row in rows
            if max(abs(value) for value in row["tap_vector"]) <= 3
        )
        if zero is None or far is None or inner is None:
            continue
        short_candidates.append({
            "alpha": alpha,
            "short_zero_row": zero,
            "short_far_row": far,
            "short_inner_row": inner,
            "short_zero_to_far_improvement": _relative_gain(zero, far),
            "short_far_over_inner_margin": _relative_gain(inner, far),
        })
    short_candidates.sort(key=lambda row: (
        -row["short_far_over_inner_margin"],
        -row["short_zero_to_far_improvement"],
        row["alpha"],
    ))
    retained = tuple(
        short_candidates[: int(config["confirmation_pressure_count"])]
    )

    scenario_by_alpha = {row["alpha"]: row for row in scenarios}
    confirmation_tasks = []
    confirmation_alphas = []
    for candidate in retained:
        alpha = candidate["alpha"]
        factors = tuple(scenario_by_alpha[alpha]["bus_load_multipliers"])
        zero = candidate["short_zero_row"]
        far = candidate["short_far_row"]
        inner = candidate["short_inner_row"]
        specifications = (
            ((0, 0), far, "confirmed_zero_from_far"),
            (tuple(far["tap_vector"]), zero, "confirmed_far_from_zero"),
            (tuple(far["tap_vector"]), inner, "confirmed_far_from_inner"),
            (tuple(inner["tap_vector"]), far, "confirmed_inner_from_far"),
        )
        for tap, warm, label in specifications:
            confirmation_tasks.append((
                f"alpha_{alpha:.1f}_{label}",
                factors,
                PAIR,
                tap,
                config["confirmation_time_limit_seconds"],
                config["relative_gap_tolerance"],
                warm,
            ))
            confirmation_alphas.append(alpha)
    confirmation_rows = _run_tagged(
        tuple(confirmation_tasks),
        tuple(confirmation_alphas),
        config["workers"],
    )

    gates = registration["training_acceptance"]
    confirmed = []
    for candidate in retained:
        alpha = candidate["alpha"]
        far_tap = tuple(candidate["short_far_row"]["tap_vector"])
        inner_tap = tuple(candidate["short_inner_row"]["tap_vector"])
        matching = tuple(
            row for row in confirmation_rows
            if row["pressure_alpha"] == alpha
        )
        zero = _best_physical((
            candidate["short_zero_row"],
            *(row for row in matching if tuple(row["tap_vector"]) == (0, 0)),
        ))
        far = _best_physical((
            candidate["short_far_row"],
            *(row for row in matching if tuple(row["tap_vector"]) == far_tap),
        ))
        inner = _best_physical((
            candidate["short_inner_row"],
            *(row for row in matching if tuple(row["tap_vector"]) == inner_tap),
        ))
        if zero is None or far is None or inner is None:
            continue
        improvement = _relative_gain(zero, far)
        margin = _relative_gain(inner, far)
        mechanism = _mechanism(zero, far, physical.study.network)
        gate = (
            max(abs(value) for value in far_tap)
            >= int(gates["far_tap_minimum_index"])
            and improvement >= float(gates["minimum_relative_improvement"])
            and margin >= float(gates["minimum_far_over_inner_margin"])
            and mechanism["cheap_bus1_generation_change_mw"]
            >= float(gates["minimum_cheap_generation_increase_mw"])
            and mechanism["expensive_bus2_generation_change_mw"]
            <= -float(gates["minimum_expensive_generation_decrease_mw"])
            and mechanism["maximum_top_branch_flow_change_mva"]
            >= float(gates["minimum_top_branch_flow_change_mva"])
        )
        confirmed.append({
            "alpha": alpha,
            "confirmed_zero_row": zero,
            "confirmed_far_row": far,
            "confirmed_inner_row": inner,
            "confirmed_zero_to_far_improvement": improvement,
            "confirmed_far_over_inner_margin": margin,
            "mechanism": mechanism,
            "ac_gate_pass": gate,
        })
    confirmed.sort(key=lambda row: (
        not row["ac_gate_pass"],
        -row["confirmed_far_over_inner_margin"],
        -row["confirmed_zero_to_far_improvement"],
        row["alpha"],
    ))
    all_rows = (*zero_rows, *probe_rows, *confirmation_rows)
    return {
        "source_profile_name": source.name,
        "source_factor_sha256": source.factor_sha256,
        "pst_branch_indices": list(PAIR),
        "candidate_scenarios": list(scenarios),
        "short_zero_rows": list(zero_rows),
        "probe_rows": list(probe_rows),
        "short_candidates": short_candidates,
        "confirmation_rows": list(confirmation_rows),
        "confirmed_candidates": confirmed,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in all_rows
        ),
        "distinct_probe_tap_count": len(frozenset(probes)),
        "analytical_cartesian_count": 169,
    }


def _formal_holdout(registration, source, selected_alpha):
    shrink = float(registration["formal_holdout_rule"]["shrink_weight"])
    formal_alpha = 1.0 + shrink * (float(selected_alpha) - 1.0)
    expected = next(
        row for row in registration["formal_holdout_rule"]["candidate_map"]
        if float(row["training_alpha"]) == float(selected_alpha)
    )
    factors = _pressure_factors(source, formal_alpha)
    study = _build_study(
        build_preregistered_physical_bundle().study.network,
        PAIR,
    )
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TEST",
        scenario_names=(f"formal_pressure_alpha_{formal_alpha:.3f}",),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_profile_a_pressure_holdout_v1",
        generator_configuration={
            "training_alpha": float(selected_alpha),
            "shrink_weight": shrink,
            "formal_alpha": formal_alpha,
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != expected["formal_factor_sha256"]:
        raise ValueError("formal pressure holdout factor drifted")
    return {
        "pst_branch_indices": list(PAIR),
        "training_alpha": float(selected_alpha),
        "formal_alpha": formal_alpha,
        "scenario_name": scenario.name,
        "factor_sha256": scenario.factor_sha256,
        "scenario_set_fingerprint": scenario_set.fingerprint,
        "bus_load_multipliers": list(scenario.bus_load_multipliers),
        "status": "FIXED_INPUT_NOT_EXECUTED",
    }


def _render(record):
    selected = record["selected_training_pressure"]
    return "\n".join((
        "# Case30 13-Position Pressure-Continuation AC Funnel",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Selected training alpha: `{selected}`",
        f"Worker failures: `{record['ac_screen']['worker_failure_count']}`",
        f"Probe taps per pressure: `{record['ac_screen']['distinct_probe_tap_count']}/169`",
        "",
        "This is original-AC TRAIN case-design evidence only. It neither",
        "runs M nor proves a far discrete optimum. A passing row authorizes",
        "one separately preregistered unchanged-V4 M preflight.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case30 pressure AC funnel")
    registration, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    started = time.perf_counter()
    screen = _screen(physical, registration)
    passing = tuple(
        row for row in screen["confirmed_candidates"]
        if row["ac_gate_pass"]
    )
    selected_alpha = None if not passing else passing[0]["alpha"]
    source = physical.scenarios.scenarios[
        int(registration["source_profile"]["source_index"])
    ]
    formal = (
        None
        if selected_alpha is None
        else _formal_holdout(registration, source, selected_alpha)
    )
    passed = formal is not None and screen["worker_failure_count"] == 0
    record = {
        "schema_version": "case30_13tap_pressure_continuation_ac_funnel_v1",
        "status": "TRAINING_AC_ONLY_NOT_M_CLOSURE",
        "screen_result": (
            "GO_M_PREFLIGHT_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_scope": "CASE_DESIGN_PRESSURE_TRAINING_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "selected_training_pressure": selected_alpha,
        "selected_formal_input": formal,
        "information_firewall": registration["information_firewall"],
        "ac_screen": screen,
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
        "selected_training_pressure": selected_alpha,
        "worker_failure_count": screen["worker_failure_count"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
