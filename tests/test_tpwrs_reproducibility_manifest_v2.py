from __future__ import annotations

import hashlib
import json
from pathlib import Path

from experiments.build_tpwrs_reproducibility_manifest_v2 import build
from experiments.verify_tpwrs_release_v2 import verify


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v2.json"
REPORT = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v2.md"
EXPECTED_SHA256 = {
    RAW: "5d4468f8339e44febc3bb5db86ab8efd5a34370949ac98bc1009bc68996e03cf",
    REPORT: (
        "1b79a574652c041f4743c14d74a03ddb2ea08bca799f1521c805ddd993aec1e9"
    ),
}


def _load() -> dict:
    return json.loads(RAW.read_text(encoding="utf-8"))


def test_revision2_manifest_is_hash_sealed_and_rebuilds_exactly() -> None:
    for path, expected in EXPECTED_SHA256.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    record = _load()
    assert record == build()
    assert record["status"] == (
        "PASS_REVISION2_EVIDENCE_EXTENSION__"
        "PARTIAL_PUBLIC_RELEASE_METADATA"
    )
    assert record["all_file_hashes_verified"]
    assert all(record["semantic_checks"].values())


def test_revision2_manifest_covers_positive_and_negative_evidence() -> None:
    record = _load()
    evidence = {
        row["evidence_id"]: row for row in record["evidence_files"]
    }
    assert len(evidence) == 13
    assert len(record["support_files"]) == 19
    assert evidence["E15a"]["claim_tier"] == (
        "REALISTIC_RANGE_CORE_PASS_B2_PARTIAL"
    )
    assert evidence["E16a"]["claim_tier"] == "NETWORK_SCALE_PARTIAL_NO_GO"
    assert evidence["E17a"]["claim_tier"] == (
        "FOUR_PST_REALISTIC_RANGE_PARTIAL_NO_INCUMBENT"
    )
    assert evidence["E17c"]["claim_tier"] == (
        "FOUR_PST_REALISTIC_RANGE_TRAINING_NO_GO"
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


def test_revision2_portable_verifier_revalidates_v1_and_v2() -> None:
    result = verify(ROOT)
    assert result["status"] == "PASS_REVISION2_FROZEN_ARTIFACT_INTEGRITY"
    assert result["base_v1_status"] == "PASS_FROZEN_ARTIFACT_INTEGRITY"
    assert result["frozen_file_count"] == 32
    assert all(result["checks"].values())
    assert all(result["source_semantic_checks"].values())
