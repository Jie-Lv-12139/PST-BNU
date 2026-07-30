import hashlib
import json
from pathlib import Path

from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT / "experiments/pst_cycle_identifiability_audit_preregistration.json"
)
RUNNER = ROOT / "experiments/run_pst_cycle_identifiability_audit.py"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration() -> dict[str, object]:
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_audit_is_posthoc_and_cannot_modify_the_algorithm():
    registration = _registration()
    assert registration["status"] == "FROZEN_BEFORE_AUDIT"
    assert registration["claim_scope"] == (
        "POSTHOC_TOPOLOGICAL_IDENTIFIABILITY_AND_GAUGE_EQUIVALENCE_"
        "AUDIT_NOT_OPTIMIZATION_EVIDENCE"
    )
    rule = registration["audit_rule"]
    assert rule["projection_tolerance"] == 1e-9
    assert rule["far_threshold_degrees"] == 10.0
    assert "No master" in rule["enumeration_scope"]
    assert registration["hypotheses_frozen_before_audit"][
        "no_solver_or_algorithm_change_is_authorized"
    ]


def test_primary_and_boundary_evidence_rows_are_all_bound():
    labels = {
        row["label"] for row in _registration()["evidence_rows"]
    }
    assert labels == {
        "case14_three_level_core",
        "case14_five_selector_breadth",
        "case57_three_level_deterministic",
        "case57_three_level_robust",
        "case30_thirteen_position_deterministic",
        "case30_thirteen_position_robust",
        "case14_causal_pair_far_sentinel",
        "case14_restoration_gate_best_far",
        "case14_restoration_m",
        "case118_thirteen_position_boundary",
    }


def test_all_sources_and_runner_are_hash_frozen():
    registration = _registration()
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_is_an_audit_not_a_solver_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "run_pglib_publication_benchmark" not in text
    assert "solve_fixed_tap_acopf" not in text
    assert "build_matpower_perspective_root_floor" not in text
    assert "itertools.product" in text
    assert "formal_domain_materialized" in text
