from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT / "results/experiments/tpwrs_reproducibility_manifest_v4.json"
)
CLAIM_AUDIT = ROOT / "results/validation/claim_integrity_audit_v4.md"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_revision4_manifest_hashes_and_semantics_are_complete():
    manifest = _load(MANIFEST)
    assert manifest["status"] == (
        "PASS_REVISION4_CASE_EVIDENCE_FREEZE__"
        "SUBMISSION_METADATA_PENDING"
    )
    assert manifest["all_file_hashes_verified"]
    assert all(manifest["semantic_checks"].values())
    assert all(
        row["verified"]
        for row in (
            *manifest["base_revision3_files"],
            *manifest["evidence_files"],
        )
    )
    assert all(
        row["matches_evidence_freeze_commit"]
        for row in manifest["support_files"]
    )


def test_revision4_support_files_match_the_frozen_commit():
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


def test_revision4_evidence_rows_match_current_artifacts():
    manifest = _load(MANIFEST)
    for row in manifest["evidence_files"]:
        assert _sha256(ROOT / row["path"]) == row["expected_sha256"]
    boundaries = manifest["revision4_boundaries"]
    assert boundaries["case14_full_rank_three_pst_bridge"] == (
        "PARTIAL_NO_GO"
    )
    assert boundaries["case30_independent_b2"] == "PARTIAL_NUMERIC_ERROR"


def test_revision4_claim_audit_and_story_keep_the_exact_boundary():
    audit = CLAIM_AUDIT.read_text(encoding="utf-8")
    matrix = (
        ROOT / "results/validation/tpwrs_case_evidence_matrix.md"
    ).read_text(encoding="utf-8")
    model = (ROOT / "docs/current_mathematical_model.md").read_text(
        encoding="utf-8"
    )
    manuscript = (
        ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")

    assert "Status: PASS" in audit
    assert "case14_full_rank_bridge" in audit
    assert "PARTIAL_NO_GO" in audit
    assert "Full-rank realistic-range bridge boundary" in matrix
    assert "releases one targeted bridge" not in matrix
    assert "## Full-rank case14 bridge resolution" in model
    assert "60/60 exact-infeasible stressed root ranks" in manuscript
    assert "complete four-PST 13-position closure" not in manuscript
