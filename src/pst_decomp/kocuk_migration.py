from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class KocukMigrationItem:
    component: str
    upstream_file: str
    upstream_token: str
    current_status: str
    blocking: bool
    note: str


@dataclass(frozen=True)
class KocukMigrationAudit:
    status: str
    verdict: str
    items: tuple[KocukMigrationItem, ...]


def _has_token(root: Path, file_name: str, token: str) -> bool:
    path = root / file_name
    if not path.exists():
        return False
    return token in path.read_text(encoding="utf-8")


def _item(
    root: Path,
    component: str,
    upstream_file: str,
    upstream_token: str,
    current_status: str,
    blocking: bool,
    note: str,
) -> KocukMigrationItem:
    token_status = "found" if _has_token(root, upstream_file, upstream_token) else "missing"
    return KocukMigrationItem(
        component=component,
        upstream_file=upstream_file,
        upstream_token=f"{upstream_token}:{token_status}",
        current_status=current_status,
        blocking=blocking,
        note=note,
    )


def audit_kocuk_migration(reference_root: Path) -> KocukMigrationAudit:
    items = (
        _item(
            reference_root,
            "tap_endogenous_selector",
            "tap_endogenous.py",
            "tap_exact_one",
            "concept_ported",
            False,
            "Current finite master enumerates site, size, and tap but lacks lifted SOCP variables.",
        ),
        _item(
            reference_root,
            "solver_dependency",
            "tap_endogenous.py",
            "gurobipy",
            "not_ported",
            True,
            "Reference formulation depends on Gurobi; current project is standard-library only.",
        ),
        _item(
            reference_root,
            "bim_socp_relaxation",
            "socp_model.py",
            "BIMSOCPModel",
            "not_ported",
            True,
            "Current near-AC subproblem solves nonlinear PF, not BIM SOCP relaxations.",
        ),
        _item(
            reference_root,
            "spatial_branching",
            "spatial_bc.py",
            "SpatialBranchAndCut",
            "not_ported",
            True,
            "Current decomposition exhausts a finite domain instead of branching on angle residuals.",
        ),
        _item(
            reference_root,
            "strong_cut_semantics",
            "spatial_bc.py",
            "kocuk_spatial_branch_and_cut_best_lower_bound",
            "not_ported",
            True,
            "Finite no-good/incumbent cuts are valid finite-domain certificates only.",
        ),
    )
    source_ok = all(item.upstream_token.endswith(":found") for item in items)
    return KocukMigrationAudit(
        status="PASS" if source_ok else "FAIL",
        verdict="partial_migration_map_only",
        items=items,
    )


def render_kocuk_migration_report(audit: KocukMigrationAudit) -> str:
    lines = [
        "# Kocuk Migration Audit",
        "",
        f"Status: {audit.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `migration_audit`",
        f"- verdict: `{audit.verdict}`",
        "- source_scope: `../17 分支定界+移相变压器/src/kocuk_bim`",
        "",
        "## Component Matrix",
        "",
        "| component | upstream_file | upstream_token | current_status | blocking |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in audit.items:
        lines.append(
            f"| {item.component} | `{item.upstream_file}` | "
            f"`{item.upstream_token}` | {item.current_status} | {item.blocking} |"
        )
    lines.extend([
        "",
        "## Overclaim Guard",
        "",
        "The current finite no-good cuts are not strong SOCP/Benders cuts.",
        "They certify only the evaluated finite candidate domain. A Transactions",
        "claim still needs the BIM SOCP relaxation, spatial branching, and solver",
        "backed lower-bound semantics to be ported or replaced by an equivalent.",
    ])
    return "\n".join(lines) + "\n"
