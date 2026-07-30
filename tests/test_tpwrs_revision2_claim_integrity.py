from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
ROBUST_M = (
    ROOT
    / "results/experiments/"
    "case30_13tap_robust_v4_provenance_replication_m_v1.json"
)
AGGREGATE = (
    ROOT
    / "results/experiments/"
    "case30_13tap_publication_evidence_final_v1.json"
)
MECHANISM = (
    ROOT
    / "results/experiments/"
    "case30_13tap_profile_a_physical_mechanism_v1.json"
)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_case30_access_counts_match_the_authoritative_artifacts() -> None:
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    robust = _load(ROBUST_M)["benchmark"]["rows"][0]
    aggregate = _load(AGGREGATE)["evidence_summary"]

    assert robust["unique_tap_vectors_evaluated"] == 34
    assert robust["full_oracle_and_reference_distinct_taps"] == 38
    assert aggregate["robust_combined_tap_access"] == 38
    assert "Full / combined tap vectors & 34 / 38" in manuscript
    assert "Full / combined tap vectors & 33 / 38" not in manuscript
    assert (
        "38 distinct pure tap vectors, including 34 full-oracle taps"
        in manuscript
    )


def test_case30_mechanism_claim_stays_post_m_and_interpretive() -> None:
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    result = _load(MECHANISM)

    assert result["status"] == "PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM"
    assert result["claim_scope"] == (
        "POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY"
    )
    assert not result["information_firewall"]["tap_search_allowed"]
    assert result["mechanism_summary"]["interpretation_only"]
    assert "congestion-relieving redispatch rather than loss reduction" in (
        manuscript
    )
    assert "it does not claim an exact zero-tap optimum" in manuscript
