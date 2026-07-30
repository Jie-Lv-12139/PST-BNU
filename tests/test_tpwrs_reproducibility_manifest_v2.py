from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v2.json"
REPORT = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v2.md"
EXPECTED_SHA256 = {
    RAW: "5d4468f8339e44febc3bb5db86ab8efd5a34370949ac98bc1009bc68996e03cf",
    REPORT: (
        "1b79a574652c041f4743c14d74a03ddb2ea08bca799f1521c805ddd993aec1e9"
    ),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load() -> dict:
    return json.loads(RAW.read_text(encoding="utf-8"))


def test_revision2_manifest_bytes_remain_immutable() -> None:
    for path, expected in EXPECTED_SHA256.items():
        assert _sha256(path) == expected
    record = _load()
    assert record["status"] == (
        "PASS_REVISION2_EVIDENCE_EXTENSION__"
        "PARTIAL_PUBLIC_RELEASE_METADATA"
    )
    assert record["all_file_hashes_verified"]
    assert all(record["semantic_checks"].values())


def test_revision2_immutable_evidence_rows_still_match_current_files() -> None:
    record = _load()

    for row in record["evidence_files"]:
        path = ROOT / row["path"]
        assert path.is_file()
        assert _sha256(path) == row["sha256"]
        assert row["hash_verified"]


def test_revision2_revision_sources_are_historical_not_rebuilt_in_place() -> None:
    record = _load()
    manuscript_row = next(
        row
        for row in record["support_files"]
        if row["path"] == "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    )

    assert _sha256(ROOT / manuscript_row["path"]) != manuscript_row["sha256"]
    assert "Revision-2 manuscript source" == manuscript_row["role"]


def test_revision2_claim_boundary_remains_narrow() -> None:
    record = _load()
    evidence = {
        row["evidence_id"]: row for row in record["evidence_files"]
    }

    assert len(evidence) == 13
    assert evidence["E15a"]["claim_tier"] == (
        "REALISTIC_RANGE_CORE_PASS_B2_PARTIAL"
    )
    assert evidence["E16a"]["claim_tier"] == "NETWORK_SCALE_PARTIAL_NO_GO"
    assert evidence["E17a"]["claim_tier"] == (
        "FOUR_PST_REALISTIC_RANGE_PARTIAL_NO_INCUMBENT"
    )
    assert evidence["E18a"]["claim_tier"] == "PHYSICAL_INTERPRETATION_PASS"
    assert record["claim_boundary"]["case30_realistic_range_core"] == "PASS"
    assert record["claim_boundary"]["case30_independent_b2"] == "PARTIAL"
    assert record["claim_boundary"][
        "case14_four_pst_13_position_closure"
    ] == "PARTIAL_NO_GO"
    assert record["claim_boundary"]["case118_broad_network_closure"] == (
        "PARTIAL_NO_GO"
    )
