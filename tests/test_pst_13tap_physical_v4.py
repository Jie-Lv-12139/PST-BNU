import json

from experiments.run_pst_13tap_physical_dual_completion_pilot_v4 import (
    _effective_configuration,
)
from pst_decomp.pst_13tap_physical_v4 import (
    build_physical_closure_v4_bundle,
    load_physical_closure_v4_go_gate,
)


def test_v4_freezes_only_parallel_execution_and_native_kkt_recovery():
    bundle = build_physical_closure_v4_bundle()
    registration = bundle.registration
    invariants = registration["frozen_invariants"]
    theory = registration["theory_controls"]
    pilot = registration["transfer_activation_pilot"]
    assert invariants["architecture"] == "pure_factorized_kocuk_luo"
    assert invariants["initial_tap_vector"] == [0, 0]
    assert invariants["direct_tap_cost"] == 0.0
    assert theory["partition_transfer_mode"] == "full"
    assert theory["fractional_reanchor_interaction_order"] == 1
    assert theory["expected_exact_fractional_reanchor_rows"] == 27
    assert theory["primary_native_selection_order"] == (
        "reference_dual_feasible"
    )
    assert theory["fallback_recovery_order"] == "reference_then_linf"
    assert theory["fallback_recovery_reuses_built_socp"]
    assert theory["retain_original_valid_fallback_on_recovery_failure"]
    assert pilot["scenario_parallel_workers"] == 4
    assert pilot["partition_reference_max_rounds"] == 1
    assert bundle.physical.study.selector_layout.block_sizes == (13, 13)
    assert bundle.physical.study.tap_vector_count == 169


def test_v4_effective_configuration_matches_preregistered_pilot():
    bundle = build_physical_closure_v4_bundle()
    effective = _effective_configuration(bundle)
    assert effective["initial_tap_vector"] == [0, 0]
    assert effective["scenario_parallel_workers"] == 4
    assert effective["scenario_parallel_backend"] == "spawn_process"
    assert effective["partition_reference_max_rounds"] == 1
    assert effective["partition_transfer_mode"] == "full"
    assert effective["fractional_reanchor_interaction_order"] == 1


def test_v4_go_gate_is_boolean_and_hash_only(tmp_path):
    bundle = build_physical_closure_v4_bundle()
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps({
            "schema_version": (
                "pst_13tap_physical_dual_completion_go_gate_v4"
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
    gate, path, digest = load_physical_closure_v4_go_gate(bundle, gate_path)
    assert gate["authorization"] == "GO"
    assert path == gate_path
    assert len(digest) == 64


def test_v4_go_gate_rejects_optimizer_information(tmp_path):
    bundle = build_physical_closure_v4_bundle()
    gate_path = tmp_path / "gate.json"
    gate_path.write_text(
        json.dumps({
            "schema_version": (
                "pst_13tap_physical_dual_completion_go_gate_v4"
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
        load_physical_closure_v4_go_gate(bundle, gate_path)
    except ValueError as exc:
        assert "non-firewalled fields" in str(exc)
    else:
        raise AssertionError("V4 GO gate accepted optimizer information")
