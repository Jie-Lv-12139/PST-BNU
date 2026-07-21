import json
from pathlib import Path
from unittest.mock import patch

from experiments.run_pst_13tap_physical_feasible_anchor_pilot_v3 import (
    _effective_configuration,
)
from pst_decomp.pst_13tap_physical import ROOT
from pst_decomp.pst_13tap_physical_v3 import (
    build_physical_closure_v3_bundle,
    load_physical_closure_v3_go_gate,
)


def _build_historical_v3_bundle(**kwargs):
    return build_physical_closure_v3_bundle(
        verify_source_freeze=False,
        **kwargs,
    )


def test_v3_registration_changes_only_to_existing_zero_first_luo_policy():
    bundle = _build_historical_v3_bundle()
    registration = bundle.registration
    invariants = registration["frozen_invariants"]
    theory = registration["theory_controls"]
    pilot = registration["transfer_activation_pilot"]
    heavy = registration["heavy_main_method"]
    assert invariants["initial_tap_policy"] == "zero_tap_then_master"
    assert invariants["initial_tap_vector"] == [0, 0]
    assert invariants["architecture"] == "pure_factorized_kocuk_luo"
    assert theory["partition_transfer_mode"] == "full"
    assert theory["fractional_reanchor_interaction_order"] == 1
    assert theory[
        "expected_exact_fractional_reanchor_rows_from_first_complete_partition"
    ] == 27
    assert theory["perspective_anchor_interaction_order"] == 1
    assert pilot["partition_reference_max_rounds"] == 1
    assert heavy["partition_reference_max_rounds"] == 6
    assert heavy["initial_tap_policy"] == "zero_tap_then_master"
    assert bundle.physical.study.selector_layout.block_sizes == (13, 13)
    assert bundle.physical.study.tap_vector_count == 169


def test_v3_effective_configuration_reports_actual_pilot_override():
    bundle = _build_historical_v3_bundle()
    effective = _effective_configuration(bundle)
    assert effective["initial_tap_policy"] == "zero_tap_then_master"
    assert effective["initial_tap_vector"] == [0, 0]
    assert effective["partition_reference_max_rounds"] == 1
    assert effective["fractional_reanchor_interaction_order"] == 1
    assert effective["partition_transfer_mode"] == "full"


def test_v3_registration_source_freeze_rejects_v4_theory_drift():
    try:
        build_physical_closure_v3_bundle()
    except ValueError as exc:
        assert "input hash mismatch" in str(exc)
    else:
        raise AssertionError("V3 source freeze accepted V4 theory drift")


def test_v3_heavy_bundle_can_avoid_development_artifacts():
    original = Path.read_bytes

    def guarded_read(path):
        assert path.name not in {
            "pst_13tap_physical_transfer_pilot_v2.json",
            "pst_13tap_physical_prescreen_v1.json",
        }
        return original(path)

    with patch.object(Path, "read_bytes", guarded_read):
        bundle = _build_historical_v3_bundle(
            verify_development_evidence=False
        )
    assert bundle.physical.study.tap_vector_count == 169


def test_v3_go_gate_is_boolean_and_hash_only(tmp_path):
    bundle = _build_historical_v3_bundle()
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps({
            "schema_version": (
                "pst_13tap_physical_feasible_anchor_go_gate_v3"
            ),
            "authorization": "GO",
            "preregistration_sha256": bundle.registration_sha256,
            "base_physical_preregistration_sha256": (
                bundle.physical.registration_sha256
            ),
            "scenario_set_fingerprint": bundle.physical.scenarios.fingerprint,
            "pilot_artifact_sha256": "a" * 64,
        })
        + "\n",
        encoding="utf-8",
    )
    gate, path, digest = load_physical_closure_v3_go_gate(bundle, gate_path)
    assert gate["authorization"] == "GO"
    assert path == gate_path
    assert len(digest) == 64


def test_v3_go_gate_rejects_optimizer_information(tmp_path):
    bundle = _build_historical_v3_bundle()
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps({
            "schema_version": (
                "pst_13tap_physical_feasible_anchor_go_gate_v3"
            ),
            "authorization": "GO",
            "preregistration_sha256": bundle.registration_sha256,
            "base_physical_preregistration_sha256": (
                bundle.physical.registration_sha256
            ),
            "scenario_set_fingerprint": bundle.physical.scenarios.fingerprint,
            "pilot_artifact_sha256": "a" * 64,
            "tap_vector": [0, 0],
        })
        + "\n",
        encoding="utf-8",
    )
    try:
        load_physical_closure_v3_go_gate(bundle, gate_path)
    except ValueError as exc:
        assert "non-firewalled fields" in str(exc)
    else:
        raise AssertionError("V3 GO gate accepted optimizer information")
