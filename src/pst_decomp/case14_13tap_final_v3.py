from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

from .case14_13tap_final import (
    Case14FinalBundle,
    ROOT,
    load_case14_final_go_gate,
)
from .case14_13tap_final_v2 import (
    DEFAULT_V2_REGISTRATION,
    build_case14_final_v2_bundle,
)


DEFAULT_V3_REGISTRATION = (
    ROOT / "experiments" / "case14_13tap_final_v3_preregistration.json"
)
DEFAULT_V3_GO_GATE = (
    ROOT / "results" / "experiments" / "case14_13tap_final_v3_go_gate.json"
)


def build_case14_final_v3_bundle(
    path: str | Path = DEFAULT_V3_REGISTRATION,
    *,
    require_go: bool = False,
    verify_source_freeze: bool = True,
) -> Case14FinalBundle:
    registration_path = Path(path)
    raw = registration_path.read_bytes()
    amendment = json.loads(raw.decode("utf-8"))
    if amendment.get("schema_version") != "case14_13tap_final_v3_preregistration_v1":
        raise ValueError("case14 final v3 schema mismatch")
    if amendment.get("status") != "PREREGISTERED_AFTER_V2_NUMERICAL_FAILURE_BEFORE_V3_M_B2_OR_FINALIZER":
        raise ValueError("case14 final v3 protocol is not frozen")
    v2_raw = DEFAULT_V2_REGISTRATION.read_bytes()
    if hashlib.sha256(v2_raw).hexdigest() != amendment["base_v2_preregistration"]["sha256"]:
        raise ValueError("case14 final v3 base-v2 hash mismatch")
    if verify_source_freeze:
        for source in amendment["source_freeze"]:
            _verify_hash(source["path"], source["sha256"])
    base = build_case14_final_v2_bundle(
        require_go=False,
        verify_source_freeze=False,
    )
    if base.scenarios.fingerprint != amendment["scenario_set_fingerprint"]:
        raise ValueError("case14 final v3 scenario fingerprint drift")
    registration = dict(base.registration)
    registration.update({
        "protocol_revision": "v3_master_selector_numeric_tolerance",
        "algorithm_amendment": amendment["algorithm_amendment"],
        "source_freeze": amendment["source_freeze"],
        "v3_registration": amendment,
    })
    bundle = Case14FinalBundle(
        registration=registration,
        registration_path=registration_path,
        registration_sha256=hashlib.sha256(raw).hexdigest(),
        study=base.study,
        scenarios=base.scenarios,
    )
    if not require_go:
        return bundle
    _gate, gate_path, gate_sha256 = load_case14_final_go_gate(
        bundle,
        DEFAULT_V3_GO_GATE,
    )
    return replace(
        bundle,
        go_gate_path=gate_path,
        go_gate_sha256=gate_sha256,
    )


def _verify_hash(relative_path: str, expected_sha256: str) -> None:
    path = ROOT / relative_path
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_sha256:
        raise ValueError(f"case14 final v3 input hash mismatch: {relative_path}")
