from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v2.json"
REPORT = OUTPUT.with_suffix(".md")
EVIDENCE_FREEZE_COMMIT = "dd656ba7e7eb35480f3b206c0c31d3d4b53643a9"
GENERATED_AT_UTC = "2026-07-30T14:54:25+00:00"
BASE_MANIFESTS = {
    "results/experiments/tpwrs_reproducibility_manifest_v1.json": (
        "319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df"
    ),
    "results/experiments/tpwrs_reproducibility_manifest_v1.md": (
        "cd353979926ea1daaed25e916a0594a1ebaef5fce381a6e048d382fa26607457"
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
        "E15a",
        "results/experiments/case30_13tap_publication_evidence_final_v1.json",
        "a90462e1f370f85f5cdc9e582861b865078581a517149917d657d52617ffc393",
        "authoritative paired deterministic-value and robust-core conjunction",
        "REALISTIC_RANGE_CORE_PASS_B2_PARTIAL",
    ),
    FrozenFile(
        "E15b",
        "results/experiments/case30_13tap_profile_a_final_v1.json",
        "f18e41128df61e0ec88b5ddc41f83cc7f99a57b42d3d658ffecd493ecb2f2cee",
        "deterministic profile-A final certificate",
        "REALISTIC_RANGE_DETERMINISTIC_PASS",
    ),
    FrozenFile(
        "E15c",
        "results/experiments/case30_13tap_profile_a_deterministic_m_v1.json",
        "5479e2b3d88351ccec8eaf38fc4655fd26775ca69ef063bf0aab15b219370364",
        "deterministic profile-A Kocuk-Luo M source",
        "REALISTIC_RANGE_DETERMINISTIC_M_PASS",
    ),
    FrozenFile(
        "E15d",
        "results/experiments/case30_13tap_profile_a_benefit_v1.json",
        "95eaa8d6a213e12d1dcc5307e4fa1c95dc16b7470f09b3ea1cc0df7151279c15",
        "post-M zero-tap objective-ceiling benefit certificate",
        "REALISTIC_RANGE_BENEFIT_PASS",
    ),
    FrozenFile(
        "E15e",
        "results/experiments/case30_13tap_robust_v4_provenance_replication_m_v1.json",
        "ebe72e5808ea480fb6308eea510e3ba5126003adfa3924809d6c570b3e5c4b1f",
        "four-scenario strict and integrated Kocuk-Luo source row",
        "REALISTIC_RANGE_ROBUST_CORE_PASS",
    ),
    FrozenFile(
        "E16a",
        "results/experiments/case118_full13_m_trajectory_gate_v1.json",
        "202b135d246689600dbbe2f550643a64363480bd918fa2b407ddaeef1405894d",
        "118-bus four-PST fixed-budget trajectory gate",
        "NETWORK_SCALE_PARTIAL_NO_GO",
    ),
    FrozenFile(
        "E16b",
        "results/experiments/case118_full13_m_trajectory_benchmark_v1.json",
        "3e3dbf47d8a1a79a9191939e01de03f6837062df016a53b30da129972299b590",
        "118-bus raw trajectory benchmark",
        "NETWORK_SCALE_SUPPORTING_RAW_ROW",
    ),
    FrozenFile(
        "E17a",
        "results/experiments/case14_13tap_fresh_two_scenario_m_trajectory_gate_v2.json",
        "f9a6998ee2c24e3d932b61d6639213722cd0fac14ad5b292ae68bac89ff5b5b3",
        "four-PST zero-infeasible two-scenario trajectory",
        "FOUR_PST_REALISTIC_RANGE_PARTIAL_NO_INCUMBENT",
    ),
    FrozenFile(
        "E17b",
        "results/experiments/case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json",
        "08a06497caea7acaaf06f6168fdab7502ed01ab698e2564f58b45c56031257f2",
        "four-PST deterministic causal trajectory",
        "FOUR_PST_REALISTIC_RANGE_PARTIAL_WEAK_MIGRATION",
    ),
    FrozenFile(
        "E17c",
        "results/experiments/case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2.json",
        "ef9bc003dc5018a813e5e8e824741fc260bd5791e6e6320329a13fd865f4bb3a",
        "production-root basin versus physical-island atlas",
        "FOUR_PST_REALISTIC_RANGE_TRAINING_NO_GO",
    ),
    FrozenFile(
        "E17d",
        "results/experiments/case14_13tap_bus3_corridor_alignment_training_v1.json",
        "7fb44408fd866dc222c6c918ebcdefbbe74e6c1b97efdb2d81cde7e0658f5114",
        "bus-3 corridor mechanism gate",
        "FOUR_PST_REALISTIC_RANGE_TRAINING_NO_GO",
    ),
    FrozenFile(
        "E18a",
        "results/experiments/case30_13tap_profile_a_physical_mechanism_v1.json",
        "861527a887cf3ccfacbff4ae240f1ffd1cea95b03fd307985f89d3365c30d953",
        "post-M two-point original-AC physical mechanism audit",
        "PHYSICAL_INTERPRETATION_PASS",
    ),
    FrozenFile(
        "E18b",
        "results/experiments/case30_13tap_profile_a_physical_mechanism_v1.md",
        "460b578066dadef38855d076e83bc5147d824767075881ade0f0954084482766",
        "human-readable physical mechanism report",
        "PHYSICAL_INTERPRETATION_REPORT",
    ),
)


SUPPORT_FILES = (
    FrozenFile(
        "P15a",
        "experiments/case30_13tap_publication_evidence_finalizer_preregistration.json",
        "3944cf893281592cb2b0ef3a8280df6bb8abd94a4375d45037833a10490021a2",
        "paired case30 conjunction preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P15b",
        "experiments/case30_13tap_profile_a_finalizer_preregistration.json",
        "c2b3274cbae9f8b318f4d404daa3967ae1c5821051e5bf86a8200620ff19bdf5",
        "deterministic profile-A finalizer preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P15c",
        "experiments/case30_13tap_robust_v4_provenance_replication_preregistration.json",
        "6c28ed384b35e454ff909cb90fd70a8add72522eccaa6452d4a2c1b51e655ebf",
        "four-scenario robust replication preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P16",
        "experiments/case118_full13_m_trajectory_gate_preregistration.json",
        "cdc697fccee97bafc56fdf1edcdb6c09743a0ace376e310bf8570958c4e70feb",
        "118-bus trajectory gate preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P17a",
        "experiments/case14_13tap_fresh_two_scenario_m_trajectory_preregistration.json",
        "31e8d7b0e52f39c9afe232fdde0d15fb2ee9ac1cf12c77f2c2294dd9bd2dd489",
        "case14 two-scenario trajectory preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P17b",
        "experiments/case14_13tap_fresh_deterministic_m_trajectory_preregistration.json",
        "9e8151ea5f686d5894af941baa47122c3938c541042dde900e735d9655cc7782",
        "case14 deterministic causal trajectory preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P17c",
        "experiments/case14_13tap_zero_infeasible_root_compatibility_atlas_v2_preregistration.json",
        "c33de706351d69422bec6f84b1413073da54b9d93fcbdc6c62313158ca2d80d8",
        "case14 production-root atlas V2 preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P17d",
        "experiments/case14_13tap_bus3_corridor_alignment_preregistration.json",
        "25b3ff74a8dcb5e8caf589c2cb7722d9d655315e31d4b853f8ced77ea2edba0d",
        "case14 bus-3 corridor preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P18a",
        "experiments/case30_13tap_profile_a_physical_mechanism_preregistration.json",
        "63e09d55beb8f66682b4d7554d4b2ee725d0596ade8d67a005aa51be2ab98167",
        "case30 two-point physical audit preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "P18b",
        "experiments/run_case30_13tap_profile_a_physical_mechanism.py",
        "c51aecad2f7f0f460b63200e67503caadc99c4b0ebf297d077fb6b7b7f4a6f32",
        "case30 two-point physical audit entry point",
        "REPRODUCTION_ENTRYPOINT",
    ),
    FrozenFile(
        "D1",
        "manuscript/pst_kocuk_luo_tpwrs_draft.tex",
        "72581e69741f658ffc8b593cd92c2a55684c88ef08482cbec7c51dc19cb1830b",
        "Revision-2 manuscript source",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D2",
        "manuscript/asset_register.md",
        "d4305362bba825e6eb4e844ecab33ba024aa75819f5887b25404fa9c1bfe0692",
        "E1-E18 theory-code-test and evidence register",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D3",
        "results/validation/tpwrs_case_evidence_matrix.md",
        "0e92e5779aae569cd2445809526b2859336ad34d3a03a123af71ceb816119e22",
        "authoritative positive and negative case matrix",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D4",
        "docs/current_mathematical_model.md",
        "3d3d059220b6855571f4d01f99db8f681325b82eaa97478b7fe7d0f1a799b053",
        "current mathematical model and certificate boundary",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D5",
        "docs/project_log/2026-07-06-evidence-and-roadmap.md",
        "1d03c637a5cacc6ac230cf66a7948ca584a231729e27905ec3a8c22773b04ee1",
        "chronological experiment and decision ledger",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D6",
        "manuscript/revision_v2_log.md",
        "1e4ee3cb66e84e55148e3cea9a9f0fdde419c8e7c592b70e6787517a136b7ea0",
        "Revision-2 change log",
        "REVISION_SOURCE",
    ),
    FrozenFile(
        "D7",
        "docs/reviews/2026-07-30-tpwrs-independent-presubmission-review.md",
        "0353aa64b96db98bc210ec6c3d53293bd12f49be748aec12c4a7841acd7a2743",
        "independent domain, methodology, and adversarial review",
        "REVISION_REVIEW",
    ),
    FrozenFile(
        "T1",
        "tests/test_tpwrs_revision2_claim_integrity.py",
        "3b3d8628dd25da11a71c70fcd3bb9768a2970b6f6b369607dee60dd0409d3c89",
        "Revision-2 manuscript-to-artifact regression checks",
        "TEST_SOURCE",
    ),
    FrozenFile(
        "T2",
        "tests/test_case30_13tap_profile_a_physical_mechanism_protocol.py",
        "e8ebf195ab3df4e7e79ea64bc571dcacba8e7da77835ea67904a5b40d48ee246",
        "case30 physical-audit protocol checks",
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
    aggregate = _load(EVIDENCE_FILES[0].path)
    robust = _load(EVIDENCE_FILES[4].path)["benchmark"]["rows"][0]
    case118 = _load(EVIDENCE_FILES[5].path)
    case14_two = _load(EVIDENCE_FILES[7].path)
    case14_one = _load(EVIDENCE_FILES[8].path)
    atlas = _load(EVIDENCE_FILES[9].path)
    corridor = _load(EVIDENCE_FILES[10].path)
    mechanism = _load(EVIDENCE_FILES[11].path)
    manuscript = (ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex").read_text(
        encoding="utf-8"
    )

    checks = {
        "base_v1_manifest_hashes_preserved": all(
            (ROOT / path).is_file() and _sha256(ROOT / path) == expected
            for path, expected in BASE_MANIFESTS.items()
        ),
        "case30_conjunction_status_exact": aggregate["status"] == (
            "PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL"
        )
        and aggregate["combined_evidence_closed"] is True,
        "case30_selected_far_tap_exact": (
            aggregate["evidence_summary"]["selected_tap"] == [4, 0]
            and aggregate["evidence_summary"]["maximum_phase_shift_degrees"]
            == 10.0
        ),
        "case30_robust_strict_integrated_pass": (
            robust["strict_luo_status"] == "PASS"
            and robust["integrated_kocuk_luo_status"] == "PASS"
        ),
        "case30_access_account_exact": (
            robust["unique_tap_vectors_evaluated"] == 34
            and robust["full_oracle_and_reference_distinct_taps"] == 38
            and robust["cartesian_tap_vector_count"] == 169
        ),
        "case118_boundary_remains_partial": (
            case118["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
            and case118["claim_status"] == "PARTIAL_NOT_COMPLETE"
            and case118["checks"]["strict_luo"]
            and case118["checks"]["integrated_kocuk_luo"]
            and not case118["checks"]["trajectory_gap"]
        ),
        "case14_two_scenario_boundary_remains_partial": (
            case14_two["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
            and case14_two["trajectory_summary"]["upper_bound"] is None
            and case14_two["trajectory_summary"]["combined_tap_access"] == 236
        ),
        "case14_deterministic_boundary_remains_partial": (
            case14_one["status"]
            == "PARTIAL_TRAINING_CAUSAL_ABLATION_NOT_CLOSURE"
            and case14_one["checks"]["strict_luo"]
            and case14_one["checks"]["integrated_kocuk_luo"]
            and not case14_one["checks"]["trajectory_gap"]
        ),
        "case14_training_no_go_rows_preserved": (
            atlas["screen_result"] == "NO_GO"
            and corridor["screen_result"] == "NO_GO"
            and atlas["claim_status"] == "PARTIAL_NOT_COMPLETE"
            and corridor["claim_status"] == "PARTIAL_NOT_COMPLETE"
        ),
        "case30_physical_mechanism_scope_exact": (
            mechanism["status"] == "PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM"
            and mechanism["claim_scope"]
            == "POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY"
            and mechanism["project_complete"] is False
            and mechanism["mechanism_summary"]["interpretation_only"] is True
        ),
        "manuscript_access_account_exact": (
            "Full / combined tap vectors & 34 / 38" in manuscript
            and "Full / combined tap vectors & 33 / 38" not in manuscript
            and (
                "38 distinct pure tap vectors, including 34 full-oracle taps"
                in manuscript
            )
        ),
        "manuscript_scale_boundary_preserved": (
            "not four-PST 13-position or broad large-network closure"
            in manuscript
        ),
    }

    metrics = {
        "case30": {
            "selected_tap": aggregate["evidence_summary"]["selected_tap"],
            "phase_degrees": aggregate["evidence_summary"][
                "maximum_phase_shift_degrees"
            ],
            "robust_lower_bound": aggregate["evidence_summary"][
                "robust_lower_bound"
            ],
            "robust_upper_bound": aggregate["evidence_summary"][
                "robust_upper_bound"
            ],
            "full_oracle_taps": robust["unique_tap_vectors_evaluated"],
            "combined_pure_taps": robust[
                "full_oracle_and_reference_distinct_taps"
            ],
            "cartesian_tap_vectors": robust["cartesian_tap_vector_count"],
            "b2_status": aggregate["diagnostic_boundaries"]["independent_B2"],
            "mechanism_status": mechanism["status"],
        },
        "case118": {
            "status": case118["claim_status"],
            "gap_percent": case118["trajectory_summary"]["gap_percent"],
            "combined_tap_access": case118["trajectory_summary"][
                "combined_tap_access"
            ],
        },
        "case14_four_pst_13_position": {
            "two_scenario_status": case14_two["claim_status"],
            "two_scenario_combined_tap_access": case14_two[
                "trajectory_summary"
            ]["combined_tap_access"],
            "deterministic_status": case14_one["claim_status"],
            "deterministic_gap_percent": case14_one["trajectory_summary"][
                "gap_percent"
            ],
            "atlas_screen": atlas["screen_result"],
            "corridor_screen": corridor["screen_result"],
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
        "schema_version": "tpwrs_reproducibility_manifest_v2_extension",
        "status": (
            "PASS_REVISION2_EVIDENCE_EXTENSION__"
            "PARTIAL_PUBLIC_RELEASE_METADATA"
            if passed
            else "FAIL_REVISION2_EVIDENCE_EXTENSION"
        ),
        "generated_at_utc": GENERATED_AT_UTC,
        "evidence_freeze_commit": EVIDENCE_FREEZE_COMMIT,
        "base_manifest": {
            "schema_version": "tpwrs_reproducibility_manifest_v1",
            "scope": "E1-E14",
            "files": [
                {"path": path, "sha256": digest}
                for path, digest in BASE_MANIFESTS.items()
            ],
            "preserved": semantic_checks[
                "base_v1_manifest_hashes_preserved"
            ],
        },
        "extension_scope": "E15-E18_AND_REVISION2_CLAIM_BOUNDARY",
        "evidence_files": evidence_rows,
        "support_files": support_rows,
        "all_file_hashes_verified": all_hashes,
        "semantic_checks": semantic_checks,
        "paper_metrics": paper_metrics,
        "claim_boundary": {
            "technical_revision2_evidence_extension": (
                "PASS" if passed else "FAIL"
            ),
            "case30_realistic_range_core": "PASS",
            "case30_independent_b2": "PARTIAL",
            "case14_four_pst_13_position_closure": "PARTIAL_NO_GO",
            "case118_broad_network_closure": "PARTIAL_NO_GO",
            "public_repository_url": None,
            "author_affiliation_and_funding_metadata": "PENDING_USER",
            "submission_ready": False,
        },
    }


def _render_markdown(record: dict) -> str:
    lines = [
        "# TPWRS Revision-2 Reproducibility Manifest",
        "",
        f"- Status: `{record['status']}`",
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
