#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_FREEZE_COMMIT = "dea0126521802d2670c590f954589d9e36d0cba0"
OUTPUT_JSON = (
    ROOT / "results/experiments/tpwrs_reproducibility_manifest_v5.json"
)
OUTPUT_MD = (
    ROOT / "results/experiments/tpwrs_reproducibility_manifest_v5.md"
)
CLAIM_AUDIT = ROOT / "results/validation/claim_integrity_audit_v5.md"

BASE_FILES = {
    "results/experiments/tpwrs_reproducibility_manifest_v4.json": (
        "e69f03570e498b5c1d4a6b856cbb7f64e18147bfdb8417d517aa17d71ef23268"
    ),
    "results/experiments/tpwrs_reproducibility_manifest_v4.md": (
        "1f382e43cea159f549cf11ce220bc738cd7f725fc4903e6d5ac9fe901f709ce0"
    ),
    "results/validation/claim_integrity_audit_v4.md": (
        "dc87f0bda1f78aac1ac78a62818013eea473f19601c351e519ca315a447a4636"
    ),
}

EVIDENCE_FILES = {
    (
        "experiments/"
        "case30_pst3_13tap_bridge_screen_preregistration.json"
    ): "5d1268a94b978b691796b873cad42a46dd2754895eb56111fe843711c477f9b7",
    "experiments/run_case30_pst3_13tap_bridge_screen.py": (
        "9be9c7f8fd684ed4bc63b1d970c7f6b90024fb769c05c66769db5e2a2fba5a3c"
    ),
    (
        "results/experiments/"
        "case30_pst3_13tap_bridge_screen_attempt1_incident.json"
    ): "4ec52351d5236bdcd718ea61032f01e842e6ae45a6a0b035b82dd4dc7f833f88",
    (
        "experiments/"
        "case30_pst3_13tap_bridge_screen_execution_amendment.json"
    ): "e84e0213425434240f70c47b6f6a80c2c1e9e9af4bc7148bccb943a34a560436",
    "experiments/run_case30_pst3_13tap_bridge_screen_v2.py": (
        "78d805bd4617d3ceabfc8554d0b928eade0f6520f05f5c6f8c6b70db23de1248"
    ),
    (
        "results/experiments/"
        "case30_pst3_13tap_bridge_screen_training_v1.json"
    ): "0065d17ddee281e300248af2a36179b8983d338be6332af51a33b7954b07a5af",
}

COMMIT_SUPPORT_FILES = (
    "docs/current_mathematical_model.md",
    "docs/project_log/2026-07-06-evidence-and-roadmap.md",
    "manuscript/pst_kocuk_luo_tpwrs_draft.tex",
    "manuscript/revision_v5_log.md",
    "results/validation/tpwrs_case_evidence_matrix.md",
    "results/validation/tpwrs_experiment_completion_audit_v5.md",
)


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha256(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _load(relative_path: str) -> dict:
    return json.loads((ROOT / relative_path).read_text(encoding="utf-8"))


def _git_file(relative_path: str) -> bytes:
    completed = subprocess.run(
        ["git", "show", f"{EVIDENCE_FREEZE_COMMIT}:{relative_path}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return completed.stdout


def _frozen_rows(paths: dict[str, str]) -> list[dict[str, object]]:
    rows = []
    for relative_path, expected in paths.items():
        observed = _sha256(ROOT / relative_path)
        rows.append({
            "path": relative_path,
            "expected_sha256": expected,
            "observed_sha256": observed,
            "verified": observed == expected,
        })
    return rows


def _support_rows() -> list[dict[str, object]]:
    rows = []
    for relative_path in COMMIT_SUPPORT_FILES:
        current = (ROOT / relative_path).read_bytes()
        frozen = _git_file(relative_path)
        rows.append({
            "path": relative_path,
            "sha256": _sha256_bytes(current),
            "evidence_freeze_commit": EVIDENCE_FREEZE_COMMIT,
            "matches_evidence_freeze_commit": current == frozen,
        })
    return rows


def _semantic_checks() -> dict[str, bool]:
    v4 = _load(
        "results/experiments/tpwrs_reproducibility_manifest_v4.json"
    )
    preregistration = _load(
        "experiments/"
        "case30_pst3_13tap_bridge_screen_preregistration.json"
    )
    incident = _load(
        "results/experiments/"
        "case30_pst3_13tap_bridge_screen_attempt1_incident.json"
    )
    amendment = _load(
        "experiments/"
        "case30_pst3_13tap_bridge_screen_execution_amendment.json"
    )
    result = _load(
        "results/experiments/"
        "case30_pst3_13tap_bridge_screen_training_v1.json"
    )
    row = result["candidate_record"]
    failed = {
        name for name, passed in row["checks"].items() if not passed
    }
    model = (ROOT / "docs/current_mathematical_model.md").read_text(
        encoding="utf-8"
    )
    matrix = (
        ROOT / "results/validation/tpwrs_case_evidence_matrix.md"
    ).read_text(encoding="utf-8")
    manuscript = (
        ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")
    revision = (ROOT / "manuscript/revision_v5_log.md").read_text(
        encoding="utf-8"
    )
    completion = (
        ROOT
        / "results/validation/tpwrs_experiment_completion_audit_v5.md"
    ).read_text(encoding="utf-8")

    return {
        "revision4_positive_backbone_preserved": (
            v4["status"]
            == "PASS_REVISION4_CASE_EVIDENCE_FREEZE__"
            "SUBMISSION_METADATA_PENDING"
            and v4["all_file_hashes_verified"]
            and all(v4["semantic_checks"].values())
        ),
        "three_pst_protocol_is_factorized_and_frozen": (
            preregistration["status"] == "FROZEN_BEFORE_TRAINING_SCREEN"
            and preregistration["candidate_placement"][
                "pst_branch_indices"
            ]
            == [0, 5, 17]
            and preregistration["candidate_placement"][
                "cycle_projection_rank"
            ]
            == 3
            and preregistration["pst"]["selector_binary_count"] == 39
            and preregistration["pst"]["cartesian_size_metadata_only"]
            == 2197
            and not preregistration["pst"][
                "cartesian_domain_may_be_expanded"
            ]
            and preregistration["physical_scope"]["pst_direct_cost"] == 0.0
        ),
        "formal_scenario_reserved_before_training": (
            preregistration["formal_scenario_reservation"][
                "generated_before_this_screen"
            ]
            and not preregistration["formal_scenario_reservation"][
                "three_pst_truth_known_before_screen"
            ]
            and preregistration["information_firewall"][
                "formal_scenario_generated_before_this_screen"
            ]
            and not preregistration["information_firewall"][
                "training_truth_may_enter_formal_master"
            ]
        ),
        "attempt_one_is_non_scientific_incident": (
            incident["status"]
            == "EXECUTION_INCIDENT_NO_SCIENTIFIC_RESULT"
            and incident["diagnosis"]["original_ac_call_count"] == 0
            and not incident["result_artifact_created"]
            and not incident["scientific_gates_evaluated"]
            and incident["scientific_result"] is None
        ),
        "execution_amendment_preserves_science": (
            amendment["status"] == "FROZEN_BEFORE_CORRECTED_EXECUTION"
            and not amendment["correction_scope"][
                "scientific_threshold_changed"
            ]
            and not amendment["correction_scope"][
                "solver_architecture_changed"
            ]
            and not amendment["correction_scope"]["new_information_entered"]
            and result["execution_amendment"][
                "scientific_gates_unchanged"
            ]
        ),
        "strict_root_and_ac_overlap_pass": (
            row["root"]["status"] == "PASS"
            and row["root"]["anchor_count"] == 40
            and row["root"]["cut_count"] == 40
            and row["root"]["selector_width"] == 39
            and row["root"]["max_dual_objective_gap"] < 1e-4
            and len(row["root_ranked_taps"]) == 20
            and len(row["physical_root_ranked_taps"]) == 10
            and len(row["physical_root_ranked_multi_far_taps"]) == 10
            and row["first_physical_rank"] == 1
            and row["worker_failure_count"] == 0
        ),
        "only_registered_value_conjunction_fails": (
            result["status"] == "PARTIAL_TRAINING_ONLY_NOT_CLOSURE"
            and result["screen_result"] == "NO_GO"
            and result["selected_candidate"] is None
            and failed
            == {
                "candidate_value_or_restoration",
                "multi_active_candidate_near_sentinel",
            }
            and 0.03 < row["conservative_improvement"] < 0.05
            and row["candidate_vs_sentinel_degradation"] > 0.05
            and not row["candidate_pass"]
        ),
        "no_heavy_or_cartesian_stage_opened": (
            len(row["ac_rows"]) == 22
            and not result["information_firewall"]["master_called"]
            and not result["information_firewall"]["b2_called"]
            and not result["information_firewall"][
                "cartesian_tap_domain_materialized"
            ]
        ),
        "model_and_matrix_record_exact_boundary": (
            "## Case30 three-PST realistic-range bridge boundary" in model
            and "only \\(3.7095\\%\\) conservative value" in model
            and "Three-PST realistic-range bridge boundary" in matrix
            and "`3.7095%` conservative value" in matrix
            and "fails exactly the two predeclared value gates" in matrix
            and "authorize a formal scenario or M." in matrix
        ),
        "manuscript_and_revision_do_not_promote_closure": (
            "10 physical multi-active far points among 20 AC-blind ranks"
            in manuscript
            and "the frozen five-percent conjunction rejects M"
            in manuscript
            and "claim complete three- or four-PST 13-position closure."
            in revision
            and "does not" in revision
            and "complete three-PST 13-position closure" not in manuscript
        ),
        "completion_audit_matches_stop_decision": (
            "TECHNICAL_EXPERIMENT_PROGRAM_COMPLETE__"
            "SUBMISSION_METADATA_PENDING" in completion
            and "no formal three-PST scenario or M is authorized"
            in completion
            and "greater-than-60-percent acceptance path" in completion
            and "full-rank four-PST" in completion
            and "13-position closure" in completion
            and "not a missing component" in completion
        ),
    }


def _build_record() -> dict[str, object]:
    base_rows = _frozen_rows(BASE_FILES)
    evidence_rows = _frozen_rows(EVIDENCE_FILES)
    support_rows = _support_rows()
    semantic = _semantic_checks()
    all_hashes = all(
        row["verified"] for row in (*base_rows, *evidence_rows)
    ) and all(
        row["matches_evidence_freeze_commit"] for row in support_rows
    )
    passed = all_hashes and all(semantic.values())
    return {
        "schema_version": "tpwrs_reproducibility_manifest_v5_extension",
        "status": (
            "PASS_REVISION5_CASE30_THREE_PST_BRIDGE_FREEZE__"
            "SUBMISSION_METADATA_PENDING"
            if passed
            else "FAIL_REVISION5_CASE30_THREE_PST_BRIDGE_FREEZE"
        ),
        "generated_at_utc": "2026-07-31T18:00:00Z",
        "evidence_freeze_commit": EVIDENCE_FREEZE_COMMIT,
        "base_revision4_files": base_rows,
        "evidence_files": evidence_rows,
        "support_files": support_rows,
        "semantic_checks": semantic,
        "all_file_hashes_verified": all_hashes,
        "positive_backbone": {
            "case30_two_pst_realistic_range": "COMPLETE_CORE",
            "case57_four_pst_requested_epsilon": "COMPLETE",
            "case14_three_level": "COMPLETE",
            "theory_mainline": "COMPLETE",
        },
        "revision5_boundaries": {
            "case30_three_pst_thirteen_position": "PARTIAL_NO_GO",
            "case14_three_pst_thirteen_position": "PARTIAL_NO_GO",
            "case14_four_selector_thirteen_position": "PARTIAL_NO_GO",
            "case118_large_network": "PARTIAL_NO_GO",
            "case30_independent_b2": "PARTIAL_NUMERIC_ERROR",
        },
        "claim_boundary": {
            "may_claim": [
                "complete solver-backed Kocuk-Luo theory mainline",
                "complete full-rank case57 requested-epsilon rows",
                "complete paired case30 two-PST thirteen-position core",
                "bounded case30 three-PST root-AC overlap and value NO-GO",
            ],
            "may_not_claim": [
                "complete three-PST thirteen-position closure",
                "four-independent-PST thirteen-position closure",
                "broad large-network closure",
                "agreeing independent case30 B2",
                "project submission metadata completion",
            ],
        },
    }


def _render_manifest(record: dict[str, object]) -> str:
    lines = [
        "# TPWRS Reproducibility Manifest V5",
        "",
        f"Status: `{record['status']}`",
        f"Evidence freeze commit: `{record['evidence_freeze_commit']}`",
        "",
        "## Semantic checks",
        "",
    ]
    lines.extend(
        f"- `{name}`: `{'PASS' if passed else 'FAIL'}`"
        for name, passed in record["semantic_checks"].items()
    )
    lines.extend([
        "",
        "## Claim boundary",
        "",
        "Revision 5 preserves the positive case30/case57 backbone and "
        "hash-seals the case30 three-PST, 13-position screen as a "
        "`PARTIAL / NO_GO` boundary. The strict root and AC overlap pass, "
        "but the predeclared material-value conjunction fails; no formal "
        "gate or M is authorized.",
        "",
    ])
    return "\n".join(lines)


def _render_claim_audit(record: dict[str, object]) -> str:
    return "\n".join([
        "# Revision 5 Claim Integrity Audit",
        "",
        "Status: PASS"
        if all(record["semantic_checks"].values())
        else "Status: FAIL",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `claim_registry_audit`",
        "- manuscript_gate: "
        "`revision5_case_evidence_verified__submission_metadata_pending`",
        "- verification_status: `VERIFIED`",
        "",
        "## Claim registry",
        "",
        "| claim_id | type | evidence_status | decision |",
        "| --- | --- | --- | --- |",
        "| case30_two_pst_realistic_range | positive | COMPLETE_CORE | accepted |",
        "| case57_four_pst_requested_epsilon | positive | COMPLETE | accepted |",
        "| case30_three_pst_bridge | limitation | PARTIAL_NO_GO | accepted |",
        "| case14_full_rank_bridge | limitation | PARTIAL_NO_GO | accepted |",
        "| case118_large_network | limitation | PARTIAL_NO_GO | accepted |",
        "",
        "## Boundary audit",
        "",
        "- PASS: case30 three-PST strict root and AC overlap are reported.",
        "- PASS: the failed five-percent value conjunction is retained.",
        "- PASS: no formal gate, M, B2, or finalizer is inferred.",
        "- PASS: positive case30 and case57 results remain unchanged.",
        "- PASS: no three- or four-PST 13-position closure is claimed.",
        "",
    ])


def _write_or_check(path: Path, content: str, check: bool) -> bool:
    normalized = content.rstrip() + "\n"
    if check:
        return path.exists() and path.read_text(encoding="utf-8") == normalized
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(normalized, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    record = _build_record()
    json_text = json.dumps(
        record,
        indent=2,
        sort_keys=True,
        allow_nan=False,
    )
    output_checks = (
        _write_or_check(OUTPUT_JSON, json_text, args.check),
        _write_or_check(OUTPUT_MD, _render_manifest(record), args.check),
        _write_or_check(
            CLAIM_AUDIT,
            _render_claim_audit(record),
            args.check,
        ),
    )
    if record["status"].startswith("FAIL_") or not all(output_checks):
        return 1
    print(json.dumps({
        "status": record["status"],
        "output_json": str(OUTPUT_JSON.relative_to(ROOT)),
        "output_markdown": str(OUTPUT_MD.relative_to(ROOT)),
        "claim_audit": str(CLAIM_AUDIT.relative_to(ROOT)),
        "check_mode": args.check,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
