from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EvidenceItem:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    evidence_status: str
    note: str


def read_report_status(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("Status:"):
            return line.split(":", 1)[1].strip()
    return "MISSING"


def _status(root: Path, relative_path: str) -> str:
    path = root / relative_path
    return read_report_status(path) if path.exists() else "MISSING"


def _item(
    root: Path,
    requirement: str,
    state: str,
    blocking: bool,
    evidence_path: str,
    note: str,
) -> EvidenceItem:
    status = _status(root, evidence_path) if evidence_path else "MISSING"
    return EvidenceItem(
        requirement=requirement,
        state=state,
        blocking=blocking,
        evidence_path=evidence_path,
        evidence_status=status,
        note=note,
    )


def build_trans_readiness_matrix(root: Path) -> tuple[EvidenceItem, ...]:
    return (
        _item(
            root,
            "Toy recourse cut validity",
            "proved",
            True,
            "results/validation/toy_validation.md",
            "Cuts match exhaustive truth on a finite toy recourse model.",
        ),
        _item(
            root,
            "Master-tap/subproblem bridge",
            "proved",
            True,
            "results/validation/pst_bridge_validation.md",
            "Discrete tap master agrees with fixed-tap enumeration.",
        ),
        _item(
            root,
            "Two-bus near-AC tap optimization",
            "proved",
            True,
            "results/validation/ac_pf_tap_validation.md",
            "Fixed tap subproblem solves nonlinear AC equations.",
        ),
        _item(
            root,
            "54-node data provenance and parser",
            "proved",
            True,
            "results/validation/case54_inventory.md",
            "Copied local 54-node data are parsed without changing source folders.",
        ),
        _item(
            root,
            "54-node near-AC tap smoke",
            "partial",
            True,
            "results/validation/case54_ac_smoke.md",
            "Large-case AC residual closes, but this is smoke-scale validation.",
        ),
        _item(
            root,
            "54-node near-AC load stress sweep",
            "partial",
            True,
            "results/validation/case54_load_stress.md",
            "Tap optimization converges across load scales; external cases remain open.",
        ),
        _item(
            root,
            "PST siting/sizing capacity gate",
            "partial",
            True,
            "results/validation/pst_siting_validation.md",
            "Finite site/size/tap master filters branch PST MVA violations.",
        ),
        _item(
            root,
            "PST siting/sizing load stress sweep",
            "partial",
            True,
            "results/validation/pst_siting_stress.md",
            "Joint site/size/tap optimization is rerun across load scales.",
        ),
        _item(
            root,
            "Full near-AC decomposition benchmark",
            "partial",
            True,
            "results/validation/decomposition_benchmark.md",
            "Finite master/subproblem trace matches exhaustive enumeration; still needs strong branch-and-cut cuts.",
        ),
        _item(
            root,
            "Decomposition load stress sweep",
            "partial",
            True,
            "results/validation/decomposition_stress.md",
            "Finite decomposition trace matches exhaustive enumeration across load scales.",
        ),
        _item(
            root,
            "Kocuk SOCP branch-and-cut migration map",
            "partial",
            True,
            "results/validation/kocuk_migration_audit.md",
            "Upstream PST/SOCP/spatial-B&C components are mapped; solver-backed strong cuts are not ported.",
        ),
        _item(
            root,
            "BIM/SOCP lifted AC diagnostic",
            "partial",
            True,
            "results/validation/socp_diagnostics.md",
            "AC voltage states satisfy lifted edge-SOC checks; no SOCP lower-bound proof yet.",
        ),
        _item(
            root,
            "Kocuk spatial branching kernel",
            "partial",
            True,
            "results/validation/spatial_branching_probe.md",
            "Branch rule and immutable box split are ported; no SOCP node lower bounds yet.",
        ),
        _item(
            root,
            "Spatial tree leaf coverage certificate",
            "partial",
            True,
            "results/validation/spatial_tree_coverage.md",
            "Leaf boxes cover the constant parent box; no SOCP leaf relaxation proof yet.",
        ),
        _item(
            root,
            "Leaf AT/EC envelope input validity",
            "partial",
            True,
            "results/validation/leaf_envelope_validity.md",
            "Leaf bounds are safe for local AT/EC recomputation; cuts are not implemented yet.",
        ),
        _item(
            root,
            "Sampled AT envelope construction",
            "partial",
            True,
            "results/validation/at_envelope_sampling.md",
            "Local arctangent envelope planes pass sampled checks; no SOCP node dual cuts yet.",
        ),
        _item(
            root,
            "Sampled Edge-SOC leaf diagnostics",
            "partial",
            True,
            "results/validation/edge_soc_sampling.md",
            "Leaf boxes are sampled for SOC violations; edge cuts are not implemented yet.",
        ),
        _item(
            root,
            "Edge-SOC separating cut sanity",
            "partial",
            True,
            "results/validation/edge_soc_cut_sanity.md",
            "A separating plane is validated on samples; it is not solver-integrated yet.",
        ),
        _item(
            root,
            "Sampled Edge-SOC cut loop closure",
            "partial",
            True,
            "results/validation/edge_soc_cut_loop.md",
            "A finite sampled separation loop closes; full solver integration remains open.",
        ),
        _item(
            root,
            "Analytic Edge-SOC box worst-point cuts",
            "partial",
            True,
            "results/validation/edge_soc_box_cuts.md",
            "Per-box analytic worst points are cut closed; node lower bounds remain open.",
        ),
        _item(
            root,
            "Edge-SOC cut-loop validity audit",
            "partial",
            True,
            "results/validation/edge_soc_cut_validity.md",
            "Generated cuts are source-separating and sampled-valid on rank-one AC points.",
        ),
        _item(
            root,
            "Edge-SOC leaf-box vertex coverage",
            "partial",
            True,
            "results/validation/edge_soc_vertex_coverage.md",
            "All finite leaf-edge box vertices are cut closed; solver lower bounds remain open.",
        ),
        _item(
            root,
            "Baseline, scalability, and ablation benchmark",
            "partial",
            True,
            "results/validation/case54_benchmarks.md",
            "Has no-PST, fixed-site, ablation, and site-limit scaling rows; needs broader cases and repeat timing.",
        ),
        _item(
            root,
            "Repeated case54 benchmark timing",
            "partial",
            True,
            "results/validation/case54_repeat_timing.md",
            "Repeated runs show objective stability; broader external cases remain open.",
        ),
        _item(
            root,
            "Manuscript claim/reference integrity gate",
            "partial",
            True,
            "results/validation/claim_integrity_audit.md",
            "Pre-manuscript claim registry binds internal claims to PASS reports; final draft still needs reference audit.",
        ),
    )


def overall_readiness_verdict(matrix: tuple[EvidenceItem, ...]) -> str:
    blocking_open = any(item.blocking and item.state != "proved" for item in matrix)
    return "not_ready_for_trans_submission" if blocking_open else "ready_for_draft_review"


def render_trans_readiness_report(root: Path) -> str:
    matrix = build_trans_readiness_matrix(root)
    verdict = overall_readiness_verdict(matrix)
    lines = [
        "# Trans Readiness Audit",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `theory_to_pst_numerical_closure`",
        "- verification_status: `ANALYZED`",
        f"- verdict: `{verdict}`",
        "",
        "## Evidence Matrix",
        "",
        "| requirement | state | blocking | evidence_status | evidence |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in matrix:
        evidence = item.evidence_path if item.evidence_path else "not yet produced"
        lines.append(
            f"| {item.requirement} | {item.state} | {item.blocking} | "
            f"{item.evidence_status} | `{evidence}` |"
        )
    lines.extend([
        "",
        "## Blocking Gaps",
        "",
    ])
    for item in matrix:
        if item.blocking and item.state != "proved":
            lines.append(f"- **{item.requirement}:** {item.note}")
    lines.extend([
        "",
        "## Interpretation",
        "",
        "The current evidence is strong enough to justify continuing the",
        "algorithmic path, but not strong enough to claim Transactions-level",
        "submission readiness. Numerical PASS reports are treated as authoritative",
        "within their scoped experiments; smoke tests remain partial evidence.",
    ])
    return "\n".join(lines) + "\n"
