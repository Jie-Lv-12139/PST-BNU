from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .case14_13tap_final import (
    Case14FinalBundle,
    ROOT,
    build_case14_final_bundle,
    load_case14_final_go_gate,
)


DEFAULT_V2_REGISTRATION = (
    ROOT / "experiments" / "case14_13tap_final_v2_preregistration.json"
)
DEFAULT_V2_GO_GATE = (
    ROOT / "results" / "experiments" / "case14_13tap_final_v2_go_gate.json"
)


def build_case14_final_v2_bundle(
    path: str | Path = DEFAULT_V2_REGISTRATION,
    *,
    require_go: bool = False,
    verify_source_freeze: bool = True,
) -> Case14FinalBundle:
    bundle = build_case14_final_bundle(
        path,
        require_go=False,
        verify_source_freeze=verify_source_freeze,
    )
    if bundle.registration.get("protocol_revision") != "v2_stable_pressure_segment":
        raise ValueError("case14 final v2 protocol revision mismatch")
    if not require_go:
        return bundle
    _gate, gate_path, gate_sha256 = load_case14_final_go_gate(
        bundle,
        DEFAULT_V2_GO_GATE,
    )
    return replace(
        bundle,
        go_gate_path=gate_path,
        go_gate_sha256=gate_sha256,
    )
