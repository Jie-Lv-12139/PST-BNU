from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .pst_13tap_physical import (
    ROOT,
    PhysicalStudyBundle,
    build_preregistered_physical_bundle,
)


DEFAULT_V3_REGISTRATION = (
    ROOT
    / "experiments"
    / "pst_13tap_physical_feasible_anchor_v3_preregistration.json"
)
DEFAULT_V3_GO_GATE = (
    ROOT
    / "results"
    / "experiments"
    / "pst_13tap_physical_feasible_anchor_pilot_v3_go_gate.json"
)


@dataclass(frozen=True)
class PhysicalClosureV3Bundle:
    registration: dict[str, object]
    registration_path: Path
    registration_sha256: str
    physical: PhysicalStudyBundle


def load_physical_closure_v3_preregistration(
    path: str | Path = DEFAULT_V3_REGISTRATION,
) -> tuple[dict[str, object], Path, str]:
    registration_path = Path(path)
    raw = registration_path.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if payload.get("schema_version") != (
        "pst_13tap_physical_feasible_anchor_v3_preregistration_v1"
    ):
        raise ValueError("13-position physical closure V3 schema mismatch")
    if payload.get("status") != "PREREGISTERED_BEFORE_V3_PILOT_OR_HEAVY_RUN":
        raise ValueError("13-position physical closure V3 is not frozen")
    return payload, registration_path, hashlib.sha256(raw).hexdigest()


def build_physical_closure_v3_bundle(
    path: str | Path = DEFAULT_V3_REGISTRATION,
    *,
    verify_development_evidence: bool = True,
    verify_source_freeze: bool = True,
) -> PhysicalClosureV3Bundle:
    payload, registration_path, registration_sha256 = (
        load_physical_closure_v3_preregistration(path)
    )
    base = payload["base_physical_protocol"]
    _verify_hash(base["path"], base["sha256"])
    if verify_development_evidence:
        development = payload["development_evidence"]
        _verify_hash(
            development["v2_result_path"],
            development["v2_result_sha256"],
        )
        zero = development["zero_feasibility_basis"]
        _verify_hash(zero["prescreen_path"], zero["prescreen_sha256"])
    if verify_source_freeze:
        for source in payload["source_freeze"]:
            _verify_hash(source["path"], source["sha256"])
    physical = build_preregistered_physical_bundle(ROOT / base["path"])
    expected_fingerprint = payload["frozen_invariants"][
        "scenario_set_fingerprint"
    ]
    if physical.scenarios.fingerprint != expected_fingerprint:
        raise ValueError("physical closure V3 scenario fingerprint mismatch")
    _validate_v3_controls(payload, physical)
    return PhysicalClosureV3Bundle(
        registration=payload,
        registration_path=registration_path,
        registration_sha256=registration_sha256,
        physical=physical,
    )


def load_physical_closure_v3_go_gate(
    bundle: PhysicalClosureV3Bundle,
    path: str | Path = DEFAULT_V3_GO_GATE,
) -> tuple[dict[str, object], Path, str]:
    gate_path = Path(path)
    raw = gate_path.read_bytes()
    gate = json.loads(raw.decode("utf-8"))
    expected_keys = {
        "schema_version",
        "authorization",
        "preregistration_sha256",
        "base_physical_preregistration_sha256",
        "scenario_set_fingerprint",
        "pilot_artifact_sha256",
    }
    if set(gate) != expected_keys:
        raise ValueError("physical closure V3 GO gate has non-firewalled fields")
    if gate["schema_version"] != (
        "pst_13tap_physical_feasible_anchor_go_gate_v3"
    ):
        raise ValueError("physical closure V3 GO gate schema mismatch")
    if gate["authorization"] != "GO":
        raise ValueError("physical closure V3 heavy run is not authorized")
    if gate["preregistration_sha256"] != bundle.registration_sha256:
        raise ValueError("physical closure V3 GO gate registration mismatch")
    if gate["base_physical_preregistration_sha256"] != (
        bundle.physical.registration_sha256
    ):
        raise ValueError("physical closure V3 base protocol mismatch")
    if gate["scenario_set_fingerprint"] != bundle.physical.scenarios.fingerprint:
        raise ValueError("physical closure V3 GO gate scenario mismatch")
    forbidden = ("tap", "objective", "bound", "point", "cut", "warm")
    if any(token in key for key in gate for token in forbidden):
        raise ValueError("physical closure V3 GO gate leaks optimizer information")
    return gate, gate_path, hashlib.sha256(raw).hexdigest()


def _validate_v3_controls(payload, physical):
    invariants = payload["frozen_invariants"]
    theory = payload["theory_controls"]
    pilot = payload["transfer_activation_pilot"]
    heavy = payload["heavy_main_method"]
    if invariants["initial_tap_policy"] != "zero_tap_then_master":
        raise ValueError("V3 must use the existing zero-first Luo policy")
    if tuple(invariants["initial_tap_vector"]) != (0, 0):
        raise ValueError("V3 initial tap must be exactly zero")
    if theory["partition_transfer_mode"] != "full":
        raise ValueError("V3 must retain the full pure transfer family")
    if theory["fractional_reanchor_interaction_order"] != 1:
        raise ValueError("two-PST V3 fractional order must be exactly one")
    if theory[
        "expected_exact_fractional_reanchor_rows_from_first_complete_partition"
    ] != 27:
        raise ValueError("two-PST V3 must require exactly 27 fractional rows")
    if theory["perspective_anchor_interaction_order"] != 1:
        raise ValueError("V3 perspective anchors must remain factorized order one")
    if pilot["partition_reference_max_rounds"] != 1:
        raise ValueError("V3 pilot must use exactly one reference round")
    if heavy["partition_reference_max_rounds"] != 6:
        raise ValueError("V3 heavy M must use six reference rounds")
    if heavy["initial_tap_policy"] != "zero_tap_then_master":
        raise ValueError("V3 heavy M initial policy mismatch")
    if physical.study.selector_layout.block_sizes != (13, 13):
        raise ValueError("V3 physical selector must remain 13 by 13")
    if physical.study.tap_vector_count != 169:
        raise ValueError("V3 analytical tap count must remain 169")


def _verify_hash(relative_path: str, expected_sha256: str) -> None:
    path = ROOT / relative_path
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected_sha256:
        raise ValueError(f"physical closure V3 input hash mismatch: {relative_path}")
