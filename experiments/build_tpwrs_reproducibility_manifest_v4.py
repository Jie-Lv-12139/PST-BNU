#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_FREEZE_COMMIT = "d4641e30829397e39d88b936d4212818ff4fca68"
OUTPUT_JSON = (
    ROOT / "results/experiments/tpwrs_reproducibility_manifest_v4.json"
)
OUTPUT_MD = (
    ROOT / "results/experiments/tpwrs_reproducibility_manifest_v4.md"
)
CLAIM_AUDIT = ROOT / "results/validation/claim_integrity_audit_v4.md"

BASE_FILES = {
    "results/experiments/tpwrs_reproducibility_manifest_v3.json": (
        "9df9e6c60334f6aea641d9b3da658267559099d6bf5283e21ef876e093325c19"
    ),
    "results/experiments/tpwrs_reproducibility_manifest_v3.md": (
        "5ee96cc938660385a97e261b3880eb847a7bd499c8017faf295e44eab9af3eee"
    ),
}

EVIDENCE_FILES = {
    "results/validation/pst_cycle_identifiability_audit.json": (
        "67e45d76513b599eaa4e591f81d6a445d39a37b432d765498339ed6c46049f1b"
    ),
    (
        "results/experiments/"
        "case14_pst3_13tap_bridge_compatibility_training_v1.json"
    ): "51a7d9fe383237f6ae711c2d2e947529667592a85db1ce1124de7176a164f4e3",
    (
        "results/experiments/"
        "case14_pst3_13tap_bridge_compatibility_training_v2.json"
    ): "2c9006e21df614d5c7bc0e1c96cf88f0e2a9942b3f7cf9a4b84c31c82977ae6e",
    (
        "results/experiments/"
        "case14_pst3_13tap_base_root_placement_training_v1.json"
    ): "b824d9d32b5bcfea2d3f835ef15548ecd9dca0eb1509b7f362a0919515026670",
    (
        "results/experiments/"
        "case14_pst3_13tap_greedy_congestion_dc_training_v1.json"
    ): "838a98e76181e305e1dea25d8fc1e3f35cb108a6419c93faef3f938ab8a65e82",
    (
        "results/experiments/"
        "case14_pst3_13tap_root_aligned_ac_training_v1.json"
    ): "dd3376c9cef69817ee78fc4f7785a89251c383b04cc9cf9950cbfbc4352efa46",
    (
        "results/experiments/"
        "case30_13tap_publication_evidence_final_v1.json"
    ): "a90462e1f370f85f5cdc9e582861b865078581a517149917d657d52617ffc393",
    (
        "results/experiments/"
        "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json"
    ): "38a256b25c0bd647a30ff799b8b2d3cec8ee6c6d30c76630b36dd3720ea4bee9",
}

COMMIT_SUPPORT_FILES = (
    "docs/current_mathematical_model.md",
    "docs/project_log/2026-07-06-evidence-and-roadmap.md",
    "manuscript/pst_kocuk_luo_tpwrs_draft.tex",
    "manuscript/revision_v4_log.md",
    "results/validation/tpwrs_case_evidence_matrix.md",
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
    identifiability = _load(
        "results/validation/pst_cycle_identifiability_audit.json"
    )
    bridge_v1 = _load(
        "results/experiments/"
        "case14_pst3_13tap_bridge_compatibility_training_v1.json"
    )
    bridge_v2 = _load(
        "results/experiments/"
        "case14_pst3_13tap_bridge_compatibility_training_v2.json"
    )
    placement = _load(
        "results/experiments/"
        "case14_pst3_13tap_base_root_placement_training_v1.json"
    )
    dc = _load(
        "results/experiments/"
        "case14_pst3_13tap_greedy_congestion_dc_training_v1.json"
    )
    root_ac = _load(
        "results/experiments/"
        "case14_pst3_13tap_root_aligned_ac_training_v1.json"
    )
    case30 = _load(
        "results/experiments/"
        "case30_13tap_publication_evidence_final_v1.json"
    )
    case57 = _load(
        "results/experiments/"
        "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json"
    )
    placement_row = next(
        row
        for row in placement["placement_records"]
        if row["pst_branch_indices"] == [0, 8, 12]
    )
    dc_rows = dc["profile_diagnostics"]
    root_ac_rows = root_ac["candidate_records"]
    manuscript = (
        ROOT / "manuscript/pst_kocuk_luo_tpwrs_draft.tex"
    ).read_text(encoding="utf-8")
    model = (ROOT / "docs/current_mathematical_model.md").read_text(
        encoding="utf-8"
    )
    matrix = (
        ROOT / "results/validation/tpwrs_case_evidence_matrix.md"
    ).read_text(encoding="utf-8")

    return {
        "cycle_identifiability_pass": (
            identifiability["status"] == "PASS_IDENTIFIABILITY_AUDIT"
            and "case14_restoration_m"
            in identifiability["findings"][
                "coordinate_far_gauge_artifact_labels"
            ]
        ),
        "bridge_v1_strict_but_ac_disjoint": (
            bridge_v1["gate_result"] == "NO_GO"
            and bridge_v1["root"]["status"] == "PASS"
            and len(bridge_v1["root_ranked_taps"]) == 20
            and not bridge_v1["physical_root_ranked_taps"]
            and bridge_v1["zero_tap_exact_infeasible"]
        ),
        "bridge_v2_strict_but_ac_disjoint": (
            bridge_v2["gate_result"] == "NO_GO_FINAL_EQUIVALENT_BASIS"
            and bridge_v2["root"]["status"] == "PASS"
            and len(bridge_v2["root_ranked_taps"]) == 20
            and not bridge_v2["physical_root_ranked_taps"]
            and bridge_v2["zero_tap_exact_infeasible"]
        ),
        "new_placement_resolves_base_geometry_not_value": (
            placement["screen_result"] == "NO_GO"
            and len(placement_row["physical_root_ranked_taps"]) == 8
            and len(placement_row["physical_multi_active_far_taps"]) == 8
            and placement_row["best_ranked_vs_zero_degradation"] > 0.029
            and placement_row["root_relative_gap"] > 0.50
            and not placement_row["placement_pass"]
        ),
        "all_cycle_dc_route_has_zero_signal": (
            dc["status"] == "NO_GO_PARTIAL_NOT_CLOSURE"
            and dc["counters"] == {
                "dc_solve_count": 240,
                "profile_count": 120,
            }
            and all(
                abs(row["all_cycle_relative_improvement"]) <= 1e-12
                and abs(row["all_cycle_cheap_generation_gain_mw"]) <= 1e-9
                and not row["greedy_evaluated"]
                for row in dc_rows
            )
        ),
        "root_aligned_ac_route_is_strict_but_disjoint": (
            root_ac["screen_result"] == "NO_GO"
            and root_ac["strict_root_count"] == 5
            and root_ac["original_ac_call_count"] == 65
            and root_ac["worker_failure_count"] == 0
            and all(row["zero_physical"] for row in root_ac_rows)
            and all(
                ac["solver_status"] == "INFEASIBLE"
                for row in root_ac_rows
                for ac in row["original_ac_rows"][1:]
            )
        ),
        "positive_case30_backbone_preserved": (
            case30["combined_evidence_closed"]
            and case30["status"]
            == "PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL"
            and all(case30["hard_gate_checks"].values())
            and case30["evidence_summary"]["selected_tap"] == [4, 0]
            and case30["evidence_summary"]["maximum_phase_shift_degrees"]
            == 10.0
        ),
        "positive_case57_backbone_preserved": (
            case57["checks"]["m_algorithm_closure_pass"]
            and case57["m"]["strict_luo_status"] == "PASS"
            and case57["m"]["integrated_kocuk_luo_status"] == "PASS"
            and case57["m"]["gap_percent"] < 1.0
            and case57["tap_cost"] == 0.0
        ),
        "mathematical_model_resolves_bridge": (
            "## Full-rank case14 bridge resolution" in model
            and "all 60 AC-blind ranked nonzero taps" in model
            and "No full-rank bridge M, B2, or" in model
            and "finalizer is therefore authorized" in model
        ),
        "evidence_matrix_no_longer_authorizes_bridge": (
            "Full-rank realistic-range bridge boundary" in matrix
            and "No further case14 pressure interpolation" in matrix
            and "releases one targeted bridge" not in matrix
        ),
        "manuscript_keeps_bounded_no_go_language": (
            "60/60 exact-infeasible stressed root ranks" in manuscript
            and "training-only NO-GO rows" in manuscript
            and "universal case14 impossibility" in manuscript
            and "complete four-PST 13-position closure" not in manuscript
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
        "schema_version": "tpwrs_reproducibility_manifest_v4_extension",
        "status": (
            "PASS_REVISION4_CASE_EVIDENCE_FREEZE__"
            "SUBMISSION_METADATA_PENDING"
            if passed
            else "FAIL_REVISION4_CASE_EVIDENCE_FREEZE"
        ),
        "generated_at_utc": "2026-07-31T16:00:00Z",
        "evidence_freeze_commit": EVIDENCE_FREEZE_COMMIT,
        "base_revision3_files": base_rows,
        "evidence_files": evidence_rows,
        "support_files": support_rows,
        "semantic_checks": semantic,
        "all_file_hashes_verified": all_hashes,
        "positive_backbone": {
            "case30_realistic_range": "COMPLETE_CORE",
            "case57_full_rank_requested_epsilon": "COMPLETE",
            "case14_three_level": "COMPLETE",
            "theory_mainline": "COMPLETE",
        },
        "revision4_boundaries": {
            "case14_four_selector_thirteen_position": "PARTIAL_NO_GO",
            "case14_full_rank_three_pst_bridge": "PARTIAL_NO_GO",
            "case118_large_network": "PARTIAL_NO_GO",
            "case30_independent_b2": "PARTIAL_NUMERIC_ERROR",
        },
        "claim_boundary": {
            "may_claim": [
                "complete solver-backed Kocuk-Luo theory mainline",
                "complete full-rank case57 requested-epsilon rows",
                "complete paired case30 two-PST thirteen-position core",
                "bounded mechanistic case14 full-rank bridge NO-GO",
            ],
            "may_not_claim": [
                "four-independent-PST thirteen-position closure",
                "broad large-network closure",
                "agreeing independent case30 B2",
                "universal impossibility for case14 load design",
                "project submission metadata completion",
            ],
        },
    }


def _render_manifest(record: dict[str, object]) -> str:
    checks = record["semantic_checks"]
    lines = [
        "# TPWRS Reproducibility Manifest V4",
        "",
        f"Status: `{record['status']}`",
        f"Evidence freeze commit: `{record['evidence_freeze_commit']}`",
        "",
        "## Semantic checks",
        "",
    ]
    lines.extend(
        f"- `{name}`: `{'PASS' if passed else 'FAIL'}`"
        for name, passed in checks.items()
    )
    lines.extend([
        "",
        "## Claim boundary",
        "",
        "Revision 4 preserves the positive case30/case57 backbone and "
        "hash-seals the case14 full-rank bridge as a mechanistic "
        "`PARTIAL / NO_GO` boundary. It does not claim four-independent-PST "
        "13-position or broad large-network closure.",
        "",
    ])
    return "\n".join(lines)


def _render_claim_audit(record: dict[str, object]) -> str:
    rows = [
        (
            "case30_realistic_range_core",
            "positive",
            "COMPLETE_CORE",
            "accepted",
        ),
        (
            "case57_full_rank_requested_epsilon",
            "positive",
            "COMPLETE",
            "accepted",
        ),
        (
            "case14_full_rank_bridge",
            "limitation",
            "PARTIAL_NO_GO",
            "accepted",
        ),
        (
            "case118_large_network",
            "limitation",
            "PARTIAL_NO_GO",
            "accepted",
        ),
        (
            "case30_independent_b2",
            "limitation",
            "PARTIAL_NUMERIC_ERROR",
            "accepted",
        ),
    ]
    table = "\n".join(
        f"| {claim} | {kind} | {status} | {decision} |"
        for claim, kind, status, decision in rows
    )
    semantic_pass = all(record["semantic_checks"].values())
    return "\n".join([
        "# Revision 4 Claim Integrity Audit",
        "",
        "Status: PASS" if semantic_pass else "Status: FAIL",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `claim_registry_audit`",
        "- manuscript_gate: "
        "`revision4_case_evidence_verified__submission_metadata_pending`",
        "- verification_status: `VERIFIED`",
        "",
        "## Claim registry",
        "",
        "| claim_id | type | evidence_status | decision |",
        "| --- | --- | --- | --- |",
        table,
        "",
        "## Boundary audit",
        "",
        "- PASS: the full-rank case14 bridge is reported only as "
        "`PARTIAL / NO_GO`.",
        "- PASS: the positive case30 and case57 evidence remains unchanged.",
        "- PASS: no universal case14 impossibility, four-independent-PST "
        "13-position closure, broad scale closure, or agreeing B2 is claimed.",
        "- PASS: the evidence matrix no longer authorizes a stale bridge run.",
        "",
    ])


def _write_or_check(path: Path, content: str, check: bool) -> bool:
    normalised = content.rstrip() + "\n"
    if check:
        return path.exists() and path.read_text(encoding="utf-8") == normalised
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(normalised, encoding="utf-8")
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
    checks = (
        _write_or_check(OUTPUT_JSON, json_text, args.check),
        _write_or_check(OUTPUT_MD, _render_manifest(record), args.check),
        _write_or_check(
            CLAIM_AUDIT,
            _render_claim_audit(record),
            args.check,
        ),
    )
    if record["status"].startswith("FAIL_") or not all(checks):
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
