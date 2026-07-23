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

from experiments.run_case30_13tap_alternative_placement_funnel import _build_study
from experiments.run_case30_13tap_transfer_reliability_ac_continuation import (
    _run_ac,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT / "experiments/case30_13tap_dual_recipient_ac_funnel_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_ac_funnel_execution_amendment.json"
)
OUTPUT = (
    ROOT / "results/experiments/case30_13tap_dual_recipient_ac_funnel_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    registration_sha = hashlib.sha256(raw).hexdigest()
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 dual-recipient funnel is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(f"case30 dual-recipient input drifted: {item['path']}")
    amendment_raw = AMENDMENT.read_bytes()
    amendment = json.loads(amendment_raw.decode("utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_EXECUTION":
        raise ValueError("case30 dual-recipient amendment is not frozen")
    if amendment["base_preregistration_sha256"] != registration_sha:
        raise ValueError("case30 dual-recipient base registration drifted")
    if registration["runner"]["sha256"] != amendment["original_runner_sha256"]:
        raise ValueError("case30 dual-recipient original runner hash drifted")
    if _sha256(Path(__file__)) != amendment["corrected_runner_sha256"]:
        raise ValueError("case30 dual-recipient corrected runner drifted")
    return (
        registration,
        amendment,
        registration_sha,
        hashlib.sha256(amendment_raw).hexdigest(),
    )


def _dual_factors(network, source_factors, total_share):
    total_load = sum(bus.pd_mw for bus in network.buses)
    shift = float(total_share) * total_load
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    recipients = {
        positions[2]: 0.75 * shift,
        positions[5]: 0.25 * shift,
    }
    loads = tuple(
        bus.pd_mw * factor
        for bus, factor in zip(network.buses, source_factors)
    )
    donor_total = sum(
        load for index, load in enumerate(loads)
        if index not in recipients and load > 0.0
    )
    factors = list(float(value) for value in source_factors)
    for index, (bus, load) in enumerate(zip(network.buses, loads)):
        if bus.pd_mw <= 0.0:
            continue
        if index in recipients:
            new_load = load + recipients[index]
        else:
            new_load = load * (1.0 - shift / donor_total)
        factors[index] = new_load / bus.pd_mw
    return tuple(factors)


def _source_record(physical, registration):
    source = physical.scenarios.scenarios[
        int(registration["source_profile"]["source_index"])
    ]
    rows = []
    for candidate in registration["candidate_transfers"]:
        share = float(candidate["total_load_share"])
        factors = _dual_factors(
            physical.study.network,
            source.bus_load_multipliers,
            share,
        )
        study = _build_study(physical.study.network, PAIR)
        scenario_set = build_load_scenario_set_from_bus_factors(
            study,
            role="TRAIN",
            scenario_names=(candidate["training_scenario_name"],),
            bus_load_multiplier_rows=(factors,),
            nominal_probabilities=(1.0,),
            generator_name="case30_dual_recipient_m_preflight_v1",
            generator_configuration={
                "recipient_bus_ids": "2,5",
                "recipient_weights": "0.75,0.25",
                "total_load_share": share,
                "shift_mw": share * 283.4,
                "selection_scope": "TRAIN_M_dual_recipient_only",
            },
        )
        scenario = scenario_set.scenarios[0]
        if scenario.factor_sha256 != candidate["factor_sha256"]:
            raise ValueError(f"dual-recipient factor drifted at share {share}")
        if scenario_set.fingerprint != candidate["training_scenario_set_fingerprint"]:
            raise ValueError(f"dual-recipient scenario set drifted at share {share}")
        rows.append({
            "total_load_share": share,
            "factor_record": {
                "factor_sha256": scenario.factor_sha256,
                "bus_load_multipliers": list(scenario.bus_load_multipliers),
            },
        })
    return {"ac_funnel": {"transfer_confirmation_rows": rows}}


def _formal_record(physical, registration, amendment, selected, source_record):
    share = float(selected["total_load_share"])
    expected = next(
        row for row in registration["candidate_transfers"]
        if float(row["total_load_share"]) == share
    )
    train = next(
        row["factor_record"] for row in source_record["ac_funnel"]["transfer_confirmation_rows"]
        if float(row["total_load_share"]) == share
    )
    base = physical.scenarios.scenarios[1].bus_load_multipliers
    weight = float(registration["formal_holdout_rule"]["shrink_weight"])
    factors = tuple(
        float(left) + weight * (float(right) - float(left))
        for left, right in zip(base, train["bus_load_multipliers"])
    )
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TEST",
        scenario_names=(expected["formal_scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_dual_recipient_formal_holdout_v1",
        generator_configuration={
            "source_train_factor_sha256": expected["factor_sha256"],
            "shrink_weight": weight,
            "recipient_bus_ids": "2,5",
            "recipient_weights": "0.75,0.25",
            "formal_total_load_share": expected["formal_total_load_share"],
            "formal_shift_mw": expected["formal_shift_mw"],
            "selection_scope": "FORMAL_TEST_not_executed",
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != expected["formal_factor_sha256"]:
        raise ValueError("dual-recipient formal factor drifted")
    expected_fingerprint = amendment["corrected_formal_scenario_set_fingerprints"][
        str(expected["total_load_share"])
    ]
    if scenario_set.fingerprint != expected_fingerprint:
        raise ValueError("dual-recipient formal scenario set drifted")
    return {
        "training_total_load_share": share,
        "training_factor_sha256": expected["factor_sha256"],
        "training_scenario_set_fingerprint": expected[
            "training_scenario_set_fingerprint"
        ],
        "formal_total_load_share": expected["formal_total_load_share"],
        "formal_factor_sha256": scenario.factor_sha256,
        "formal_scenario_set_fingerprint": scenario_set.fingerprint,
        "formal_bus_load_multipliers": list(scenario.bus_load_multipliers),
        "status": "FIXED_INPUT_NOT_EXECUTED",
    }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite dual-recipient AC funnel")
    registration, amendment, registration_sha, amendment_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    source_record = _source_record(physical, registration)
    started = time.perf_counter()
    ac_probe = _run_ac(physical, registration, source_record)
    passing = tuple(row for row in ac_probe["confirmed_rows"] if row["ac_gate_pass"])
    selected = None if not passing else passing[0]
    formal = None if selected is None else _formal_record(
        physical,
        registration,
        amendment,
        selected,
        source_record,
    )
    passed = formal is not None and ac_probe["worker_failure_count"] == 0
    record = {
        "schema_version": "case30_13tap_dual_recipient_ac_funnel_v1",
        "status": "TRAINING_AC_ONLY_NOT_M_CLOSURE",
        "screen_result": "GO_M_PREREGISTRATION" if passed else "NO_GO",
        "claim_scope": "LOW_CONCENTRATION_DUAL_RECIPIENT_CASE_DESIGN_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "execution_amendment_path": str(AMENDMENT.relative_to(ROOT)),
        "execution_amendment_sha256": amendment_sha,
        "selected_training_share": None if selected is None else selected["total_load_share"],
        "selected_formal_input": formal,
        "ac_probe": ac_probe,
        "information_firewall": registration["information_firewall"],
        "wall_seconds": time.perf_counter() - started,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    OUTPUT.with_suffix(".md").write_text(
        "\n".join((
            "# Case30 Dual-Recipient AC Funnel",
            "",
            f"Status: `{record['status']}`",
            f"Screen result: `{record['screen_result']}`",
            f"Selected share: `{record['selected_training_share']}`",
            "",
        )),
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "screen_result": record["screen_result"],
        "selected_training_share": record["selected_training_share"],
        "worker_failure_count": ac_probe["worker_failure_count"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
