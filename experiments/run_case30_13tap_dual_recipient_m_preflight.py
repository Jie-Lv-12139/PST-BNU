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
from experiments.run_case30_13tap_spatial_sensitivity_m_preflight import (
    _ac_audit,
    _diagnostics,
    _run_m,
)
from pst_decomp.matpower_uncertainty import build_load_scenario_set_from_bus_factors
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_m_preflight_preregistration.json"
)
OUTPUT = (
    ROOT / "results/experiments/case30_13tap_dual_recipient_m_preflight_v1.json"
)
PAIR = (0, 5)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration():
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 dual-recipient M preflight is not frozen")
    for item in registration["frozen_inputs"]:
        if _sha256(ROOT / item["path"]) != item["sha256"]:
            raise ValueError(
                f"case30 dual-recipient M input drifted: {item['path']}"
            )
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case30 dual-recipient M runner drifted")
    source = json.loads(
        (ROOT / registration["training_factor"]["source_artifact_path"]).read_text(
            encoding="utf-8"
        )
    )
    if source["screen_result"] != "GO_M_PREREGISTRATION":
        raise ValueError("case30 dual-recipient AC source is not GO")
    if float(source["selected_training_share"]) != 0.125:
        raise ValueError("case30 dual-recipient selected share drifted")
    return registration, source, hashlib.sha256(raw).hexdigest()


def _scenario_set(physical, registration, source):
    selected = next(
        row
        for row in source["ac_probe"]["candidate_transfers"]
        if float(row["total_load_share"]) == 0.125
    )
    factors = tuple(float(value) for value in selected["bus_load_multipliers"])
    config = registration["training_factor"]
    study = _build_study(physical.study.network, PAIR)
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="TRAIN",
        scenario_names=(config["scenario_name"],),
        bus_load_multiplier_rows=(factors,),
        nominal_probabilities=(1.0,),
        generator_name="case30_dual_recipient_m_preflight_v1",
        generator_configuration={
            "recipient_bus_ids": "2,5",
            "recipient_weights": "0.75,0.25",
            "total_load_share": 0.125,
            "shift_mw": 35.425,
            "selection_scope": "TRAIN_M_dual_recipient_only",
        },
    )
    scenario = scenario_set.scenarios[0]
    if scenario.factor_sha256 != config["factor_sha256"]:
        raise ValueError("case30 dual-recipient M factor drifted")
    if scenario_set.fingerprint != config["scenario_set_fingerprint"]:
        raise ValueError("case30 dual-recipient M scenario set drifted")
    return study, scenario_set, factors


def _gate(row, diagnostics, zero_ac, selected_ac, registration):
    gates = registration["scientific_acceptance"]
    m_tolerance = float(registration["m_configuration"]["relative_gap_tolerance"])
    ac_tolerance = float(registration["post_m_ac_audit"]["relative_gap_tolerance"])
    improvement = None
    if (
        zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
    ):
        improvement = (
            float(zero_ac["objective"]) - float(selected_ac["objective"])
        ) / abs(float(zero_ac["objective"]))
    passed = (
        row.status == "PASS"
        and row.strict_luo_status == "PASS"
        and row.integrated_kocuk_luo_status == "PASS"
        and row.gap_percent <= 100.0 * m_tolerance + 1e-6
        and max(abs(value) for value in row.tap_vector)
        >= int(gates["far_tap_minimum_index"])
        and diagnostics["partition_reference_rounds"] == 6
        and diagnostics["partition_reference_failures"] == 0
        and diagnostics["partition_reference_selection_failures"] == 0
        and diagnostics["leaf_parametric_time_limits"] == 0
        and diagnostics["fractional_rows"] > 0
        and diagnostics["scenario_worker_failures"] == 0
        and diagnostics["combined_access_fraction"]
        <= float(gates["maximum_combined_access_fraction"])
        and diagnostics["master_model_build_count"] == 1
        and diagnostics["perspective_obbt_workers_effective"] == 4
        and row.missing_dual_leaves == 0
        and zero_ac["physical_status"] == "PASS"
        and selected_ac["physical_status"] == "PASS"
        and float(zero_ac["relative_gap"]) <= ac_tolerance * 1.01
        and float(selected_ac["relative_gap"]) <= ac_tolerance * 1.01
        and improvement is not None
        and improvement >= float(gates["minimum_relative_improvement"])
        and improvement
        >= float(gates["minimum_benefit_to_gap_ratio"])
        * row.gap_percent
        / 100.0
    )
    return passed, improvement


def _render(record):
    row = record["benchmark"]["rows"][0]
    return "\n".join((
        "# Case30 Dual-Recipient M Preflight",
        "",
        f"Status: `{record['status']}`",
        f"Screen result: `{record['screen_result']}`",
        f"Tap: `{row['tap_vector']}`",
        f"Gap: `{row['gap_percent']}%`",
        f"Strict Luo: `{row['strict_luo_status']}`",
        f"Integrated Kocuk-Luo: `{row['integrated_kocuk_luo_status']}`",
        f"Original AC: `{record['scientific_checks']['selected_tap_original_ac']}`",
        "",
        "This is the single preregistered 12.5-percent TRAIN M preflight.",
        "It is not formal holdout closure.",
        "",
    ))


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite dual-recipient M preflight")
    registration, source, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["base_physical_protocol"]["path"]
    )
    study, scenario_set, factors = _scenario_set(
        physical,
        registration,
        source,
    )
    started = time.perf_counter()
    benchmark = _run_m(study, scenario_set, registration, registration_sha)
    row, = benchmark.rows
    zero_ac = _ac_audit(factors, (0, 0), registration, "post_m_zero")
    selected_ac = _ac_audit(
        factors,
        row.tap_vector,
        registration,
        "post_m_selected",
    )
    diagnostics = _diagnostics(row)
    passed, improvement = _gate(
        row,
        diagnostics,
        zero_ac,
        selected_ac,
        registration,
    )
    formal = source["selected_formal_input"] if passed else None
    if formal is not None:
        expected = registration["formal_holdout"]
        if formal["formal_factor_sha256"] != expected["factor_sha256"]:
            raise ValueError("case30 dual-recipient formal factor drifted")
        if (
            formal["formal_scenario_set_fingerprint"]
            != expected["scenario_set_fingerprint"]
        ):
            raise ValueError("case30 dual-recipient formal scenario set drifted")
    record = {
        "schema_version": "case30_13tap_dual_recipient_m_preflight_v1",
        "status": "TRAINING_M_PREFLIGHT_NOT_FORMAL_CLOSURE",
        "screen_result": (
            "GO_FORMAL_PREREGISTRATION" if passed else "NO_GO"
        ),
        "claim_scope": "SINGLE_DUAL_RECIPIENT_UNCHANGED_V4_M_ONLY",
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "benchmark": benchmark.to_record(),
        "diagnostics": diagnostics,
        "post_m_ac_audit": {
            "zero_tap": zero_ac,
            "selected_tap": selected_ac,
        },
        "scientific_checks": {
            "far_tap": (
                "PASS"
                if max(abs(value) for value in row.tap_vector)
                >= int(registration["scientific_acceptance"]["far_tap_minimum_index"])
                else "PARTIAL"
            ),
            "zero_tap_original_ac": zero_ac["physical_status"],
            "selected_tap_original_ac": selected_ac["physical_status"],
            "zero_to_selected_ac_improvement": improvement,
            "benefit_to_certified_gap_ratio": (
                None
                if improvement is None or row.gap_percent <= 0.0
                else improvement / (row.gap_percent / 100.0)
            ),
        },
        "selected_formal_input": formal,
        "information_firewall": registration["information_firewall"],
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
        "tap_vector": list(row.tap_vector),
        "gap_percent": row.gap_percent,
        "strict_luo_status": row.strict_luo_status,
        "integrated_kocuk_luo_status": row.integrated_kocuk_luo_status,
        "combined_access_fraction": diagnostics["combined_access_fraction"],
        "wall_seconds": record["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
