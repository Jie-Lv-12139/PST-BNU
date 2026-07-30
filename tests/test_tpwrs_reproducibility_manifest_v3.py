from __future__ import annotations

import hashlib
import json
from pathlib import Path

from experiments.build_tpwrs_reproducibility_manifest_v3 import build
from experiments.verify_tpwrs_release_v3 import verify


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v3.json"
REPORT = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v3.md"
EXPECTED_SHA256 = {
    RAW: "9df9e6c60334f6aea641d9b3da658267559099d6bf5283e21ef876e093325c19",
    REPORT: (
        "5ee96cc938660385a97e261b3880eb847a7bd499c8017faf295e44eab9af3eee"
    ),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load() -> dict:
    return json.loads(RAW.read_text(encoding="utf-8"))


def test_revision3_manifest_is_hash_sealed_and_rebuilds_exactly() -> None:
    for path, expected in EXPECTED_SHA256.items():
        assert _sha256(path) == expected
    record = _load()

    assert record == build()
    assert record["status"] == (
        "PASS_REVISION3_TECHNICAL_EVIDENCE_FREEZE__"
        "SUBMISSION_METADATA_PENDING"
    )
    assert record["all_file_hashes_verified"]
    assert all(record["semantic_checks"].values())


def test_revision3_manifest_freezes_e19_and_bounded_claims() -> None:
    record = _load()
    evidence = {
        row["evidence_id"]: row for row in record["evidence_files"]
    }

    assert len(evidence) == 4
    assert len(record["support_files"]) == 26
    assert evidence["E19b"]["claim_tier"] == "FORMAL_RESTORATION_GATE_PASS"
    assert evidence["E19c"]["claim_tier"] == (
        "PARTIAL_GAP_NO_GO_CORE_CERTIFICATES_PASS"
    )
    assert record["paper_metrics"]["case14_restoration"][
        "combined_taps"
    ] == 657
    assert record["claim_boundary"][
        "case14_zero_infeasible_restoration"
    ] == "PASS_PHYSICAL_PARTIAL_GAP"
    assert record["claim_boundary"][
        "case14_four_pst_13_position_closure"
    ] == "PARTIAL_NO_GO"
    assert not record["claim_boundary"]["submission_ready"]


def test_revision3_portable_verifier_revalidates_v2_and_v3() -> None:
    result = verify(ROOT)

    assert result["status"] == "PASS_REVISION3_FROZEN_ARTIFACT_INTEGRITY"
    assert result["frozen_file_count"] == 30
    assert result["base_v2_evidence_file_count"] == 13
    assert all(result["checks"].values())
