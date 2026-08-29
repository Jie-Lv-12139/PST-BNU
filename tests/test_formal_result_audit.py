from __future__ import annotations

import pytest

from pst_decomp.formal_result_audit import (
    audit_case118_formal_record,
    certified_relative_improvement,
    incumbent_relative_improvement,
    persistent_master_is_certified,
)


ZERO_UPPER = 175_595.48241242545
ZERO_LOWER = 147_744.70668924612
REPORTED_IMPROVEMENT = 0.0939946918
CANDIDATE_UPPER = ZERO_UPPER * (1.0 - REPORTED_IMPROVEMENT)


def _record(*, explicit_zero_oracle: bool = False):
    m_row = {
        "method": "M",
        "status": "PASS",
        "lower_bound": 156_000.0,
        "upper_bound": CANDIDATE_UPPER,
        "gap_percent": 1.95,
        "master_model_build_count": 1,
        "scenario_oracle_calls": 1,
    }
    if explicit_zero_oracle:
        m_row.update({
            "zero_tap_full_oracle_count": 1,
            "initial_full_oracle_tap_vector": [0, 0, 0, 0],
        })
    return {
        "status": "PASS_CASE118_H2_PRESSURE_FORMAL_CLOSURE",
        "zero_incumbent": {
            "objective": ZERO_UPPER,
            "lower_bound": ZERO_LOWER,
        },
        "benchmark": {"rows": [m_row]},
        "checks": {
            "finite_ordered_interval": True,
            "gap_at_most_two_percent": True,
            "material_economic_improvement": True,
            "benefit_exceeds_certified_gap": True,
            "far_nonzero_tap": True,
            "strict_luo": True,
            "integrated_kocuk_luo": True,
            "complete_leaf_dual_frontier": True,
            "final_spatial_certificate": True,
            "selected_tap_original_ac_physical": True,
            "complete_order2_root": True,
            "solver_backed_cut_chain": True,
            "factorized_nonenumeration": True,
            "persistent_master": True,
            "worker_failures_zero": True,
            "full_zero_luo_oracle_still_solved": True,
            "total_active_load_preserved": True,
            "zero_direct_tap_cost": True,
        },
    }


def test_loose_zero_incumbent_cannot_certify_reported_improvement():
    diagnostic = incumbent_relative_improvement(ZERO_UPPER, CANDIDATE_UPPER)
    certified = certified_relative_improvement(ZERO_LOWER, CANDIDATE_UPPER)

    assert diagnostic == pytest.approx(REPORTED_IMPROVEMENT)
    assert certified == pytest.approx(-0.07679281868429134)
    assert diagnostic >= 0.05
    assert certified < 0.05


def test_persistent_master_requires_exactly_one_build():
    assert not persistent_master_is_certified(0)
    assert persistent_master_is_certified(1)
    assert not persistent_master_is_certified(2)
    assert not persistent_master_is_certified(True)


def test_missing_zero_specific_oracle_evidence_fails_closed():
    audit = audit_case118_formal_record(_record())

    assert audit["status"] == "FAIL_CLOSED"
    assert not audit["checks"]["full_zero_luo_oracle_explicitly_proven"]
    assert "full_zero_luo_oracle_explicitly_proven" in audit["failed_checks"]


def test_old_incumbent_based_pass_is_overridden_by_certified_metric():
    audit = audit_case118_formal_record(_record(explicit_zero_oracle=True))

    assert audit["status"] == "FAIL_CLOSED"
    assert audit["diagnostics"][
        "incumbent_relative_improvement_fraction"
    ] == pytest.approx(REPORTED_IMPROVEMENT)
    assert audit["diagnostics"][
        "certified_relative_improvement_fraction"
    ] == pytest.approx(-0.07679281868429134)
    assert not audit["checks"]["material_economic_improvement_certified"]
    assert not audit["checks"][
        "benefit_exceeds_certified_gap_recomputed"
    ]
