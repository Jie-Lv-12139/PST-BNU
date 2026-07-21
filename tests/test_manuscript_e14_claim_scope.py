from pst_decomp.pst_13tap_physical import ROOT


def test_manuscript_preserves_the_split_e14_claim_scope():
    draft = (
        ROOT / "manuscript" / "pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")

    assert "certified physical benefit and nonenumeration evidence" in draft
    assert "Strict Luo and integrated Kocuk--Luo remain PARTIAL" in draft
    assert "Certified benefit & $>100$ cost units" in draft
    assert "not complete realistic-range Kocuk--Luo closure" in draft
    assert "A hash-sealed manifest freezes commit \\texttt{fe1c58d}" in draft
    assert "\\texttt{919badf}" not in draft
    assert "they are not interpreted as settlement dollars" in draft
    assert "single-period base-topology ACOPF studies" in draft
    assert "the observed improvement is not certified" not in draft
    assert "It establishes neither certified zero-to-selected benefit" not in draft


def test_asset_register_preserves_the_split_e14_claim_scope():
    register = (ROOT / "manuscript" / "asset_register.md").read_text(
        encoding="utf-8"
    )
    normalized = " ".join(register.split())

    assert "PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE" in register
    assert "strictly more than" in normalized
    assert "strict Luo, integrated Kocuk--Luo, B2 corroboration" in normalized
    assert "complete 13-position Kocuk--Luo closure" in normalized
    assert "not be described as certified far-tap benefit" not in register


def test_closest_two_stage_ac_prior_art_is_cited_and_positioned():
    draft = (
        ROOT / "manuscript" / "pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")
    bibliography = (ROOT / "manuscript" / "references.bib").read_text(
        encoding="utf-8"
    )

    assert draft.count("\\cite{phan2014twostage}") >= 2
    assert draft.count("\\cite{lan2021stochastic}") >= 2
    assert "doi     = {10.1145/2553084}" in bibliography
    assert "doi     = {10.1016/j.ijepes.2021.107140}" in bibliography
