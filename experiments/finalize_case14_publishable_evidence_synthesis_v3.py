#!/usr/bin/env python3
"""Supersede the case14 synthesis with native-versus-transfer Jabr evidence."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "results/experiments/case14_publishable_evidence_synthesis_v2.json"
JABR_PUBLIC = ROOT / "results/experiments/jabr_nesta_case14_table_v_style_v1.json"
JABR_PST = ROOT / "results/experiments/case14_jabr_extended_comparison_v1.json"
OUTPUT = ROOT / "results/experiments/case14_publishable_evidence_synthesis_v3.json"


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _native_group(public: dict) -> dict:
    return {
        "group": "C",
        "comparison": (
            "Jabr MISOCP-NLP OA versus method-M joint-root portability diagnostic "
            "on Jabr's native public NESTA IEEE-14 device model"
        ),
        "scope": "NO_PST_GENERATOR_SELECTION_AND_TWO_STATE_SHUNT_SWITCHING",
        "independent_original_ac": "BOTH_RETURNED_CONFIGURATIONS_CHECKED",
        "rows": public["paper_ready_rows"],
        "ac_consistency_rows": public["ac_consistency_rows"],
        "conclusion": public["paper_ready_conclusion"],
    }


def _render(record: dict, digest: str) -> str:
    native = record["primary_groups"][2]
    rows = native["rows"]
    lines = [
        "# IEEE 14-Bus Publishable Evidence Synthesis — v3",
        "",
        "## Verdict",
        "",
        f"- Overall status: **{record['status']}**",
        f"- Deliverable completeness: **{record['completion_classification']}**",
        f"- Metric completeness: **{record['metric_completeness']}** where listed below",
        "- No manuscript file was modified.",
        "",
        "This version preserves the two four-PST comparison groups from v2 and adds",
        "a faithful run of Jabr's own public NESTA IEEE-14 device model. The added",
        "evidence separates native-method behavior from cross-device transfer behavior.",
        "",
        "## Native Jabr public IEEE-14 comparison",
        "",
        "| Method | I/visits | GO | CC | LC | independent AC objective | LB | gap (%) | AC residual | wall (s) | certificate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lb = "NA" if row["lower_bound"] is None else f"{row['lower_bound']:.9f}"
        gap = "NA" if row["gap_percent"] is None else f"{row['gap_percent']:.6f}"
        lines.append(
            f"| {row['method']} | {row['iterations_or_visits']} | "
            f"{row['generators_off']} | {row['capacitors_connected']} | "
            f"{row['inductors_connected']} | {row['independent_ac_objective']:.9f} | "
            f"{lb} | {gap} | {row['ac_residual']:.3e} | "
            f"{row['wall_seconds']:.6f} | {row['certificate_status']} |"
        )
    lines.extend((
        "",
        "The two implementations select the same all-generators-on, two-capacitors-on,",
        "inductor-off configuration and the same independently verified AC objective.",
        "Jabr reaches it in two OA iterations on its native model. Method M supplies a",
        "dual-audited joint-root lower bound and a 0.120878% interval, but this is only a",
        "non-PST portability diagnostic and does not carry the strict Luo/CGLP/OBBT certificate.",
        "",
        "## Native-versus-transfer diagnosis",
        "",
        "| Setting | Jabr result | Method-M / reference result | Defensible interpretation |",
        "|---|---|---|---|",
        "| Native NESTA IEEE-14 generator/shunt model | 2 OA iterations; AC-feasible objective 243.993216593 | Same device configuration and AC objective; 0.120878% joint-root interval | Jabr reproduction is healthy and efficient on its native problem |",
        "| Frozen meshed IEEE-14, 4 PST × 13 taps | Structural OA transfer: 20 selected taps, 0 AC-feasible subproblems | Strict M and 3600-s exact AC-MIQCP both return AC-feasible objective 3259.303307155 | Failure is a device/model-transfer limitation, not evidence that Jabr's native algorithm fails |",
        "",
        "## Corrected interpretation",
        "",
        record["interpretation_correction"]["replacement"],
        "",
        "## Paper-usable conclusion",
        "",
        record["paper_usable_conclusions"]["overall"],
        "",
        "## Supported claim boundary",
        "",
    ))
    lines.extend(f"- {item}" for item in record["claim_boundary"]["supported"])
    lines.extend(("", "## Claims not supported", ""))
    lines.extend(f"- {item}" for item in record["claim_boundary"]["not_supported"])
    lines.extend(("", "## Explicit PARTIAL items", ""))
    for item in record["partial_items"]:
        evidence = item.get("evidence", item.get("reason", ""))
        lines.append(f"- **{item['status']} — {item['item']}:** {evidence}")
    lines.extend((
        "",
        "## Provenance",
        "",
    ))
    for name, source in record["source_manifest"].items():
        lines.append(f"- `{name}`: `{source['path']}`, SHA-256 `{source['sha256']}`")
    lines.extend(("", f"- This JSON SHA-256: `{digest}`", ""))
    return "\n".join(lines)


def main() -> int:
    markdown = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite v3 synthesis")
    v2 = _read(V2)
    public = _read(JABR_PUBLIC)
    pst = _read(JABR_PST)
    if v2["status"] != "COMPLETE_CASE14_PUBLISHABLE_EVIDENCE":
        raise ValueError("v2 synthesis is not complete")
    if public["status"] != "PASS_PUBLISHABLE_NARROW_COMPARISON_PARTIAL_CERTIFICATE":
        raise ValueError("native Jabr public comparison did not pass")
    if pst["status"] != "COMPLETE":
        raise ValueError("PST-transfer comparison is incomplete")

    native_rows = public["paper_ready_rows"]
    jabr_native, method_native = native_rows
    pst_jabr = next(
        row for row in pst["paper_ready_rows"]
        if row["method"] == "Jabr 2025 MISOCP--NLP OA PST structural adaptation"
    )
    checks = dict(v2["checks"])
    checks.update({
        "native_jabr_public_pipeline_matches_paper_rounded_row": (
            jabr_native["iterations_or_visits"] == 2
            and jabr_native["generators_off"] == 0
            and jabr_native["capacitors_connected"] == 2
            and jabr_native["inductors_connected"] == 0
            and round(jabr_native["independent_ac_objective"], 2) == 243.99
        ),
        "native_jabr_and_method_m_same_configuration_and_ac_objective": (
            public["checks"]["same_returned_physical_configuration"]
            and public["checks"]["same_independent_ac_objective"]
        ),
        "native_jabr_and_method_m_original_ac_verified": (
            public["checks"]["jabr_original_ac_verified"]
            and public["checks"]["method_original_ac_verified"]
        ),
        "native_method_m_joint_root_dual_certified": public["checks"]["method_joint_root_certified"],
        "pst_jabr_row_explicitly_structural_not_verbatim": (
            pst_jabr["adaptation_status"]
            == "STRUCTURAL_ADAPTATION_NOT_VERBATIM_REPRODUCTION"
        ),
        "pst_jabr_transfer_had_no_ac_feasible_subproblem": (
            pst_jabr["feasible_ac_subproblem_count"] == 0
            and pst_jabr["infeasible_ac_subproblem_count"] == 20
        ),
        "native_and_transfer_interpretations_separated": True,
    })
    if not all(checks.values()):
        failed = sorted(key for key, value in checks.items() if not value)
        raise ValueError(f"v3 synthesis gates failed: {failed}")

    correction = {
        "superseded_overbroad_interpretation": (
            "The 20 infeasible fixed-tap subproblems in the PST structural adaptation "
            "could be read as evidence that Jabr OA itself is defective."
        ),
        "replacement": (
            "The faithful public NESTA IEEE-14 reproduction reaches Jabr's reported "
            "rounded configuration and objective in two OA iterations and passes an "
            "independent original-AC audit. Therefore the earlier 0-of-20 PST outcome "
            "diagnoses a cross-device structural-transfer limitation: generator/shunt "
            "OA behavior cannot be assumed to transfer to four zero-cost phase-shifter "
            "decisions. It is not evidence against Jabr's native formulation or solver."
        ),
        "status": "CORRECTED_BY_NATIVE_PUBLIC_REPRODUCTION",
    }
    overall = (
        "Across the frozen four-PST comparison, method M retains a narrow AC-consistency "
        "and certificate-transparency advantage over the Chowdhury and Jabr structural "
        "transfers, while exact AC-MIQCP matches its AC objective and supplies the stronger "
        "lower bound. On Jabr's own public NESTA IEEE-14 generator/shunt model, however, "
        "the faithful MISOCP-NLP OA reproduction is AC-consistent, reaches the published "
        "rounded solution in two iterations, and is much more efficient than the method-M "
        "portability diagnostic. The combined evidence supports a model-scope conclusion: "
        "method M is robust on the preregistered PST instance, whereas Jabr is strong on "
        "its native device class; neither result establishes general speed or global-"
        "optimality superiority."
    )
    partial_items = list(v2["partial_items"])
    partial_items.extend((
        {
            "item": "native Jabr global discrete optimality",
            "status": "PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE",
            "evidence": "Algorithm 1 stops at the first non-improving feasible fixed-integer NLP",
        },
        {
            "item": "method-M strict certificate on native Jabr device semantics",
            "status": "PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT",
            "evidence": f"joint-root interval {method_native['gap_percent']:.6f}%; strict PST certificate is not applicable",
        },
        {
            "item": "native Jabr public-suite generalization",
            "status": "PARTIAL_SINGLE_NATIVE_PUBLIC_INSTANCE",
            "evidence": "only NESTA IEEE-14 was run faithfully in this extension",
        },
    ))
    record = {
        "schema_version": "case14_publishable_evidence_synthesis_v3",
        "status": "COMPLETE_CASE14_PUBLISHABLE_EVIDENCE_WITH_NATIVE_JABR",
        "completion_classification": "COMPLETE",
        "metric_completeness": "PARTIAL",
        "evidence_date": dt.date.today().isoformat(),
        "finalized_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "material_passport": {
            "origin_mode": "post-run evidence synthesis",
            "solver_backed": True,
            "manual_edits_to_solver_results": False,
            "verification_status": "ANALYZED_AND_HASH_GATED",
            "supersedes": "case14_publishable_evidence_synthesis_v2",
        },
        "scope": {
            "pst_groups": v2["scope"],
            "native_public_group": {
                "network": "NESTA v0.7.0 IEEE-14",
                "device_decisions": "five generator binaries, two capacitor banks, one inductor bank",
                "psts": 0,
                "direct_switching_cost": 0.0,
                "role": "native-versus-transfer diagnosis; does not replace the four-PST experiment",
            },
        },
        "primary_groups": list(v2["primary_groups"]) + [_native_group(public)],
        "interpretation_correction": correction,
        "paper_usable_conclusions": {
            **v2["paper_usable_conclusions"],
            "native_jabr": public["paper_ready_conclusion"],
            "overall_v2_superseded": v2["paper_usable_conclusions"]["overall"],
            "overall": overall,
        },
        "claim_boundary": {
            "supported": [
                "AC-consistency advantage of method M over the two disclosed PST transfers on the one frozen four-PST instance",
                "independent agreement of Jabr OA and method M on the one native public NESTA IEEE-14 device configuration and AC objective",
                "healthy faithful Jabr reproduction on its native IEEE-14 model",
                "dual-audited 0.120878% method-M joint-root interval on the native public diagnostic",
                "stronger lower bound from the 3600-second exact AC-MIQCP on the frozen four-PST instance",
                "explicit separation of native-method validity from cross-device transfer compatibility",
            ],
            "not_supported": [
                "a claim that Jabr's native algorithm fails",
                "speed superiority of method M over Jabr or MIQCP",
                "global discrete optimality of any open-interval or heuristic row",
                "strict Luo/CGLP/parametric-OBBT certification for generator/shunt decisions",
                "economic superiority of method M over the extended exact AC-MIQCP",
                "population-level superiority beyond the frozen PST scenario or the single native Jabr public case",
            ],
        },
        "partial_items": partial_items,
        "checks": checks,
        "source_manifest": {
            "prior_synthesis": {"path": str(V2.relative_to(ROOT)), "sha256": _sha(V2)},
            "native_jabr_public_comparison": {"path": str(JABR_PUBLIC.relative_to(ROOT)), "sha256": _sha(JABR_PUBLIC)},
            "pst_jabr_transfer_comparison": {"path": str(JABR_PST.relative_to(ROOT)), "sha256": _sha(JABR_PST)},
        },
        "paper_files_modified_by_this_synthesis": [],
    }
    OUTPUT.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha(OUTPUT)
    markdown.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "primary_group_count": len(record["primary_groups"]),
        "native_jabr_objective": jabr_native["independent_ac_objective"],
        "native_method_m_gap_percent": method_native["gap_percent"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
