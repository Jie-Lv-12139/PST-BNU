from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_JSON = Path(
    "results/experiments/tpwrs_reproducibility_manifest_v1.json"
)
MANIFEST_MD = Path(
    "results/experiments/tpwrs_reproducibility_manifest_v1.md"
)
EXPECTED_MANIFEST_HASHES = {
    MANIFEST_JSON: (
        "319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df"
    ),
    MANIFEST_MD: (
        "cd353979926ea1daaed25e916a0594a1ebaef5fce381a6e048d382fa26607457"
    ),
}


def verify(root: Path = ROOT) -> dict:
    root = Path(root)
    manifest_paths = {
        path: root / path for path in EXPECTED_MANIFEST_HASHES
    }
    manifest_hashes = {
        str(path): _sha256(full_path) if full_path.is_file() else None
        for path, full_path in manifest_paths.items()
    }
    manifest_hashes_verified = all(
        manifest_hashes[str(path)] == expected
        for path, expected in EXPECTED_MANIFEST_HASHES.items()
    )

    raw_path = manifest_paths[MANIFEST_JSON]
    if not raw_path.is_file():
        return _early_failure(manifest_hashes, readable=False)

    try:
        manifest = json.loads(raw_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _early_failure(
            manifest_hashes,
            readable=False,
            hashes_verified=manifest_hashes_verified,
        )

    evidence_rows = manifest.get("evidence_files", [])
    support_rows = manifest.get("support_files", [])
    rows = evidence_rows + support_rows
    file_checks = []
    for row in rows:
        path = root / row["path"]
        actual = _sha256(path) if path.is_file() else None
        file_checks.append(
            actual is not None
            and actual == row.get("sha256")
            and actual == row.get("expected_sha256")
            and row.get("hash_verified") is True
        )

    claim_boundary = manifest.get("claim_boundary", {})
    physical13 = manifest.get("paper_metrics", {}).get(
        "realistic_13_position", {}
    )
    checks = {
        "manifest_hashes_verified": manifest_hashes_verified,
        "manifest_json_readable": True,
        "manifest_status_exact": manifest.get("status") == (
            "PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__"
            "PARTIAL_PUBLIC_RELEASE_METADATA"
        ),
        "frozen_file_count_exact": (
            len(evidence_rows) == 28
            and len(support_rows) == 10
            and len(rows) == 38
        ),
        "frozen_file_hashes_verified": bool(rows) and all(file_checks),
        "recorded_semantic_gate_pass": bool(manifest.get("semantic_checks"))
        and all(manifest["semantic_checks"].values()),
        "recorded_environment_gate_pass": bool(
            manifest.get("environment_checks")
        )
        and all(manifest["environment_checks"].values()),
        "claim_boundary_exact": (
            claim_boundary.get("technical_evidence_package") == "PASS"
            and claim_boundary.get("public_repository_url") is None
            and claim_boundary.get("submission_ready") is False
            and claim_boundary.get("realistic_far_tap_physical_evidence")
            == (
                "PASS_PHYSICAL_BENEFIT_AND_NONENUMERATION__"
                "PARTIAL_STRICT_METHOD_CLOSURE"
            )
            and physical13.get("status")
            == "PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE"
            and physical13.get("strict_luo_status") == "PARTIAL"
            and physical13.get("integrated_kocuk_luo_status") == "PARTIAL"
            and physical13.get("benefit_certificate_status")
            == "PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE"
        ),
    }
    return _result(
        manifest_hashes,
        checks=checks,
        frozen_file_count=len(rows),
    )


def _early_failure(manifest_hashes, *, readable, hashes_verified=False):
    return _result(
        manifest_hashes,
        checks={
            "manifest_hashes_verified": hashes_verified,
            "manifest_json_readable": readable,
            "manifest_status_exact": False,
            "frozen_file_count_exact": False,
            "frozen_file_hashes_verified": False,
            "recorded_semantic_gate_pass": False,
            "recorded_environment_gate_pass": False,
            "claim_boundary_exact": False,
        },
        frozen_file_count=0,
    )


def _result(manifest_hashes, *, checks, frozen_file_count):
    passed = bool(checks) and all(checks.values())
    return {
        "schema_version": "tpwrs_portable_release_verifier_v1",
        "status": (
            "PASS_FROZEN_ARTIFACT_INTEGRITY"
            if passed
            else "FAIL_FROZEN_ARTIFACT_INTEGRITY"
        ),
        "checks": checks,
        "manifest_hashes": manifest_hashes,
        "frozen_file_count": frozen_file_count,
        "current_platform_reexecution_claimed": False,
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    result = verify()
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "PASS_FROZEN_ARTIFACT_INTEGRITY":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
