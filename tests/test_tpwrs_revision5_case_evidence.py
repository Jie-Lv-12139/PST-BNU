from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT / "results/experiments/tpwrs_reproducibility_manifest_v5.json"
)
CLAIM_AUDIT = ROOT / "results/validation/claim_integrity_audit_v5.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_revision5_manifest_hashes_and_semantics_are_complete():
    manifest = _load(MANIFEST)
    assert manifest["status"] == (
        "PASS_REVISION5_CASE30_THREE_PST_BRIDGE_FREEZE__"
        "SUBMISSION_METADATA_PENDING"
    )
    assert manifest["all_file_hashes_verified"]
    assert all(manifest["semantic_checks"].values())
    assert all(
        row["verified"]
        for row in (
            *manifest["base_revision4_files"],
            *manifest["evidence_files"],
        )
    )
    assert all(
        row["matches_evidence_freeze_commit"]
        for row in manifest["support_files"]
    )


def test_revision5_support_files_match_the_frozen_commit():
    manifest = _load(MANIFEST)
    commit = manifest["evidence_freeze_commit"]
    for row in manifest["support_files"]:
        completed = subprocess.run(
            ["git", "show", f"{commit}:{row['path']}"],
            cwd=ROOT,
            check=True,
            capture_output=True,
        )
        assert hashlib.sha256(completed.stdout).hexdigest() == row["sha256"]


def test_revision5_evidence_rows_match_current_artifacts():
    manifest = _load(MANIFEST)
    for row in manifest["evidence_files"]:
        assert _sha256(ROOT / row["path"]) == row["expected_sha256"]
    boundaries = manifest["revision5_boundaries"]
    assert boundaries["case30_three_pst_thirteen_position"] == (
        "PARTIAL_NO_GO"
    )
    assert boundaries["case30_independent_b2"] == "PARTIAL_NUMERIC_ERROR"


def test_revision5_claim_audit_keeps_the_exact_boundary():
    audit = CLAIM_AUDIT.read_text(encoding="utf-8")
    manuscript = (
        ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")
    assert "Status: PASS" in audit
    assert "case30_three_pst_bridge" in audit
    assert "PARTIAL_NO_GO" in audit
    assert "no formal gate, M, B2, or finalizer is inferred" in audit
    assert "the frozen five-percent conjunction rejects M" in manuscript
    assert "complete three-PST 13-position closure" not in manuscript
