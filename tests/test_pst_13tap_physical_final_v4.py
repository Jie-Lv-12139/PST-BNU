from pathlib import Path

from pst_decomp.pst_13tap_physical import ROOT
from pst_decomp.pst_13tap_physical_final_v4 import (
    build_physical_final_v4_bundle,
)


def test_final_v4_preregistration_freezes_only_declared_scientific_gates():
    bundle = build_physical_final_v4_bundle()
    acceptance = bundle.registration["scientific_acceptance"]

    assert acceptance["hard_gates"] == [
        "far_tap_selection",
        "original_ac",
        "strict_luo",
        "integrated_kocuk_luo",
        "factorized_nonenumeration",
        "benefit_exceeds_certified_gap",
    ]
    assert acceptance["pareto_row_count_policy"] == "diagnostic_only"
    assert bundle.physical.study.selector_layout.block_sizes == (13, 13)
    assert bundle.physical.study.tap_vector_count == 169


def test_final_b2_runner_does_not_open_or_name_the_m_output():
    runner = (
        ROOT / "experiments" / "run_pst_13tap_physical_final_b2_v4.py"
    ).read_text(encoding="utf-8")

    assert "pst_13tap_physical_final_m_v4.json" not in runner
    assert "m_artifact_opened\": \"false" in runner
    assert "m_tap_injected\": \"false" in runner


def test_final_v4_source_freeze_paths_exist():
    bundle = build_physical_final_v4_bundle()

    assert all(
        (Path(ROOT) / row["path"]).is_file()
        for row in bundle.registration["source_freeze"]
    )
