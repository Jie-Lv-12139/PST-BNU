from __future__ import annotations

import cmath
import math
from dataclasses import dataclass, replace

from .case54 import Case54Data
from .case54_ac import (
    Case54ACConfig,
    Case54ACResult,
    _series_y,
    solve_case54_fixed_tap,
)


Site = tuple[int, int]


@dataclass(frozen=True)
class PSTSizeOption:
    name: str
    tap_values: tuple[int, ...]
    step_deg: float
    install_cost: float
    rating_mva: float = 10.0


@dataclass(frozen=True)
class PSTSitingSizingCandidate:
    site: Site
    size: PSTSizeOption
    tap: int
    status: str
    max_residual: float
    v_min: float
    v_max: float
    real_loss: float
    mean_abs_angle: float
    pst_flow_mva: float
    capacity_margin_mva: float
    flow_objective: float
    objective: float
    iterations: int


@dataclass(frozen=True)
class PSTSitingSizingResult:
    status: str
    best_site: Site | None
    best_size_name: str | None
    best_tap: int | None
    objective: float
    candidates: tuple[PSTSitingSizingCandidate, ...]


def default_case54_candidate_sites(case: Case54Data, limit: int = 6) -> tuple[Site, ...]:
    source_nodes = set(case.source_nodes)
    source_connected: list[Site] = []
    remaining: list[Site] = []
    seen: set[Site] = set()

    for branch in case.branches:
        site = (branch.from_node, branch.to_node)
        key = tuple(sorted(site))
        if key in seen:
            continue
        seen.add(key)
        if branch.from_node in source_nodes or branch.to_node in source_nodes:
            source_connected.append(site)
        else:
            remaining.append(site)

    return tuple((source_connected + remaining)[:limit])


def default_case54_size_options() -> tuple[PSTSizeOption, ...]:
    return (
        PSTSizeOption("small-angle", (-1, 0, 1), 1.25, 0.001, 0.5),
        PSTSizeOption("medium-angle", (-2, -1, 0, 1, 2), 2.50, 0.004, 1.0),
    )


def _candidate_config(
    site: Site,
    size: PSTSizeOption,
    load_scale: float,
) -> Case54ACConfig:
    base = Case54ACConfig.smoke(tap_values=size.tap_values, load_scale=load_scale)
    return replace(
        base,
        pst_from_node=site[0],
        pst_to_node=site[1],
        step_deg=size.step_deg,
    )


def _candidate_from_flow(
    case: Case54Data,
    site: Site,
    size: PSTSizeOption,
    flow: Case54ACResult,
) -> PSTSitingSizingCandidate:
    pst_flow = _pst_flow_mva(case, site, size, flow)
    margin = size.rating_mva - pst_flow
    status = flow.status
    if flow.status == "converged" and margin < -1e-9:
        status = "capacity_violation"
    penalty = 0.0 if status == "converged" else 1000.0 + max(0.0, -margin)
    objective = flow.objective + size.install_cost + penalty
    return PSTSitingSizingCandidate(
        site=site,
        size=size,
        tap=flow.tap,
        status=status,
        max_residual=flow.max_residual,
        v_min=flow.v_min,
        v_max=flow.v_max,
        real_loss=flow.real_loss,
        mean_abs_angle=flow.mean_abs_angle,
        pst_flow_mva=pst_flow,
        capacity_margin_mva=margin,
        flow_objective=flow.objective,
        objective=objective,
        iterations=flow.iterations,
    )


def _pst_flow_mva(
    case: Case54Data,
    site: Site,
    size: PSTSizeOption,
    flow: Case54ACResult,
) -> float:
    branch = next(
        item
        for item in case.branches
        if (item.from_node, item.to_node) == site
    )
    pos = {node_id: idx for idx, node_id in enumerate(flow.node_order)}
    vf = flow.voltages[pos[site[0]]]
    vt = flow.voltages[pos[site[1]]]
    y = _series_y(case, branch.length_km)
    alpha = math.radians(float(flow.tap) * size.step_deg)
    i_from = y * vf - y * cmath.exp(1j * alpha) * vt
    i_to = y * vt - y * cmath.exp(-1j * alpha) * vf
    s_from = vf * i_from.conjugate()
    s_to = vt * i_to.conjugate()
    return max(abs(s_from), abs(s_to)) * float(case.params.get("S_BASE", 1.0))


def enumerate_siting_sizing(
    case: Case54Data,
    sites: tuple[Site, ...] | None = None,
    sizes: tuple[PSTSizeOption, ...] | None = None,
    *,
    load_scale: float = 0.05,
) -> tuple[PSTSitingSizingCandidate, ...]:
    site_domain = sites if sites is not None else default_case54_candidate_sites(case)
    size_domain = sizes if sizes is not None else default_case54_size_options()
    candidates: list[PSTSitingSizingCandidate] = []

    for site in site_domain:
        for size in size_domain:
            config = _candidate_config(site, size, load_scale)
            for tap in size.tap_values:
                flow = solve_case54_fixed_tap(case, config, tap)
                candidates.append(_candidate_from_flow(case, site, size, flow))

    return tuple(candidates)


def optimize_siting_sizing(
    case: Case54Data,
    sites: tuple[Site, ...] | None = None,
    sizes: tuple[PSTSizeOption, ...] | None = None,
    *,
    load_scale: float = 0.05,
) -> PSTSitingSizingResult:
    candidates = enumerate_siting_sizing(
        case,
        sites,
        sizes,
        load_scale=load_scale,
    )
    feasible = tuple(item for item in candidates if item.status == "converged")
    if not feasible:
        return PSTSitingSizingResult("infeasible", None, None, None, float("inf"), candidates)

    best = min(
        feasible,
        key=lambda item: (item.objective, item.site, item.size.name, item.tap),
    )
    return PSTSitingSizingResult(
        status="optimal",
        best_site=best.site,
        best_size_name=best.size.name,
        best_tap=best.tap,
        objective=best.objective,
        candidates=candidates,
    )
