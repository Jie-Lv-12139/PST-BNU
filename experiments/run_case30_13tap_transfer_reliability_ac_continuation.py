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
    / "experiments/case30_13tap_transfer_reliability_ac_continuation_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_transfer_reliability_ac_continuation_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 transfer reliability continuation is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 transfer continuation input drifted: {item['path']}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 transfer continuation runner drifted")
    source = json.loads(
        (ROOT / registration["source_ac_artifact"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    m_no_go = json.loads(
        (ROOT / registration["source_m_no_go"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    if source["screen_result"] != "GO_M_PREFLIGHT_PREREGISTRATION":
        raise ValueError("case30 source AC artifact is not GO")
    if m_no_go["screen_result"] != "NO_GO":
        raise ValueError("case30 source M artifact is not NO_GO")
    return registration, source, hashlib.sha256(raw).hexdigest()


def _relative_gain(reference, candidate):
    return (
        float(reference["objective"]) - float(candidate["objective"])
    ) / abs(float(reference["objective"]))


def _candidate_factors(source, registration):
    available = {
        float(row["total_load_share"]): row["factor_record"]
        for row in source["ac_funnel"]["transfer_confirmation_rows"]
    }
    result = []
    for candidate in registration["candidate_transfers"]:
        share = float(candidate["total_load_share"])
        factor = available[share]
        if factor["factor_sha256"] != candidate["factor_sha256"]:
            raise ValueError(f"case30 transfer factor drifted at share {share}")
        result.append({
            "total_load_share": share,
            "factor_sha256": factor["factor_sha256"],
            "bus_load_multipliers": factor["bus_load_multipliers"],
        })
    return tuple(result)


def _run_ac(physical, registration, source):
    config = registration["ac_probe"]
    candidates = _candidate_factors(source, registration)
    zero_tasks = tuple(
        (
            f"share_{row['total_load_share']:.2f}_zero",
            tuple(row["bus_load_multipliers"]),
            PAIR,
            (0, 0),
            config["zero_time_limit_seconds"],
            config["relative_gap_tolerance"],
            None,
        )
        for row in candidates
    )
    zero_rows = _parallel(zero_tasks, config["workers"])
    zero_by_share = {
        candidate["total_load_share"]: row
        for candidate, row in zip(candidates, zero_rows)
        if row["physical_status"] == "PASS"
    }
    probes = tuple(
        tuple(int(value) for value in tap)
        for tap in config["probe_tap_vectors"]
    )
    probe_tasks = []
    probe_shares = []
    for candidate in candidates:
        share = candidate["total_load_share"]
        if share not in zero_by_share:
            continue
        for tap in probes:
            probe_tasks.append((
                f"share_{share:.2f}_probe",
                tuple(candidate["bus_load_multipliers"]),
                PAIR,
                tap,
                config["probe_time_limit_seconds"],
                config["relative_gap_tolerance"],
                zero_by_share[share],
            ))
            probe_shares.append(share)
    raw_probe_rows = _parallel(tuple(probe_tasks), config["workers"])
    probe_rows = tuple(
        {**row, "total_load_share": share}
        for row, share in zip(raw_probe_rows, probe_shares)
    )
    short = []
    for candidate in candidates:
        share = candidate["total_load_share"]
        zero = zero_by_share.get(share)
        rows = tuple(
            row for row in probe_rows if row["total_load_share"] == share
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
        short.append({
            "total_load_share": share,
            "factor_sha256": candidate["factor_sha256"],
            "zero_row": zero,
            "far_row": far,
            "inner_row": inner,
            "zero_to_far_improvement": _relative_gain(zero, far),
            "far_over_inner_margin": _relative_gain(inner, far),
        })

    confirmation_tasks = []
    confirmation_shares = []
    factors_by_share = {
        row["total_load_share"]: tuple(row["bus_load_multipliers"])
        for row in candidates
    }
    for row in short:
        share = row["total_load_share"]
        specifications = (
            ((0, 0), row["far_row"], "zero_from_far"),
            (tuple(row["far_row"]["tap_vector"]), row["inner_row"], "far_from_inner"),
            (tuple(row["inner_row"]["tap_vector"]), row["far_row"], "inner_from_far"),
        )
        for tap, warm, label in specifications:
            confirmation_tasks.append((
                f"share_{share:.2f}_{label}",
                factors_by_share[share],
                PAIR,
                tap,
                config["confirmation_time_limit_seconds"],
                config["relative_gap_tolerance"],
                warm,
            ))
            confirmation_shares.append(share)
    raw_confirmation = _parallel(
        tuple(confirmation_tasks),
        config["workers"],
    )
    confirmation_rows = tuple(
        {**row, "total_load_share": share}
        for row, share in zip(raw_confirmation, confirmation_shares)
    )
    gates = registration["training_acceptance"]
    confirmed = []
    for row in short:
        share = row["total_load_share"]
        matches = tuple(
            item for item in confirmation_rows
            if item["total_load_share"] == share
        )
        far_tap = tuple(row["far_row"]["tap_vector"])
        inner_tap = tuple(row["inner_row"]["tap_vector"])
        zero = _best_physical((
            row["zero_row"],
            *(item for item in matches if tuple(item["tap_vector"]) == (0, 0)),
        ))
        far = _best_physical((
            row["far_row"],
            *(item for item in matches if tuple(item["tap_vector"]) == far_tap),
        ))
        inner = _best_physical((
            row["inner_row"],
            *(item for item in matches if tuple(item["tap_vector"]) == inner_tap),
        ))
        if zero is None or far is None or inner is None:
            continue
        improvement = _relative_gain(zero, far)
        margin = _relative_gain(inner, far)
        mechanism = _mechanism(zero, far, physical.study.network)
        passed = (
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
            "total_load_share": share,
            "factor_sha256": row["factor_sha256"],
            "confirmed_zero_row": zero,
            "confirmed_far_row": far,
            "confirmed_inner_row": inner,
            "zero_to_far_improvement": improvement,
            "far_over_inner_margin": margin,
            "mechanism": mechanism,
            "ac_gate_pass": passed,
        })
    confirmed.sort(key=lambda row: (
        not row["ac_gate_pass"],
        row["total_load_share"],
    ))
    all_rows = (*zero_rows, *probe_rows, *confirmation_rows)
    return {
        "candidate_transfers": list(candidates),
        "zero_rows": list(zero_rows),
        "probe_rows": list(probe_rows),
        "short_rows": short,
        "confirmation_rows": list(confirmation_rows),
        "confirmed_rows": confirmed,
        "worker_failure_count": sum(
            row["worker_error"] is not None for row in all_rows
        ),
        "distinct_probe_tap_count": len(frozenset(probes)),
        "analytical_cartesian_count": 169,
    }


def _formal_record(physical, registration, selected, source):
    share = float(selected["total_load_share"])
    expected = next(
        row for row in registration["future_input_map"]
        if float(row["training_total_load_share"]) == share
    )
    train_factor = next(
        row["factor_record"] for row in source["ac_funnel"]["transfer_confirmation_rows"]
        if float(row["total_load_share"]) == share
    )
    base = physical.scenarios.scenarios[1].bus_load_multipliers
    weight = float(registration["formal_holdout_rule"]["shrink_weight"])
    factors = tuple(
        float(left) + weight * (float(right) - float(left))
        for left, right in zip(base, train_factor["bus_load_multipliers"])
    )
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TEST",
        scenario_names=(expected["formal_scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_transfer_reliability_formal_holdout_v1",
        generator_configuration={
            "source_train_factor_sha256": expected["training_factor_sha256"],
            "shrink_weight": weight,
            "recipient_bus_id": 2,
            "formal_total_load_share": expected["formal_total_load_share"],
            "formal_shift_mw": expected["formal_shift_mw"],
            "selection_scope": "FORMAL_TEST_not_executed",
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != expected["formal_factor_sha256"]:
        raise ValueError("case30 reliability formal factor drifted")
    return {
        **expected,
        "pst_branch_indices": list(PAIR),
        "formal_scenario_set_fingerprint": scenario_set.fingerprint,
        "formal_bus_load_multipliers": list(scenario.bus_load_multipliers),
        "status": "FIXED_INPUT_NOT_EXECUTED",
    }


def _render(record):
    return "\n".join((
        "# Case30 Transfer-Reliability AC Continuation",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Selected transfer share: `{record['selected_training_share']}`",
        f"Worker failures: `{record['ac_probe']['worker_failure_count']}`",
        "",
        "This is TRAIN AC continuation evidence only. It prioritizes the",
        "lowest transfer that retains a material sampled far-tap margin.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite transfer reliability AC continuation")
    registration, source, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    started = time.perf_counter()
    ac_probe = _run_ac(physical, registration, source)
    passing = tuple(
        row for row in ac_probe["confirmed_rows"] if row["ac_gate_pass"]
    )
    selected = None if not passing else passing[0]
    selected_share = None if selected is None else selected["total_load_share"]
    formal = (
        None if selected is None
        else _formal_record(physical, registration, selected, source)
    )
    passed = formal is not None and ac_probe["worker_failure_count"] == 0
    record = {
        "schema_version": "case30_13tap_transfer_reliability_ac_continuation_v1",
        "status": "TRAINING_AC_ONLY_NOT_M_CLOSURE",
        "screen_result": (
            "GO_M_CONTINUATION_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_scope": "LOWER_TRANSFER_RELIABILITY_CASE_DESIGN_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "selected_training_share": selected_share,
        "selected_formal_input": formal,
        "information_firewall": registration["information_firewall"],
        "ac_probe": ac_probe,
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
        "selected_training_share": selected_share,
        "worker_failure_count": ac_probe["worker_failure_count"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
