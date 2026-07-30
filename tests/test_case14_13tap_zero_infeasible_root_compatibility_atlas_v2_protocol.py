from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_v2_preregistration.json"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_v2_is_a_narrow_production_path_correction() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    assert registration["status"] == "FROZEN_BEFORE_ROOT_ATLAS_V2"
    correction = registration["correction_scope"]
    assert correction["production_path_already_used_by_M"]
    assert not correction["changes_Kocuk_or_Luo_mathematics"]
    assert not correction["changes_any_root_or_AC_gate"]
    assert not correction["changes_solver_or_numerical_profile"]
    assert not correction["changes_case_data_or_taps"]
    assert registration["incident"]["scientific_decision_from_v1"] == "NONE"
    assert not registration["incident"]["v1_result_artifact_created"]
    for source in registration["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]


def test_incident_does_not_masquerade_as_no_go() -> None:
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    incident = json.loads(
        (ROOT / registration["incident"]["path"]).read_text(encoding="utf-8")
    )
    assert incident["status"] == "EXECUTION_INCIDENT_NO_SCIENTIFIC_RESULT"
    assert not incident["result_artifact_created"]
    assert incident["diagnosis"]["unchanged_root_status"] == "PASS"
    assert (
        incident["diagnosis"]["production_path_check"][
            "persistent_master_status"
        ]
        == "optimal"
    )


def test_v2_result_remains_partial_if_present() -> None:
    if not RESULT.exists():
        return
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    assert result["schema_version"].endswith("_training_v2")
    assert result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
    assert result["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert result["execution_amendment"]["all_scientific_gates_unchanged"]
