from __future__ import annotations

import hashlib
import json
from pathlib import Path

try:
    from .build_tpwrs_reproducibility_manifest_v3 import (
        EVIDENCE_FREEZE_COMMIT,
        build,
    )
except ImportError:
    from build_tpwrs_reproducibility_manifest_v3 import (
        EVIDENCE_FREEZE_COMMIT,
        build,
    )


MANIFEST_PATH = (
    "results/experiments/tpwrs_reproducibility_manifest_v3.json"
)
BASE_V2_HASHES = {
    "results/experiments/tpwrs_reproducibility_manifest_v2.json": (
        "5d4468f8339e44febc3bb5db86ab8efd5a34370949ac98bc1009bc68996e03cf"
    ),
    "results/experiments/tpwrs_reproducibility_manifest_v2.md": (
        "1b79a574652c041f4743c14d74a03ddb2ea08bca799f1521c805ddd993aec1e9"
    ),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _rows_match(root: Path, rows: list[dict]) -> bool:
    return all(
        (root / row["path"]).is_file()
        and _sha256(root / row["path"]) == row["sha256"]
        and row["sha256"] == row["expected_sha256"]
        and row["hash_verified"] is True
        for row in rows
    )


def _v2_evidence_rows_match(root: Path) -> bool:
    v2 = _load(
        root
        / "results/experiments/tpwrs_reproducibility_manifest_v2.json"
    )
    return all(
        (root / row["path"]).is_file()
        and _sha256(root / row["path"]) == row["sha256"]
        and row["hash_verified"] is True
        for row in v2["evidence_files"]
    )


def verify(root: Path) -> dict:
    manifest = _load(root / MANIFEST_PATH)
    rebuilt = build()
    frozen_rows = manifest["evidence_files"] + manifest["support_files"]
    checks = {
        "schema_exact": (
            manifest["schema_version"]
            == "tpwrs_reproducibility_manifest_v3_extension"
        ),
        "status_exact": (
            manifest["status"]
            == "PASS_REVISION3_TECHNICAL_EVIDENCE_FREEZE__"
            "SUBMISSION_METADATA_PENDING"
        ),
        "freeze_commit_exact": (
            manifest["evidence_freeze_commit"] == EVIDENCE_FREEZE_COMMIT
        ),
        "base_v2_manifest_hashes_preserved": all(
            (root / path).is_file()
            and _sha256(root / path) == digest
            for path, digest in BASE_V2_HASHES.items()
        ),
        "base_v2_immutable_evidence_rows_match": (
            _v2_evidence_rows_match(root)
        ),
        "revision3_frozen_files_match": _rows_match(root, frozen_rows),
        "revision3_manifest_rebuilds_exactly": manifest == rebuilt,
        "all_recorded_hashes_verified": (
            manifest["all_file_hashes_verified"]
            and all(row["hash_verified"] for row in frozen_rows)
        ),
        "all_semantic_checks_pass": all(
            manifest["semantic_checks"].values()
        ),
        "claim_boundary_exact": (
            manifest["claim_boundary"][
                "technical_revision3_evidence_extension"
            ]
            == "PASS"
            and manifest["claim_boundary"][
                "case14_four_pst_13_position_closure"
            ]
            == "PARTIAL_NO_GO"
            and manifest["claim_boundary"][
                "case14_zero_infeasible_restoration"
            ]
            == "PASS_PHYSICAL_PARTIAL_GAP"
            and manifest["claim_boundary"]["submission_ready"] is False
        ),
    }
    passed = all(checks.values())
    return {
        "status": (
            "PASS_REVISION3_FROZEN_ARTIFACT_INTEGRITY"
            if passed
            else "FAIL_REVISION3_FROZEN_ARTIFACT_INTEGRITY"
        ),
        "checks": checks,
        "frozen_file_count": len(frozen_rows),
        "base_v2_evidence_file_count": len(
            _load(
                root
                / "results/experiments/"
                "tpwrs_reproducibility_manifest_v2.json"
            )["evidence_files"]
        ),
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    result = verify(root)
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["status"].startswith("PASS_"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
