from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_publication_evidence_finalizer_preregistration.json"
)


def _load():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_publication_finalizer_hash_locks_all_source_artifacts():
    record = _load()
    for source in record["source_artifacts"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]
    assert record["adjudication_policy"]["no_solver_calls"] is True
    assert record["adjudication_policy"]["no_artifact_rewrite"] is True


def test_publication_finalizer_requires_same_physics_and_selected_tap():
    gates = _load()["hard_gates"]
    assert gates["same_case"] == "pglib_opf_case30_ieee"
    assert gates["same_pst_branch_indices"] == [0, 17]
    assert gates["same_tap_domain"] == list(range(-6, 7))
    assert gates["same_step_degrees"] == 2.5
    assert gates["same_selected_tap"] == [4, 0]
    assert gates["direct_tap_cost"] == 0.0
    assert gates["profile_a_is_member_of_robust_scenario_set"] is True


def test_publication_finalizer_keeps_strict_robust_and_claim_boundaries():
    record = _load()
    gates = record["hard_gates"]
    assert gates["robust_strict_luo_status"] == "PASS"
    assert gates["robust_integrated_kocuk_luo_status"] == "PASS"
    assert gates["robust_branching_certificate_status"] == "PASS"
    assert gates["robust_selected_tap_original_ac"] is True
    assert gates["robust_factorized_nonenumeration"] is True
    assert record["adjudication_policy"][
        "independent_B2_remains_partial"
    ] is True
    assert "large-network Kocuk-Luo closure" in record[
        "claim_boundary"
    ]["may_not_claim"]
