from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .matpower_case import load_pglib_case
from .matpower_congestion_stress import (
    CongestionStressGeneratorConfig,
    build_congestion_stress_scenario_set,
)
from .matpower_network import MatpowerPSTCase, PSTDevice, cycle_branch_indices
from .matpower_uncertainty import MatpowerLoadScenarioSet


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRATION = (
    ROOT / "experiments" / "pst_13tap_physical_preregistration_v1.json"
)
DEFAULT_GO_GATE = (
    ROOT / "results" / "experiments" / "pst_13tap_physical_go_gate_v1.json"
)


@dataclass(frozen=True)
class PhysicalStudyBundle:
    registration: dict[str, object]
    registration_path: Path
    registration_sha256: str
    study: MatpowerPSTCase
    scenarios: MatpowerLoadScenarioSet


def load_physical_preregistration(
    path: str | Path = DEFAULT_REGISTRATION,
) -> tuple[dict[str, object], Path, str]:
    registration_path = Path(path)
    raw = registration_path.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if payload.get("schema_version") != "pst_13tap_physical_preregistration_v1":
        raise ValueError("13-position physical preregistration schema mismatch")
    if payload.get("status") != (
        "PREREGISTERED_BEFORE_PHYSICAL_PATCH_OR_NEW_COMPUTATION"
    ):
        raise ValueError("13-position physical preregistration is not frozen")
    if payload.get("one_degree_evidence_policy") != (
        "ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY_DO_NOT_REINTERPRET"
    ):
        raise ValueError("one-degree evidence boundary is not frozen")
    return payload, registration_path, hashlib.sha256(raw).hexdigest()


def build_preregistered_physical_bundle(
    path: str | Path = DEFAULT_REGISTRATION,
) -> PhysicalStudyBundle:
    payload, registration_path, registration_sha256 = (
        load_physical_preregistration(path)
    )
    network_record = payload["network"]
    pst_record = payload["pst"]
    pressure_record = payload["pressure"]
    scenario_record = payload["scenarios"]
    _verify_hash(network_record["path"], network_record["sha256"])
    _verify_hash(
        pst_record["placement_reference"]["path"],
        pst_record["placement_reference"]["sha256"],
    )
    _verify_hash(
        pressure_record["source_module"],
        pressure_record["source_module_sha256"],
    )
    network = load_pglib_case(ROOT / network_record["path"])
    if (
        network.name != network_record["case"]
        or network.dataset_version != network_record["dataset_version"]
        or network.source_sha256 != network_record["sha256"]
    ):
        raise ValueError("preregistered network identity mismatch")
    taps = tuple(pst_record["tap_indices"])
    step = float(pst_record["step_degrees"])
    branches = tuple(pst_record["branch_indices"])
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(PSTDevice(index, taps, step) for index in branches),
    )
    _validate_physical_study(study, payload)
    config = CongestionStressGeneratorConfig(
        seed=pressure_record["seed"],
        raw_draw_count=pressure_record["raw_draw_count"],
        minimum_multiplier=pressure_record["minimum_multiplier"],
        maximum_multiplier=pressure_record["maximum_multiplier"],
        accepted_profile_a_index=pressure_record["accepted_profile_a_index"],
        accepted_profile_b_index=pressure_record["accepted_profile_b_index"],
        interpolation_weight=pressure_record["interpolation_weight"],
    )
    scenarios = build_congestion_stress_scenario_set(
        study,
        role=scenario_record["role"],
        config=config,
    )
    _validate_scenarios(scenarios, payload)
    return PhysicalStudyBundle(
        registration=payload,
        registration_path=registration_path,
        registration_sha256=registration_sha256,
        study=study,
        scenarios=scenarios,
    )


def load_physical_go_gate(
    bundle: PhysicalStudyBundle,
    path: str | Path = DEFAULT_GO_GATE,
) -> tuple[dict[str, object], Path, str]:
    gate_path = Path(path)
    raw = gate_path.read_bytes()
    gate = json.loads(raw.decode("utf-8"))
    expected_keys = {
        "schema_version",
        "authorization",
        "preregistration_sha256",
        "scenario_set_fingerprint",
        "prescreen_artifact_sha256",
    }
    if set(gate) != expected_keys:
        raise ValueError("physical GO gate contains non-firewalled fields")
    if gate["schema_version"] != "pst_13tap_physical_go_gate_v1":
        raise ValueError("physical GO gate schema mismatch")
    if gate["authorization"] != "GO":
        raise ValueError("physical heavy run is not authorized")
    if gate["preregistration_sha256"] != bundle.registration_sha256:
        raise ValueError("physical GO gate preregistration hash mismatch")
    if gate["scenario_set_fingerprint"] != bundle.scenarios.fingerprint:
        raise ValueError("physical GO gate scenario fingerprint mismatch")
    forbidden = ("tap", "objective", "bound", "point", "cut", "warm")
    if any(token in key for key in gate for token in forbidden):
        raise ValueError("physical GO gate leaks forbidden optimizer information")
    return gate, gate_path, hashlib.sha256(raw).hexdigest()


def _verify_hash(relative_path: str, expected_sha256: str) -> None:
    path = ROOT / relative_path
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected_sha256:
        raise ValueError(f"preregistered input hash mismatch: {relative_path}")


def _validate_physical_study(
    study: MatpowerPSTCase,
    payload: dict[str, object],
) -> None:
    pst = payload["pst"]
    expected_taps = tuple(range(-6, 7))
    devices = study.pst_devices
    if tuple(device.tap_values for device in devices) != (expected_taps,) * 2:
        raise ValueError("physical PST domain must be exactly -6,...,6")
    if tuple(device.step_deg for device in devices) != (2.5, 2.5):
        raise ValueError("physical PST step must be exactly 2.5 degrees")
    if float(pst["direct_tap_cost"]) != 0.0 or study.tap_cost((0, 0)) != 0.0:
        raise ValueError("physical PST direct cost must be exactly zero")
    endpoints = tuple(
        (
            study.network.branches[device.branch_index].from_bus,
            study.network.branches[device.branch_index].to_bus,
        )
        for device in devices
    )
    if endpoints != tuple(tuple(value) for value in pst["endpoints"]):
        raise ValueError("physical PST endpoints do not match the preregistration")
    cycle = frozenset(cycle_branch_indices(study.network))
    if any(device.branch_index not in cycle for device in devices):
        raise ValueError("physical PST placement must remain on cycle branches")
    if any(
        study.branch_shift_deg(device.branch_index, (6, 6)) != 15.0
        for device in devices
    ):
        raise ValueError("physical PST +6 mapping must be exactly +15 degrees")
    if any(
        study.branch_shift_deg(device.branch_index, (-6, -6)) != -15.0
        for device in devices
    ):
        raise ValueError("physical PST -6 mapping must be exactly -15 degrees")


def _validate_scenarios(
    scenarios: MatpowerLoadScenarioSet,
    payload: dict[str, object],
) -> None:
    frozen = payload["scenarios"]
    if scenarios.scenario_names != tuple(frozen["names"]):
        raise ValueError("physical scenario names do not match the preregistration")
    if scenarios.nominal_probabilities != tuple(frozen["nominal_probabilities"]):
        raise ValueError("physical scenario probabilities do not match")
    hashes = tuple(scenario.factor_sha256 for scenario in scenarios.scenarios)
    if hashes != tuple(frozen["factor_sha256"]):
        raise ValueError("physical scenario factors do not match their frozen hashes")
    devices = scenarios.scenarios[0].study.pst_devices
    if any(scenario.study.pst_devices != devices for scenario in scenarios.scenarios):
        raise ValueError("physical PST devices must enter every scenario unchanged")
    if any(
        tuple(device.step_deg for device in scenario.study.pst_devices)
        != (2.5, 2.5)
        for scenario in scenarios.scenarios
    ):
        raise ValueError("physical PST step was not propagated to every scenario")
