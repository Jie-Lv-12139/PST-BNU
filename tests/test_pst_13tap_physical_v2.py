import json
import math
from pathlib import Path
from unittest.mock import patch

from experiments.run_pst_13tap_physical_transfer_pilot_v2 import (
    _json_safe,
    _transfer_lift_rows,
)
from pst_decomp.matpower_luo_support import network_independent_cost_floor
from pst_decomp.pst_13tap_physical import ROOT
from pst_decomp.pst_13tap_physical_v2 import (
    build_physical_closure_v2_bundle,
    load_physical_closure_v2_go_gate,
)


def _build_historical_v2_bundle(**kwargs):
    return build_physical_closure_v2_bundle(
        verify_source_freeze=False,
        **kwargs,
    )


def test_v2_registration_activates_complete_two_block_pure_transfer_family():
    bundle = _build_historical_v2_bundle()
    theory = bundle.registration["theory_correction"]
    pilot = bundle.registration["transfer_activation_pilot"]
    heavy = bundle.registration["heavy_main_method"]
    assert bundle.physical.study.selector_layout.block_sizes == (13, 13)
    assert theory["partition_transfer_mode"] == "full"
    assert theory["fractional_reanchor_interaction_order"] == 1
    assert theory[
        "expected_exact_fractional_reanchor_rows_from_first_complete_partition"
    ] == 27
    assert theory["perspective_anchor_interaction_order"] == 1
    assert pilot["partition_reference_max_rounds"] == 1
    assert heavy["partition_reference_max_rounds"] == 6
    assert heavy["fractional_reanchor_interaction_order"] == 1
    assert heavy["perspective_anchor_interaction_order"] == 1
    targets = tuple(tuple(tap) for tap in pilot["target_taps"])
    assert len(targets) == 25
    assert len(frozenset(targets)) == 25


def test_v2_registration_source_freeze_rejects_v4_theory_drift():
    try:
        build_physical_closure_v2_bundle()
    except ValueError as exc:
        assert "input hash mismatch" in str(exc)
    else:
        raise AssertionError("V2 source freeze accepted V4 theory drift")


def test_heavy_bundle_does_not_open_v1_development_artifact():
    original = Path.read_bytes

    def guarded_read(path):
        assert path.name != "pst_13tap_physical_m_v1.json"
        return original(path)

    with patch.object(Path, "read_bytes", guarded_read):
        bundle = _build_historical_v2_bundle(
            verify_development_evidence=False
        )
    assert bundle.physical.study.tap_vector_count == 169


def test_v2_go_gate_is_boolean_and_hash_only(tmp_path):
    bundle = _build_historical_v2_bundle()
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps({
            "schema_version": "pst_13tap_physical_transfer_go_gate_v2",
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
    gate, path, digest = load_physical_closure_v2_go_gate(bundle, gate_path)
    assert gate["authorization"] == "GO"
    assert path == gate_path
    assert len(digest) == 64


def test_v2_go_gate_rejects_optimizer_information(tmp_path):
    bundle = _build_historical_v2_bundle()
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps({
            "schema_version": "pst_13tap_physical_transfer_go_gate_v2",
            "authorization": "GO",
            "preregistration_sha256": bundle.registration_sha256,
            "base_physical_preregistration_sha256": (
                bundle.physical.registration_sha256
            ),
            "scenario_set_fingerprint": bundle.physical.scenarios.fingerprint,
            "pilot_artifact_sha256": "a" * 64,
            "tap_vector": [4, 3],
        })
        + "\n",
        encoding="utf-8",
    )
    try:
        load_physical_closure_v2_go_gate(bundle, gate_path)
    except ValueError as exc:
        assert "non-firewalled fields" in str(exc)
    else:
        raise AssertionError("V2 GO gate accepted optimizer information")


def test_transfer_lift_rows_separate_pure_transfer_from_base_master():
    bundle = _build_historical_v2_bundle()
    study = bundle.physical.study
    floor = network_independent_cost_floor(study)

    class ConstantCut:
        def __init__(self, source, value):
            self.source = source
            self._value = value

        def value(self, _selector):
            return self._value

    rows = _transfer_lift_rows(
        study,
        (
            ConstantCut("luo_selected_perspective_dual_cut", floor + 10.0),
            ConstantCut(
                "luo_bnu_cglp_m_partition_core_reanchored_baseline",
                floor + 35.0,
            ),
        ),
        ((0, 0), (4, 0)),
        frozenset({(0, 0)}),
    )
    assert rows == [
        {
            "tap_vector": [0, 0],
            "touched": True,
            "base_master_value": floor + 10.0,
            "full_transfer_value": floor + 35.0,
            "transfer_lift": 25.0,
        },
        {
            "tap_vector": [4, 0],
            "touched": False,
            "base_master_value": floor + 10.0,
            "full_transfer_value": floor + 35.0,
            "transfer_lift": 25.0,
        },
    ]


def test_transfer_pilot_report_converts_temporary_infinities_to_null():
    safe = _json_safe({
        "finite": 1.0,
        "positive_infinity": math.inf,
        "nested": ({"negative_infinity": -math.inf},),
    })
    assert safe == {
        "finite": 1.0,
        "positive_infinity": None,
        "nested": [{"negative_infinity": None}],
    }
    assert json.loads(json.dumps(safe, allow_nan=False)) == safe
