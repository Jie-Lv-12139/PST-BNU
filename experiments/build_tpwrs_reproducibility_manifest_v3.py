from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v3.json"
REPORT = OUTPUT.with_suffix(".md")
EVIDENCE_FREEZE_COMMIT = "309717ff86d7bd02b9c6daf64cfcf2c36548a10a"
GENERATED_AT_UTC = "2026-07-30T17:54:01+00:00"
BASE_MANIFESTS = {
    "results/experiments/tpwrs_reproducibility_manifest_v2.json": (
        "5d4468f8339e44febc3bb5db86ab8efd5a34370949ac98bc1009bc68996e03cf"
    ),
    "results/experiments/tpwrs_reproducibility_manifest_v2.md": (
        "1b79a574652c041f4743c14d74a03ddb2ea08bca799f1521c805ddd993aec1e9"
    ),
}


@dataclass(frozen=True)
class FrozenFile:
    evidence_id: str
    path: str
    sha256: str
    role: str
    claim_tier: str


EVIDENCE_FILES = (
    FrozenFile(
        "E19a",
        "results/experiments/"
        "case14_13tap_zero_infeasible_root_placement_training_v1.json",
        "6c6f5fec5f0391329f4ac163725d56cd51fd8371e691e4b94df8a6904a03a68f",
        "firewalled case14 root-placement training screen",
        "TRAINING_PARTIAL_NO_GO",
    ),
    FrozenFile(
        "E19b",
        "results/experiments/"
        "case14_13tap_zero_infeasible_restoration_formal_gate_v1.json",
        "c720cc7e950604f281f7263f17a2570784d65439f07ab8dd57863b8c7cc436d0",
        "independent formal feasibility-restoration admission gate",
        "FORMAL_RESTORATION_GATE_PASS",
    ),
    FrozenFile(
        "E19c",
        "results/experiments/"
        "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json",
        "5134d36077d577ce82305d6590f475735b2331b9ffe97b4c485290e49229c57b",
        "formal four-PST 13-position Kocuk-Luo M result",
        "PARTIAL_GAP_NO_GO_CORE_CERTIFICATES_PASS",
    ),
    FrozenFile(
        "E19d",
        "results/experiments/"
        "case14_13tap_zero_infeasible_restoration_deterministic_m_v1.md",
        "43daecab6d45a5828bd0fb07aa94df02905fce14619d8506e9db12914769d305",
        "human-readable formal M report",
        "PARTIAL_GAP_NO_GO_REPORT",
    ),
)


SUPPORT_FILES = (
    FrozenFile(
        "P19a",
        "experiments/"
        "case14_13tap_zero_infeasible_root_placement_preregistration.json",
        "9d05fd6d2da8ff8bd31af5c74b517631c8a88e5f0068a31e9e83d1fcdd9964f0",
        "root-placement screen preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P19b",
        "experiments/"
        "case14_13tap_zero_infeasible_restoration_formal_scenario_v1.json",
        "43abe411714dea357059443c4633e41baf9f328e6458fd9b09a86261e88c71fd",
        "factor-only formal scenario",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P19c",
        "experiments/"
        "case14_13tap_zero_infeasible_restoration_formal_gate_preregistration.json",
        "a3229fd9d653c9b4e591531f352587c35a7d9698dfaebfd15370116804ac3acc",
        "formal restoration gate preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P19d",
        "experiments/"
        "case14_13tap_zero_infeasible_restoration_m_go_token_v1.json",
        "5be90c9a9ec1fe1f7b655ab838f1e034499d60a8061f3682f5b39bdb6ade5e57",
        "hash-only formal M authorization token",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P19e",
        "experiments/"
        "case14_13tap_zero_infeasible_restoration_deterministic_m_"
        "preregistration.json",
        "3c39e776e1f33de58cb3594efae1937c06c3d88a3ddd70b3d8a41614a429a052",
        "formal deterministic M preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "R19a",
        "experiments/"
        "run_case14_13tap_zero_infeasible_root_placement_screen.py",
        "fd1e0041359724c95d510dfaeb3d8f006d0ce78b6bf107a9fb3d58cc8034ca76",
        "root-placement screen entry point",
        "REPRODUCTION_ENTRYPOINT",
    ),
    FrozenFile(
        "R19b",
        "experiments/"
        "run_case14_13tap_zero_infeasible_restoration_formal_gate.py",
        "4c9b1d575d24b514691ee2e0b1ed93fcf5f6b0c6c41f72ae16cd6a37db258b44",
        "formal restoration gate entry point",
        "REPRODUCTION_ENTRYPOINT",
    ),
    FrozenFile(
        "R19c",
        "experiments/"
        "run_case14_13tap_zero_infeasible_restoration_deterministic_m.py",
        "876fb17a7e09b0a3261237b0c2c1502d526a7af9b5487bcc4eea29c38d96f287",
        "formal deterministic M entry point",
        "REPRODUCTION_ENTRYPOINT",
    ),
    FrozenFile(
        "D19a",
        "manuscript/pst_kocuk_luo_tpwrs_draft.tex",
        "bff8043be6eabfef4f983ecfc0cd7904ecb07798f161fc415a493e9af1719784",
        "Revision-3 manuscript source",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D19b",
        "manuscript/asset_register.md",
        "fe1286f3287b998a29e23e7f39bda5a3542f7172194cf2775c71b9c8416c6184",
        "E1-E19 theory-code-test and evidence register",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D19c",
        "manuscript/revision_v3_log.md",
        "024bd12bd70a1f4f7942b4749fc1e2593df4936da398fb481e54244027893fa3",
        "Revision-3 change log",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D19d",
        "results/validation/tpwrs_case_evidence_matrix.md",
        "913f63ca29a7cfed9f5e3c2aff1e23dd7b2285f65731ebc4a5107fe15804f309",
        "authoritative bounded case-evidence matrix",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D19e",
        "results/validation/trans_readiness_audit.md",
        "ab76fdca6c965b01779f5a21bb78d55f1773903e7265ae3d491d50750ca5df41",
        "bounded technical readiness report",
        "REVISION_AUDIT",
    ),
    FrozenFile(
        "D19f",
        "results/validation/claim_integrity_audit.md",
        "6d04c1636bd7657e667735e11b5bed4129532e125b1ea9a5c56b496b80e32962",
        "Revision-3 manuscript claim gate",
        "REVISION_AUDIT",
    ),
    FrozenFile(
        "D19g",
        "docs/current_mathematical_model.md",
        "3a6d77ebd952663de2f88cdb7082c7c465acee5cb7df588439ed9d50ae91847d",
        "current mathematical model and extended-value recourse boundary",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D19h",
        "docs/project_log/2026-07-06-evidence-and-roadmap.md",
        "ee0f06f333fa35e267774d7c1858f7a3e73cd10b93cd41ab3b7a1a1802402287",
        "chronological experiment and decision ledger",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "S19a",
        "src/pst_decomp/readiness.py",
        "e04fc5ff08c5c841c9eede9c0f50775035a388e03897cff851977db42dce09f3",
        "structured readiness evaluator",
        "AUDIT_SOURCE",
    ),
    FrozenFile(
        "S19b",
        "src/pst_decomp/readiness_registry.py",
        "b7efc0db9f4e0edbf748e56c5f74f48aae796913d83a04d8650864be18e63037",
        "Revision-3 readiness registry composition",
        "AUDIT_SOURCE",
    ),
    FrozenFile(
        "S19c",
        "src/pst_decomp/readiness_registry_revision3.py",
        "d62b6ca18e5a5627e72b79ede5cb1577fae380d9c178841d5ea810fe949065f2",
        "Revision-3 evidence bindings and accepted statuses",
        "AUDIT_SOURCE",
    ),
    FrozenFile(
        "S19d",
        "src/pst_decomp/readiness_registry_types.py",
        "91595b1e4bb28eca4fc700a357a1181b4f7ba1ee542fd42dfc46c7e13594e9db",
        "structured evidence specification",
        "AUDIT_SOURCE",
    ),
    FrozenFile(
        "S19e",
        "src/pst_decomp/claim_integrity.py",
        "71d0a876bf2170b836f7db2e764c0e19e300fbd1bfaeae79d9427c735f65b56a",
        "Revision-3 artifact and manuscript claim gate",
        "AUDIT_SOURCE",
    ),
    FrozenFile(
        "T19a",
        "tests/test_readiness.py",
        "68c68944f6b34491d36e06c7f9558249ca9691a9b173c99e8d1e892042d57645",
        "structured readiness regression tests",
        "TEST_SOURCE",
    ),
    FrozenFile(
        "T19b",
        "tests/test_claim_integrity.py",
        "89a1190120ae2be312d1e44cc4727ee24287afd410776b469f66549630dc67eb",
        "Revision-3 claim-gate regression tests",
        "TEST_SOURCE",
    ),
    FrozenFile(
        "T19c",
        "tests/test_tpwrs_revision3_claim_integrity.py",
        "e11209e861c29240722536862e3815f54034407466c906d80eb14d9a8223e0be",
        "manuscript-to-E19 regression tests",
        "TEST_SOURCE",
    ),
    FrozenFile(
        "T19d",
        "tests/"
        "test_case14_13tap_zero_infeasible_restoration_formal_artifact.py",
        "5e806e148d80e2c79c0a76824fe50f929274c6245319c451d0fe1f15d10441b1",
        "formal gate artifact regression tests",
        "TEST_SOURCE",
    ),
    FrozenFile(
        "T19e",
        "tests/test_case14_13tap_zero_infeasible_restoration_m_artifact.py",
        "7a625778dc1c913bd113ee95434dc0e9b5f513ea7bfe82e553170bc4271564c5",
        "formal M artifact regression tests",
        "TEST_SOURCE",
    ),
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def _freeze_rows(files: tuple[FrozenFile, ...]) -> list[dict]:
    rows = []
    for item in files:
        path = ROOT / item.path
        actual = _sha256(path) if path.is_file() else None
        row = asdict(item)
        row["expected_sha256"] = item.sha256
        row["sha256"] = actual
        row["hash_verified"] = actual == item.sha256
        rows.append(row)
    return rows


def _semantic_checks() -> tuple[dict, dict]:
    training = _load(EVIDENCE_FILES[0].path)
    formal_gate = _load(EVIDENCE_FILES[1].path)
    m_result = _load(EVIDENCE_FILES[2].path)
    m_row = m_result["benchmark"]["rows"][0]
    m_prereg = _load(SUPPORT_FILES[4].path)
    v2 = _load(next(iter(BASE_MANIFESTS)))
    manuscript = (
        ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")
    readiness = (
        ROOT / "results/validation/trans_readiness_audit.md"
    ).read_text(encoding="utf-8")
    claim_audit = (
        ROOT / "results/validation/claim_integrity_audit.md"
    ).read_text(encoding="utf-8")

    required_m_passes = {
        "complete_cglp_created",
        "complete_dual_frontier",
        "factorized_nonenumeration",
        "far_tap_selection",
        "final_spatial_certificate",
        "integrated_kocuk_luo",
        "persistent_master",
        "scenario_worker_failures_zero",
        "selected_tap_original_ac",
        "strict_luo",
        "zero_direct_tap_cost",
    }
    checks = {
        "base_v2_manifest_hashes_preserved": all(
            (ROOT / path).is_file() and _sha256(ROOT / path) == expected
            for path, expected in BASE_MANIFESTS.items()
        ),
        "base_v2_was_pass_when_frozen": (
            v2["all_file_hashes_verified"]
            and all(v2["semantic_checks"].values())
        ),
        "training_boundary_preserved": (
            training["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
            and training["screen_result"] == "NO_GO"
            and training["claim_status"] == "PARTIAL_NOT_COMPLETE"
        ),
        "formal_restoration_gate_exact": (
            formal_gate["status"] == "PASS_FORMAL_RESTORATION_GATE"
            and formal_gate["claim_mode"]
            == "ZERO_INFEASIBLE_FEASIBILITY_RESTORATION"
            and formal_gate["zero_status"] == "EXACT_INFEASIBLE"
            and formal_gate["first_physical_far_rank"] == 4
            and len(formal_gate["physical_far_taps"]) == 6
            and formal_gate["root"]["status"] == "PASS"
            and formal_gate["worker_failure_count"] == 0
            and formal_gate["unresolved_original_ac_count"] == 0
        ),
        "formal_m_status_remains_partial": (
            m_result["status"] == "PARTIAL_CASE14_RESTORATION_M_NO_GO"
            and m_row["status"] == "PARTIAL"
            and m_row["termination_reason"] == "wall_time_limit"
        ),
        "formal_m_far_tap_and_interval_exact": (
            m_row["tap_vector"] == [2, -6, 5, 1]
            and m_row["lower_bound"] == 2375.6181045988556
            and m_row["upper_bound"] == 3259.3033071546342
            and m_row["gap_percent"] == 27.11270229487277
        ),
        "formal_m_core_certificates_pass": (
            all(m_result["scientific_checks"][key] for key in required_m_passes)
            and not m_result["scientific_checks"]["benchmark_method_status"]
            and not m_result["scientific_checks"]["certified_gap"]
            and m_row["strict_luo_status"] == "PASS"
            and m_row["integrated_kocuk_luo_status"] == "PASS"
            and m_row["branching_certificate_status"] == "PASS"
            and m_row["missing_dual_leaves"] == 0
        ),
        "formal_m_access_and_master_exact": (
            m_row["master_model_build_count"] == 1
            and m_row["unique_tap_vectors_evaluated"] == 651
            and m_row["full_oracle_and_reference_distinct_taps"] == 657
            and m_row["cartesian_tap_vector_count"] == 28561
        ),
        "zero_infeasible_value_semantics_preserved": (
            m_result["zero_tap_percentage_benefit_claimed"] is False
            and "percentage objective benefit relative to infeasible zero tap"
            in m_prereg["claim_scope"]["not_claimed"]
        ),
        "failed_m_stops_b2_and_finalizer": (
            m_prereg["stopping_rule"]["if_any_m_gate_fails"]
            == "Freeze PARTIAL and do not rerun unchanged or launch B2/finalization."
        ),
        "manuscript_boundary_exact": (
            "657/28561=2.3003\\%" in manuscript
            and "27.1127\\% gap" in manuscript
            and "not four-PST 13-position or broad large-network closure"
            in manuscript
            and "complete four-PST 13-position closure" not in manuscript
        ),
        "readiness_gate_pass": (
            "Status: PASS" in readiness
            and "technical_evidence_ready__submission_metadata_pending"
            in readiness
            and "27.1127-percent interval" in readiness
        ),
        "claim_integrity_gate_pass": (
            "Status: PASS" in claim_audit
            and (
                "revision3_technical_claims_verified__"
                "submission_metadata_pending"
            )
            in claim_audit
            and "case14_four_pst_13_position_partial" in claim_audit
        ),
    }
    metrics = {
        "case14_restoration": {
            "selected_tap": m_row["tap_vector"],
            "phase_degrees": [
                2.5 * value for value in m_row["tap_vector"]
            ],
            "lower_bound": m_row["lower_bound"],
            "upper_bound": m_row["upper_bound"],
            "gap_percent": m_row["gap_percent"],
            "full_oracle_taps": m_row["unique_tap_vectors_evaluated"],
            "combined_taps": m_row[
                "full_oracle_and_reference_distinct_taps"
            ],
            "cartesian_tap_vectors": m_row["cartesian_tap_vector_count"],
            "cglp_rows": m_row["cuts_by_family"]["cglp"],
            "parametric_obbt_rows": m_row["cuts_by_family"][
                "parametric_obbt"
            ],
            "feasibility_no_goods": m_row["cuts_by_family"][
                "feasibility_no_good"
            ],
        },
    }
    return checks, metrics


def build() -> dict:
    evidence_rows = _freeze_rows(EVIDENCE_FILES)
    support_rows = _freeze_rows(SUPPORT_FILES)
    semantic_checks, paper_metrics = _semantic_checks()
    all_hashes = all(
        row["hash_verified"] for row in evidence_rows + support_rows
    )
    passed = all_hashes and all(semantic_checks.values())

    return {
        "schema_version": "tpwrs_reproducibility_manifest_v3_extension",
        "status": (
            "PASS_REVISION3_TECHNICAL_EVIDENCE_FREEZE__"
            "SUBMISSION_METADATA_PENDING"
            if passed
            else "FAIL_REVISION3_TECHNICAL_EVIDENCE_FREEZE"
        ),
        "generated_at_utc": GENERATED_AT_UTC,
        "evidence_freeze_commit": EVIDENCE_FREEZE_COMMIT,
        "base_manifest": {
            "schema_version": "tpwrs_reproducibility_manifest_v2_extension",
            "scope": "E1-E18",
            "files": [
                {"path": path, "sha256": digest}
                for path, digest in BASE_MANIFESTS.items()
            ],
            "preserved": semantic_checks[
                "base_v2_manifest_hashes_preserved"
            ],
        },
        "extension_scope": "E19_AND_REVISION3_BOUNDED_CLAIM_GATE",
        "evidence_files": evidence_rows,
        "support_files": support_rows,
        "all_file_hashes_verified": all_hashes,
        "semantic_checks": semantic_checks,
        "paper_metrics": paper_metrics,
        "claim_boundary": {
            "technical_revision3_evidence_extension": (
                "PASS" if passed else "FAIL"
            ),
            "case30_realistic_range_core": "PASS",
            "case30_independent_b2": "PARTIAL",
            "case14_four_pst_13_position_closure": "PARTIAL_NO_GO",
            "case14_zero_infeasible_restoration": "PASS_PHYSICAL_PARTIAL_GAP",
            "case118_broad_network_closure": "PARTIAL_NO_GO",
            "public_repository_url": None,
            "author_affiliation_and_funding_metadata": "PENDING_USER",
            "submission_ready": False,
        },
    }


def _render_markdown(record: dict) -> str:
    lines = [
        "# TPWRS Revision-3 Reproducibility Manifest",
        "",
        f"Status: {record['status']}",
        "",
        f"- Evidence freeze commit: `{record['evidence_freeze_commit']}`",
        f"- Base scope: `{record['base_manifest']['scope']}`",
        f"- Extension scope: `{record['extension_scope']}`",
        f"- Evidence files: `{len(record['evidence_files'])}`",
        f"- Support files: `{len(record['support_files'])}`",
        "",
        "## Claim boundary",
        "",
    ]
    for key, value in record["claim_boundary"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.extend(["", "## Frozen files", ""])
    for row in record["evidence_files"] + record["support_files"]:
        lines.append(
            f"- `{row['evidence_id']}` `{row['path']}` "
            f"`{row['sha256']}` `{row['claim_tier']}`"
        )
    lines.extend(["", "## Semantic checks", ""])
    for key, value in record["semantic_checks"].items():
        lines.append(f"- `{key}`: `{value}`")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    record = build()
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    REPORT.write_text(_render_markdown(record), encoding="utf-8")
    print(json.dumps(record, indent=2, sort_keys=True))
    if not record["status"].startswith("PASS_"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
