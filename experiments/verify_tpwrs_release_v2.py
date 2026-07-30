from __future__ import annotations

import hashlib
import json
from pathlib import Path

try:
    from experiments.verify_tpwrs_release import verify as verify_v1
except ModuleNotFoundError:
    from verify_tpwrs_release import verify as verify_v1


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_JSON = Path(
    "results/experiments/tpwrs_reproducibility_manifest_v2.json"
)
MANIFEST_MD = Path(
    "results/experiments/tpwrs_reproducibility_manifest_v2.md"
)
EXPECTED_MANIFEST_HASHES = {
    MANIFEST_JSON: (
        "5d4468f8339e44febc3bb5db86ab8efd5a34370949ac98bc1009bc68996e03cf"
    ),
    MANIFEST_MD: (
        "1b79a574652c041f4743c14d74a03ddb2ea08bca799f1521c805ddd993aec1e9"
    ),
}
BUILDER = Path("experiments/build_tpwrs_reproducibility_manifest_v2.py")
EXPECTED_BUILDER_SHA256 = (
    "8fd8336074bbd3eb30a58005f5f14e39138804ec5198ecce3c841af38c596384"
)
EXPECTED_FREEZE_COMMIT = "dd656ba7e7eb35480f3b206c0c31d3d4b53643a9"
EXPECTED_EVIDENCE_IDS = {
    "E15a",
    "E15b",
    "E15c",
    "E15d",
    "E15e",
    "E16a",
    "E16b",
    "E17a",
    "E17b",
    "E17c",
    "E17d",
    "E18a",
    "E18b",
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(root: Path, path: str | Path) -> dict:
    return json.loads((root / path).read_text(encoding="utf-8"))


def _source_semantic_checks(root: Path) -> dict:
    aggregate = _load(
        root,
        "results/experiments/"
        "case30_13tap_publication_evidence_final_v1.json",
    )
    robust = _load(
        root,
        "results/experiments/"
        "case30_13tap_robust_v4_provenance_replication_m_v1.json",
    )["benchmark"]["rows"][0]
    case118 = _load(
        root,
        "results/experiments/case118_full13_m_trajectory_gate_v1.json",
    )
    case14_two = _load(
        root,
        "results/experiments/"
        "case14_13tap_fresh_two_scenario_m_trajectory_gate_v2.json",
    )
    case14_one = _load(
        root,
        "results/experiments/"
        "case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json",
    )
    atlas = _load(
        root,
        "results/experiments/"
        "case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2.json",
    )
    corridor = _load(
        root,
        "results/experiments/"
        "case14_13tap_bus3_corridor_alignment_training_v1.json",
    )
    mechanism = _load(
        root,
        "results/experiments/"
        "case30_13tap_profile_a_physical_mechanism_v1.json",
    )
    manuscript = (
        root / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")
    review = (
        root
        / "docs/reviews/2026-07-30-tpwrs-independent-presubmission-review.md"
    ).read_text(encoding="utf-8")

    return {
        "case30_conjunction_exact": (
            aggregate["status"]
            == "PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL"
            and aggregate["combined_evidence_closed"] is True
            and aggregate["diagnostic_boundaries"]["independent_B2"].startswith(
                "PARTIAL"
            )
        ),
        "case30_access_exact": (
            robust["unique_tap_vectors_evaluated"] == 34
            and robust["full_oracle_and_reference_distinct_taps"] == 38
            and robust["cartesian_tap_vector_count"] == 169
        ),
        "case30_strict_integrated_exact": (
            robust["strict_luo_status"] == "PASS"
            and robust["integrated_kocuk_luo_status"] == "PASS"
        ),
        "case118_boundary_exact": (
            case118["claim_status"] == "PARTIAL_NOT_COMPLETE"
            and case118["checks"]["strict_luo"]
            and case118["checks"]["integrated_kocuk_luo"]
            and not case118["checks"]["trajectory_gap"]
        ),
        "case14_boundary_exact": (
            case14_two["claim_status"] == "PARTIAL_NOT_COMPLETE"
            and case14_two["trajectory_summary"]["upper_bound"] is None
            and case14_one["claim_status"] == "PARTIAL_NOT_COMPLETE"
            and case14_one["checks"]["strict_luo"]
            and case14_one["checks"]["integrated_kocuk_luo"]
            and not case14_one["checks"]["trajectory_gap"]
            and atlas["screen_result"] == "NO_GO"
            and corridor["screen_result"] == "NO_GO"
        ),
        "case30_mechanism_scope_exact": (
            mechanism["status"] == "PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM"
            and mechanism["claim_scope"]
            == "POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY"
            and mechanism["project_complete"] is False
            and mechanism["information_firewall"][
                "screened_result_may_enter_M_B2_or_any_cut"
            ]
            is False
        ),
        "manuscript_count_and_scope_exact": (
            "Full / combined tap vectors & 34 / 38" in manuscript
            and "Full / combined tap vectors & 33 / 38" not in manuscript
            and (
                "38 distinct pure tap vectors, including 34 full-oracle taps"
                in manuscript
            )
            and (
                "not four-PST 13-position or broad large-network closure"
                in manuscript
            )
        ),
        "review_resolution_recorded": (
            "`M2/A2`: resolved by preserving V1" in review
        ),
    }


def verify(root: Path = ROOT) -> dict:
    root = Path(root)
    manifest_hashes = {
        str(path): (
            _sha256(root / path) if (root / path).is_file() else None
        )
        for path in EXPECTED_MANIFEST_HASHES
    }
    manifest_hashes_verified = all(
        manifest_hashes[str(path)] == expected
        for path, expected in EXPECTED_MANIFEST_HASHES.items()
    )
    raw_path = root / MANIFEST_JSON
    if not raw_path.is_file():
        return _result(
            manifest_hashes,
            checks={"manifest_json_readable": False},
            frozen_file_count=0,
        )

    try:
        manifest = json.loads(raw_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _result(
            manifest_hashes,
            checks={"manifest_json_readable": False},
            frozen_file_count=0,
        )

    evidence_rows = manifest.get("evidence_files", [])
    support_rows = manifest.get("support_files", [])
    rows = evidence_rows + support_rows
    file_hashes_verified = bool(rows)
    for row in rows:
        path = root / row["path"]
        actual = _sha256(path) if path.is_file() else None
        file_hashes_verified = file_hashes_verified and (
            actual is not None
            and actual == row.get("sha256")
            and actual == row.get("expected_sha256")
            and row.get("hash_verified") is True
        )

    source_checks = _source_semantic_checks(root)
    base_v1 = verify_v1(root)
    claim = manifest.get("claim_boundary", {})
    checks = {
        "manifest_json_readable": True,
        "manifest_hashes_verified": manifest_hashes_verified,
        "builder_hash_verified": (
            (root / BUILDER).is_file()
            and _sha256(root / BUILDER) == EXPECTED_BUILDER_SHA256
        ),
        "base_v1_verifier_pass": (
            base_v1["status"] == "PASS_FROZEN_ARTIFACT_INTEGRITY"
        ),
        "manifest_status_exact": manifest.get("status") == (
            "PASS_REVISION2_EVIDENCE_EXTENSION__"
            "PARTIAL_PUBLIC_RELEASE_METADATA"
        ),
        "freeze_commit_exact": (
            manifest.get("evidence_freeze_commit") == EXPECTED_FREEZE_COMMIT
        ),
        "frozen_file_counts_exact": (
            len(evidence_rows) == 13
            and len(support_rows) == 19
            and len(rows) == 32
        ),
        "evidence_ids_exact": (
            {row["evidence_id"] for row in evidence_rows}
            == EXPECTED_EVIDENCE_IDS
        ),
        "frozen_file_hashes_verified": file_hashes_verified,
        "recorded_semantic_checks_pass": (
            bool(manifest.get("semantic_checks"))
            and all(manifest["semantic_checks"].values())
        ),
        "source_semantic_checks_pass": all(source_checks.values()),
        "claim_boundary_exact": (
            claim.get("technical_revision2_evidence_extension") == "PASS"
            and claim.get("case30_realistic_range_core") == "PASS"
            and claim.get("case30_independent_b2") == "PARTIAL"
            and claim.get("case14_four_pst_13_position_closure")
            == "PARTIAL_NO_GO"
            and claim.get("case118_broad_network_closure")
            == "PARTIAL_NO_GO"
            and claim.get("public_repository_url") is None
            and claim.get("submission_ready") is False
        ),
    }
    return _result(
        manifest_hashes,
        checks=checks,
        frozen_file_count=len(rows),
        source_semantic_checks=source_checks,
        base_v1_status=base_v1["status"],
    )


def _result(
    manifest_hashes,
    *,
    checks,
    frozen_file_count,
    source_semantic_checks=None,
    base_v1_status=None,
):
    passed = bool(checks) and all(checks.values())
    return {
        "schema_version": "tpwrs_portable_release_verifier_v2",
        "status": (
            "PASS_REVISION2_FROZEN_ARTIFACT_INTEGRITY"
            if passed
            else "FAIL_REVISION2_FROZEN_ARTIFACT_INTEGRITY"
        ),
        "checks": checks,
        "source_semantic_checks": source_semantic_checks or {},
        "manifest_hashes": manifest_hashes,
        "frozen_file_count": frozen_file_count,
        "base_v1_status": base_v1_status,
        "solver_reexecution_claimed": False,
    }


def main() -> None:
    result = verify()
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["status"] != "PASS_REVISION2_FROZEN_ARTIFACT_INTEGRITY":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
