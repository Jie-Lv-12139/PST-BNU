from __future__ import annotations

import pytest

from pst_decomp.value_certificate import (
    ValueCertificateError,
    evaluate_minimization_value_preflight,
)


ZERO_UPPER = 175_595.48241242545
ZERO_LOWER = 147_744.70668924612
REPORTED_INCUMBENT_IMPROVEMENT = 0.0939946918
CANDIDATE_UPPER = ZERO_UPPER * (1.0 - REPORTED_INCUMBENT_IMPROVEMENT)


def test_case118_requires_reference_certificate_before_full_m():
    result = evaluate_minimization_value_preflight(
        reference_lower_bound=ZERO_LOWER,
        reference_upper_bound=ZERO_UPPER,
        candidate_upper_bound=CANDIDATE_UPPER,
        target_relative_improvement=0.05,
    )

    assert result.decision == "TIGHTEN_REFERENCE_BOUND_BEFORE_FULL_M"
    assert result.incumbent_relative_improvement == pytest.approx(
        REPORTED_INCUMBENT_IMPROVEMENT
    )
    assert result.certified_relative_improvement == pytest.approx(
        -0.07679281868429134
    )
    assert result.required_reference_lower_bound == pytest.approx(
        167_463.6201701023
    )
    assert result.reference_lower_bound_shortfall == pytest.approx(
        19_718.9134808562
    )
    assert result.certificate_margin == pytest.approx(
        -18_732.9678068134
    )
    assert result.reference_relative_gap == pytest.approx(
        0.15860758682712306
    )


def test_strong_reference_bound_certifies_target():
    result = evaluate_minimization_value_preflight(
        reference_lower_bound=160.0,
        reference_upper_bound=180.0,
        candidate_upper_bound=150.0,
        target_relative_improvement=0.05,
    )

    assert result.decision == "GO_VALUE_CERTIFIED"
    assert result.certified_relative_improvement == pytest.approx(0.0625)
    assert result.certificate_margin == pytest.approx(2.0)
    assert result.reference_lower_bound_shortfall == 0.0


def test_candidate_below_raw_target_cannot_be_rescued_by_bound_tightening():
    result = evaluate_minimization_value_preflight(
        reference_lower_bound=99.0,
        reference_upper_bound=100.0,
        candidate_upper_bound=97.0,
        target_relative_improvement=0.05,
    )

    assert result.decision == "CANDIDATE_CANNOT_CERTIFY_TARGET"


@pytest.mark.parametrize("target", [-0.01, 1.0, 1.2])
def test_invalid_target_is_rejected(target: float):
    with pytest.raises(ValueCertificateError):
        evaluate_minimization_value_preflight(
            reference_lower_bound=90.0,
            reference_upper_bound=100.0,
            candidate_upper_bound=80.0,
            target_relative_improvement=target,
        )
