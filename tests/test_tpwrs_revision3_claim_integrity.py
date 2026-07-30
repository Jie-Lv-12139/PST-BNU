from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
M_RESULT = (
    ROOT
    / "results/experiments/"
    "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json"
)
FORMAL_GATE = (
    ROOT
    / "results/experiments/"
    "case14_13tap_zero_infeasible_restoration_formal_gate_v1.json"
)
MANUSCRIPT = ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_case14_restoration_result_keeps_exact_partial_boundary() -> None:
    result = _load(M_RESULT)
    row = result["benchmark"]["rows"][0]

    assert result["status"] == "PARTIAL_CASE14_RESTORATION_M_NO_GO"
    assert row["tap_vector"] == [2, -6, 5, 1]
    assert row["lower_bound"] == 2375.6181045988556
    assert row["upper_bound"] == 3259.3033071546342
    assert row["gap_percent"] == 27.11270229487277
    assert row["strict_luo_status"] == "PASS"
    assert row["integrated_kocuk_luo_status"] == "PASS"
    assert row["branching_certificate_status"] == "PASS"
    assert row["missing_dual_leaves"] == 0
    assert row["master_model_build_count"] == 1
    assert row["full_oracle_and_reference_distinct_taps"] == 657
    assert row["cartesian_tap_vector_count"] == 28561
    assert result["scientific_checks"]["factorized_nonenumeration"]
    assert not result["scientific_checks"]["certified_gap"]
    assert not result["zero_tap_percentage_benefit_claimed"]


def test_formal_gate_is_independent_restoration_admission_not_closure() -> None:
    gate = _load(FORMAL_GATE)

    assert gate["status"] == "PASS_FORMAL_RESTORATION_GATE"
    assert gate["claim_mode"] == "ZERO_INFEASIBLE_FEASIBILITY_RESTORATION"
    assert gate["claim_status"] == "PARTIAL_NOT_COMPLETE"
    assert gate["zero_status"] == "EXACT_INFEASIBLE"


def test_manuscript_reports_restoration_result_without_promoting_it() -> None:
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")

    assert "657/28561=2.3003\\%" in manuscript
    assert "27.1127\\% gap" in manuscript
    assert (
        "not full-rank four-PST 13-position or broad large-network closure"
        in manuscript
    )
    assert "gauge-equivalent to canonical $(2,-1,0,1)$" in manuscript
    assert "maximum phase shift is $5^\\circ$, not $15^\\circ$" in manuscript
    assert "complete four-PST 13-position closure" not in manuscript
