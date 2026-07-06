from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .bim_socp_feasibility import solve_case54_fixed_tap_bim_socp
from .case54 import load_case54
from .pst_siting import (
    Site,
    _candidate_config,
    default_case54_candidate_sites,
    default_case54_size_options,
    optimize_siting_sizing,
)


@dataclass(frozen=True)
class BIMSOCPSitingSizingCandidate:
    site: Site
    size_name: str
    tap: int
    subproblem_status: str
    solver_status: str
    subproblem_objective: float
    master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float


@dataclass(frozen=True)
class BIMSOCPSitingSizingResult:
    status: str
    site_count: int
    size_count: int
    candidate_count: int
    solved_candidate_count: int
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    near_ac_best_site: Site | None
    near_ac_best_size_name: str | None
    near_ac_best_tap: int | None
    best_master_objective: float
    max_power_balance_residual: float
    max_soc_violation: float
    candidates: tuple[BIMSOCPSitingSizingCandidate, ...]


def _candidate(
    data_dir: str | Path,
    site: Site,
    size,
    tap: int,
    *,
    load_scale: float,
    tap_penalty: float,
) -> BIMSOCPSitingSizingCandidate:
    result = solve_case54_fixed_tap_bim_socp(
        data_dir,
        tap=tap,
        config=_candidate_config(site, size, load_scale=load_scale),
    )
    master_objective = (
        result.objective_value
        + size.install_cost
        + tap_penalty * abs(tap)
    )
    return BIMSOCPSitingSizingCandidate(
        site=site,
        size_name=size.name,
        tap=tap,
        subproblem_status=result.status,
        solver_status=result.solver_status,
        subproblem_objective=result.objective_value,
        master_objective=master_objective,
        max_power_balance_residual=result.max_power_balance_residual,
        max_soc_violation=result.max_soc_violation,
    )


def _select_best(
    candidates: tuple[BIMSOCPSitingSizingCandidate, ...],
) -> BIMSOCPSitingSizingCandidate | None:
    feasible = tuple(item for item in candidates if item.subproblem_status == "PASS")
    if not feasible:
        return None
    return min(
        feasible,
        key=lambda item: (
            item.master_objective,
            item.site,
            item.size_name,
            item.tap,
        ),
    )


def run_case54_bim_socp_siting_sizing(
    data_dir: str | Path,
    *,
    site_limit: int = 2,
    load_scale: float = 0.05,
    tap_penalty: float = 0.002,
) -> BIMSOCPSitingSizingResult:
    case = load_case54(data_dir)
    sites = default_case54_candidate_sites(case, limit=site_limit)
    sizes = default_case54_size_options()
    near_ac = optimize_siting_sizing(case, sites, sizes, load_scale=load_scale)
    candidates: tuple[BIMSOCPSitingSizingCandidate, ...] = ()
    for site in sites:
        for size in sizes:
            for tap in size.tap_values:
                candidates = candidates + (
                    _candidate(
                        data_dir,
                        site,
                        size,
                        tap,
                        load_scale=load_scale,
                        tap_penalty=tap_penalty,
                    ),
                )
    best = _select_best(candidates)
    solved = sum(1 for item in candidates if item.subproblem_status == "PASS")
    max_balance = max(
        (item.max_power_balance_residual for item in candidates),
        default=float("inf"),
    )
    max_soc = max((item.max_soc_violation for item in candidates), default=float("inf"))
    status = (
        "PASS"
        if best is not None
        and solved == len(candidates)
        and best.site == near_ac.best_site
        and best.size_name == near_ac.best_size_name
        and best.tap == near_ac.best_tap
        and max_balance <= 1e-8
        and max_soc <= 1e-8
        else "FAIL"
    )
    return BIMSOCPSitingSizingResult(
        status=status,
        site_count=len(sites),
        size_count=len(sizes),
        candidate_count=len(candidates),
        solved_candidate_count=solved,
        best_site=best.site if best is not None else None,
        best_size_name=best.size_name if best is not None else None,
        best_tap=best.tap if best is not None else None,
        near_ac_best_site=near_ac.best_site,
        near_ac_best_size_name=near_ac.best_size_name,
        near_ac_best_tap=near_ac.best_tap,
        best_master_objective=best.master_objective if best is not None else float("inf"),
        max_power_balance_residual=max_balance,
        max_soc_violation=max_soc,
        candidates=candidates,
    )


def render_bim_socp_siting_sizing_report(
    result: BIMSOCPSitingSizingResult,
) -> str:
    lines = [
        "# BIM SOCP Siting Sizing Bridge",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `case54_bim_socp_siting_sizing_bridge`",
        "- limitation: `not a complete siting/sizing MISOCP proof`",
        "",
        "## Summary",
        "",
        f"- site_count: `{result.site_count}`",
        f"- size_count: `{result.size_count}`",
        f"- candidate_count: `{result.candidate_count}`",
        f"- solved_candidate_count: `{result.solved_candidate_count}`",
        f"- best_site: `{result.best_site}`",
        f"- best_size_name: `{result.best_size_name}`",
        f"- best_tap: `{result.best_tap}`",
        f"- near_ac_best_site: `{result.near_ac_best_site}`",
        f"- near_ac_best_size_name: `{result.near_ac_best_size_name}`",
        f"- near_ac_best_tap: `{result.near_ac_best_tap}`",
        f"- best_master_objective: `{result.best_master_objective:.6e}`",
        f"- max_power_balance_residual: `{result.max_power_balance_residual:.6e}`",
        f"- max_soc_violation: `{result.max_soc_violation:.6e}`",
        "",
        "## Candidate Trace",
        "",
        "| site | size | tap | status | master_obj | balance | soc |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: |",
    ]
    for item in result.candidates[:16]:
        lines.append(
            f"| {item.site} | {item.size_name} | {item.tap} | "
            f"{item.subproblem_status} | {item.master_objective:.3e} | "
            f"{item.max_power_balance_residual:.3e} | {item.max_soc_violation:.3e} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "This audit enumerates a small 54-node PST site/size/tap master",
            "domain and solves one BIM/SOCP subproblem per candidate. PASS",
            "means the conic bridge selects the same candidate as the existing",
            "near-AC finite optimizer on this domain. It is not a complete",
            "siting/sizing MISOCP proof.",
        ]
    )
    return "\n".join(lines) + "\n"
