from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .case14_congestion_protocol import (
    CASE14_STEP_DEG,
    CASE14_TAP_COUNT,
    CASE14_TAP_VALUES,
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    non_load_case_fingerprint,
)
from .matpower_network import MatpowerPSTCase
from .matpower_uncertainty import (
    MatpowerLoadScenarioSet,
    build_load_scenario_set_from_bus_factors,
)


DEFAULT_REGISTRATION = ROOT / "experiments" / "case14_13tap_final_preregistration.json"
DEFAULT_GO_GATE = ROOT / "results" / "experiments" / "case14_13tap_final_go_gate_v1.json"


@dataclass(frozen=True)
class Case14FinalBundle:
    registration: dict[str, object]
    registration_path: Path
    registration_sha256: str
    study: MatpowerPSTCase
    scenarios: MatpowerLoadScenarioSet
    go_gate_path: Path | None = None
    go_gate_sha256: str | None = None


def load_case14_final_preregistration(
    path: str | Path = DEFAULT_REGISTRATION,
) -> tuple[dict[str, object], Path, str]:
    registration_path = Path(path)
    raw = registration_path.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if payload.get("schema_version") != "case14_13tap_final_preregistration_v1":
        raise ValueError("case14 13-position final schema mismatch")
    if payload.get("status") != "PREREGISTERED_BEFORE_FORMAL_AC_M_B2_OR_FINALIZER":
        raise ValueError("case14 13-position final protocol is not frozen")
    return payload, registration_path, hashlib.sha256(raw).hexdigest()


def build_case14_final_bundle(
    path: str | Path = DEFAULT_REGISTRATION,
    *,
    require_go: bool = False,
    verify_source_freeze: bool = True,
) -> Case14FinalBundle:
    payload, registration_path, registration_sha256 = load_case14_final_preregistration(path)
    network = payload["network"]
    _verify_hash(network["path"], network["sha256"])
    if verify_source_freeze:
        for source in payload["source_freeze"]:
            _verify_hash(source["path"], source["sha256"])
    study = build_case14_study(payload["pst"]["branch_indices"])
    _validate_study(study, payload)
    scenario_record = payload["scenarios"]
    scenarios = build_load_scenario_set_from_bus_factors(
        study,
        role=scenario_record["role"],
        scenario_names=scenario_record["names"],
        bus_load_multiplier_rows=scenario_record["bus_load_multiplier_rows"],
        nominal_probabilities=scenario_record["nominal_probabilities"],
        generator_name=scenario_record["generator_name"],
        generator_configuration=scenario_record["generator_configuration"],
    )
    _validate_scenarios(scenarios, payload)
    _validate_controls(payload)
    bundle = Case14FinalBundle(
        registration=payload,
        registration_path=registration_path,
        registration_sha256=registration_sha256,
        study=study,
        scenarios=scenarios,
    )
    if not require_go:
        return bundle
    gate, gate_path, gate_sha256 = load_case14_final_go_gate(bundle)
    del gate
    return Case14FinalBundle(
        registration=payload,
        registration_path=registration_path,
        registration_sha256=registration_sha256,
        study=study,
        scenarios=scenarios,
        go_gate_path=gate_path,
        go_gate_sha256=gate_sha256,
    )


def load_case14_final_go_gate(
    bundle: Case14FinalBundle,
    path: str | Path = DEFAULT_GO_GATE,
) -> tuple[dict[str, object], Path, str]:
    gate_path = Path(path)
    raw = gate_path.read_bytes()
    gate = json.loads(raw.decode("utf-8"))
    expected = {
        "schema_version",
        "authorization",
        "preregistration_sha256",
        "scenario_set_fingerprint",
        "formal_ac_gate_sha256",
    }
    if set(gate) != expected:
        raise ValueError("case14 final GO gate contains non-firewalled fields")
    if gate["schema_version"] != "case14_13tap_final_go_gate_v1" or gate["authorization"] != "GO":
        raise ValueError("case14 final heavy run is not authorized")
    if gate["preregistration_sha256"] != bundle.registration_sha256:
        raise ValueError("case14 final GO preregistration hash mismatch")
    if gate["scenario_set_fingerprint"] != bundle.scenarios.fingerprint:
        raise ValueError("case14 final GO scenario fingerprint mismatch")
    forbidden = ("tap", "objective", "bound", "point", "cut", "warm")
    if any(token in key for key in gate for token in forbidden):
        raise ValueError("case14 final GO gate leaks optimizer information")
    return gate, gate_path, hashlib.sha256(raw).hexdigest()


def _validate_study(study: MatpowerPSTCase, payload: dict[str, object]) -> None:
    pst = payload["pst"]
    if study.network.source_sha256 != payload["network"]["sha256"]:
        raise ValueError("case14 final network identity mismatch")
    if non_load_case_fingerprint(study.network) != payload["network"]["non_load_fingerprint"]:
        raise ValueError("case14 final non-load network data drift")
    if study.selector_layout.block_sizes != (13, 13, 13, 13):
        raise ValueError("case14 final selector must remain 4 by 13")
    if study.tap_vector_count != CASE14_TAP_COUNT:
        raise ValueError("case14 final analytical tap count must remain 28,561")
    if tuple(device.tap_values for device in study.pst_devices) != (CASE14_TAP_VALUES,) * 4:
        raise ValueError("case14 final tap domain drift")
    if tuple(device.step_deg for device in study.pst_devices) != (CASE14_STEP_DEG,) * 4:
        raise ValueError("case14 final phase-step drift")
    if study.tap_cost((0, 0, 0, 0)) != 0.0 or float(pst["direct_tap_cost"]) != 0.0:
        raise ValueError("case14 final PST direct cost must remain zero")
    cycle = frozenset(case14_cycle_branches())
    if any(device.branch_index not in cycle for device in study.pst_devices):
        raise ValueError("all case14 final PSTs must remain on cycle branches")


def _validate_scenarios(scenarios: MatpowerLoadScenarioSet, payload: dict[str, object]) -> None:
    frozen = payload["scenarios"]
    if scenarios.scenario_names != tuple(frozen["names"]):
        raise ValueError("case14 final scenario names drift")
    if scenarios.nominal_probabilities != tuple(frozen["nominal_probabilities"]):
        raise ValueError("case14 final scenario probabilities drift")
    if tuple(row.factor_sha256 for row in scenarios.scenarios) != tuple(frozen["factor_sha256"]):
        raise ValueError("case14 final scenario factor hashes drift")
    if scenarios.fingerprint != frozen["scenario_set_fingerprint"]:
        raise ValueError("case14 final scenario fingerprint drift")


def _validate_controls(payload: dict[str, object]) -> None:
    invariants = payload["frozen_invariants"]
    main = payload["final_m"]
    if invariants["architecture"] != "pure_factorized_kocuk_luo_v4_path":
        raise ValueError("case14 final architecture drift")
    if main["partition_transfer_mode"] != "full" or main["partition_reference_max_rounds"] != 6:
        raise ValueError("case14 final V4 transfer controls drift")
    if main["ordinary_obbt_solver"] != "GUROBI_NATIVE":
        raise ValueError("case14 final ordinary OBBT solver drift")
    if main["kocuk_leaf_dual_cglp_solver"] != "CLARABEL":
        raise ValueError("case14 final leaf dual solver drift")
    if main["initial_tap_policy"] != "zero_tap_then_master":
        raise ValueError("case14 final initial-tap policy drift")
    if not main["use_leaf_parametric_cuts"]:
        raise ValueError("case14 final leaf-parametric cuts must remain active")
    if payload["independent_b2"]["reads_m_artifact"]:
        raise ValueError("case14 independent B2 may not read M")


def _verify_hash(relative_path: str, expected_sha256: str) -> None:
    path = ROOT / relative_path
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_sha256:
        raise ValueError(f"case14 final input hash mismatch: {relative_path}")
