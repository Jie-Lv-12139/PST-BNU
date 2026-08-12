"""Factorized-master diagnostic for Jabr non-PST discrete controls.

This deliberately uses only point-support optimality cuts.  Such a cut raises
the master epigraph at one evaluated pure configuration and leaves every other
configuration at the network-independent floor.  It is globally valid but
strictly weaker than the PST-parametric CGLP/OBBT cuts, whose coefficients do
not transfer to generator commitment and switched shunts.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Sequence

from .jabr_public_case import JabrControlData, JabrSelectorStudy
from .matpower_case import MatpowerCase
from .matpower_luo_master import (
    FactorizedMasterWorkspace,
    MatpowerMasterCut,
    MatpowerMasterFeasibilityCut,
)


@dataclass(frozen=True)
class JabrDiagnosticMasterStep:
    iteration: int
    selected_configuration: tuple[int, ...]
    master_lower_bound: float
    incumbent_upper_bound: float
    relative_gap: float
    evaluated_configuration_count: int


class JabrPointSupportMaster:
    """Persistent one-hot master with auditable point-support cuts only."""

    def __init__(
        self,
        study: JabrSelectorStudy,
        global_floor: float,
        *,
        feasibility_cuts: Sequence[MatpowerMasterFeasibilityCut] = (),
        initial_preference: Sequence[int] | None = None,
    ) -> None:
        if not math.isfinite(global_floor):
            raise ValueError("diagnostic master floor must be finite")
        self.study = study
        self.global_floor = float(global_floor)
        self.workspace = FactorizedMasterWorkspace(study, self.global_floor)
        self.cuts: list[MatpowerMasterCut] = []
        self.feasibility_cuts = list(feasibility_cuts)
        self.excluded: list[tuple[int, ...]] = []
        self.evaluated: list[tuple[int, ...]] = []
        self.steps: list[JabrDiagnosticMasterStep] = []
        self.initial_preference = (
            None
            if initial_preference is None
            else self.study.validate_tap_vector(initial_preference)
        )
        self._first_selection_pending = self.initial_preference is not None

    def select(self):
        if self._first_selection_pending:
            self._first_selection_pending = False
            return self._preferred_master_solution(self.initial_preference)
        return self.workspace.solve(
            self.cuts,
            feasibility_cuts=self.feasibility_cuts,
            excluded_tap_vectors=self.excluded,
        )

    def prefer_configuration(self, tap_vector: Sequence[int]):
        """Set a deterministic initial master start without adding information."""
        tap = self.study.validate_tap_vector(tap_vector)
        self.initial_preference = tap
        self._first_selection_pending = True

    def _preferred_master_solution(self, tap_vector):
        from .matpower_luo_master import MatpowerMasterSolution

        tap = self.study.validate_tap_vector(tap_vector)
        y = self.study.selector_layout.encode(tap)
        if any(cut.value(y) > 1e-9 for cut in self.feasibility_cuts):
            raise ValueError("initial master preference violates an analytic feasibility cut")
        return MatpowerMasterSolution(
            status="optimal",
            selected_tap_vector=tap,
            y=y,
            eta=self.global_floor,
            lower_bound=self.global_floor,
            active_cut_count=0,
            max_cut_violation=0.0,
        )

    def add_evaluated_point(
        self,
        tap_vector: Sequence[int],
        certified_lower_bound: float,
        incumbent_upper_bound: float,
    ) -> MatpowerMasterCut:
        tap = self.study.validate_tap_vector(tap_vector)
        if tap in self.evaluated:
            raise ValueError("diagnostic master point must be new")
        if not math.isfinite(certified_lower_bound):
            raise ValueError("point lower bound must be finite")
        if certified_lower_bound < self.global_floor - 1e-8:
            raise ValueError("point lower bound cannot be below the global floor")
        cut = point_support_cut(
            self.study,
            tap,
            global_floor=self.global_floor,
            point_lower_bound=float(certified_lower_bound),
        )
        self.cuts.append(cut)
        self.evaluated.append(tap)
        next_master = self.workspace.solve(
            self.cuts,
            feasibility_cuts=self.feasibility_cuts,
            excluded_tap_vectors=self.excluded,
        )
        relative_gap = (
            float("inf")
            if not math.isfinite(incumbent_upper_bound)
            else max(0.0, incumbent_upper_bound - next_master.lower_bound)
            / max(abs(incumbent_upper_bound), 1.0)
        )
        self.steps.append(JabrDiagnosticMasterStep(
            iteration=len(self.evaluated),
            selected_configuration=tap,
            master_lower_bound=next_master.lower_bound,
            incumbent_upper_bound=float(incumbent_upper_bound),
            relative_gap=relative_gap,
            evaluated_configuration_count=len(self.evaluated),
        ))
        return cut

    def record_infeasible_point(
        self,
        tap_vector: Sequence[int],
        incumbent_upper_bound: float,
    ) -> None:
        tap = self.study.validate_tap_vector(tap_vector)
        self.exclude_certified_infeasible(tap)
        self.evaluated.append(tap)
        next_master = self.workspace.solve(
            self.cuts,
            feasibility_cuts=self.feasibility_cuts,
            excluded_tap_vectors=self.excluded,
        )
        relative_gap = (
            float("inf")
            if not math.isfinite(incumbent_upper_bound)
            else max(0.0, incumbent_upper_bound - next_master.lower_bound)
            / max(abs(incumbent_upper_bound), 1.0)
        )
        self.steps.append(JabrDiagnosticMasterStep(
            iteration=len(self.evaluated),
            selected_configuration=tap,
            master_lower_bound=next_master.lower_bound,
            incumbent_upper_bound=float(incumbent_upper_bound),
            relative_gap=relative_gap,
            evaluated_configuration_count=len(self.evaluated),
        ))

    def exclude_certified_infeasible(self, tap_vector: Sequence[int]) -> None:
        tap = self.study.validate_tap_vector(tap_vector)
        if tap in self.excluded:
            raise ValueError("certified-infeasible point must be new")
        if tap in self.evaluated:
            raise ValueError("certified-infeasible point must be new")
        self.excluded.append(tap)

    def record(self) -> dict:
        return {
            "method": "FACTORIZED_ONE_HOT_MASTER_WITH_POINT_SUPPORT_CUTS",
            "global_floor": self.global_floor,
            "selector_binary_count": self.study.selector_layout.width,
            "cartesian_configuration_count_metadata": self.study.tap_vector_count,
            "cartesian_configurations_materialized": False,
            "cross_configuration_parametric_cuts": 0,
            "point_support_cut_count": len(self.cuts),
            "analytic_feasibility_cut_count": len(self.feasibility_cuts),
            "analytic_feasibility_cut_sources": [
                cut.source for cut in self.feasibility_cuts
            ],
            "certified_infeasible_no_good_count": len(self.excluded),
            "evaluated_configuration_count": len(self.evaluated),
            "evaluated_configurations": [list(value) for value in self.evaluated],
            "steps": [asdict(step) for step in self.steps],
            "strict_luo_status": "PARTIAL_DEVICE_SEMANTICS_NOT_PST",
            "integrated_kocuk_luo_status": "PARTIAL_NO_CROSS_CONFIGURATION_CGLP_OBBT",
        }


def build_jabr_analytic_feasibility_cuts(
    network: MatpowerCase,
    controls: JabrControlData,
    study: JabrSelectorStudy,
) -> tuple[MatpowerMasterFeasibilityCut, ...]:
    """Build global active-capacity and conservative reactive-capacity cuts."""
    if any(branch.r_pu < -1e-12 or branch.x_pu < -1e-12 for branch in network.branches):
        raise ValueError("capacity-cut proof requires nonnegative line r/x")
    if any(bus.gs_mw_at_1pu < -1e-12 for bus in network.buses):
        raise ValueError("active-capacity proof requires nonnegative bus conductance")
    active = [0.0] * study.selector_layout.width
    for generator_index, generator in enumerate(network.generators):
        on_index = study.selector_layout.block_slice(generator_index).start + 1
        active[on_index] = -float(generator.pmax_mw)
    active_cut = _feasibility_cut(
        active,
        float(network.total_load_mw),
        "jabr_active_generation_capacity_necessary",
        certificate_kind="analytic_active_power_balance",
    )

    reactive = [0.0] * study.selector_layout.width
    for generator_index, generator in enumerate(network.generators):
        on_index = study.selector_layout.block_slice(generator_index).start + 1
        reactive[on_index] = -float(generator.qmax_mvar)
    generator_count = len(network.generators)
    for bank_index, (bus_id, domain) in enumerate(zip(
        controls.capacitor_bus_ids,
        controls.capacitor_domains_mvar,
    )):
        bus = network.bus_by_id(bus_id)
        block = study.selector_layout.block_slice(generator_count + bank_index)
        for local_index, level in enumerate(domain):
            reactive[block.start + local_index] = -_maximum_shunt_injection(
                float(level),
                bus.vmin,
                bus.vmax,
            )
    capacitor_count = len(controls.capacitor_domains_mvar)
    for bank_index, (bus_id, domain) in enumerate(zip(
        controls.inductor_bus_ids,
        controls.inductor_domains_mvar,
    )):
        bus = network.bus_by_id(bus_id)
        block = study.selector_layout.block_slice(
            generator_count + capacitor_count + bank_index
        )
        for local_index, level in enumerate(domain):
            reactive[block.start + local_index] = -_maximum_shunt_injection(
                float(level),
                bus.vmin,
                bus.vmax,
            )
    native_shunt_max = sum(
        _maximum_shunt_injection(
            bus.bs_mvar_at_1pu,
            bus.vmin,
            bus.vmax,
        )
        for bus in network.buses
    )
    positions = {bus.bus_id: bus for bus in network.buses}
    line_charging_max = 0.0
    for branch in network.branches:
        if branch.status <= 0:
            continue
        from_bus = positions[branch.from_bus]
        to_bus = positions[branch.to_bus]
        if branch.b_pu >= 0.0:
            voltage_term = (
                from_bus.vmax**2 / branch.effective_ratio**2
                + to_bus.vmax**2
            )
        else:
            voltage_term = (
                from_bus.vmin**2 / branch.effective_ratio**2
                + to_bus.vmin**2
            )
        line_charging_max += (
            network.base_mva * branch.b_pu * voltage_term / 2.0
        )
    reactive_constant = (
        sum(bus.qd_mvar for bus in network.buses)
        - native_shunt_max
        - line_charging_max
    )
    reactive_cut = _feasibility_cut(
        reactive,
        reactive_constant,
        "jabr_reactive_capacity_shunt_charging_necessary",
        certificate_kind="analytic_reactive_power_balance_upper_envelope",
    )
    return active_cut, reactive_cut


def dispatch_cost_floor(network: MatpowerCase) -> float:
    """Safe network-free floor for nonnegative convex quadratic costs.

    The quadratic and on-state constant terms are nonnegative and may therefore
    be dropped.  Dispatching total demand against the remaining nonnegative
    linear marginal costs gives a valid (not generally exact) lower bound.
    """
    costs = network.generator_costs[:len(network.generators)]
    if any(cost.model != 2 or len(cost.coefficients) > 3 for cost in costs):
        raise ValueError("dispatch floor requires polynomial active-power costs")
    rows = []
    for generator, cost in zip(network.generators, costs):
        quadratic, linear, constant = (
            (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
        )
        if quadratic < -1e-12 or linear < -1e-12 or constant < -1e-12:
            raise ValueError(
                "frozen Jabr dispatch floor requires nonnegative convex costs"
            )
        rows.append((float(linear), float(generator.pmax_mw)))
    remaining = float(network.total_load_mw)
    floor = 0.0
    for marginal, capacity in sorted(rows):
        dispatch = min(remaining, max(0.0, capacity))
        floor += marginal * dispatch
        remaining -= dispatch
        if remaining <= 1e-12:
            return float(floor)
    raise ValueError("aggregate generation capacity does not cover total load")


def _maximum_shunt_injection(level: float, vmin: float, vmax: float) -> float:
    return float(level * (vmax**2 if level >= 0.0 else vmin**2))


def _feasibility_cut(
    coefficients: Sequence[float],
    constant: float,
    source: str,
    *,
    certificate_kind: str,
) -> MatpowerMasterFeasibilityCut:
    return MatpowerMasterFeasibilityCut(
        coefficients=tuple(float(value) for value in coefficients),
        constant=float(constant),
        source=source,
        selected_tap_vector=(),
        scenario_name="nesta_case14_ieee",
        primal_slack=0.0,
        dual_objective=0.0,
        dual_objective_gap=0.0,
        dual_relative_gap=0.0,
        anchor_margin=0.0,
        numerical_profile="exact_analytic",
        certificate_kind=certificate_kind,
    )


def point_support_cut(
    study: JabrSelectorStudy,
    tap_vector: Sequence[int],
    *,
    global_floor: float,
    point_lower_bound: float,
) -> MatpowerMasterCut:
    """Return a cut equal to the point bound at one pure selector and floor elsewhere."""
    tap = study.validate_tap_vector(tap_vector)
    floor = float(global_floor)
    point = float(point_lower_bound)
    if not math.isfinite(floor) or not math.isfinite(point) or point < floor:
        raise ValueError("point-support cut bounds must be finite and ordered")
    selected_indices = frozenset(study.selector_layout.selected_indices(tap))
    delta = point - floor
    block_count = len(study.selector_layout.block_sizes)
    coefficients = tuple(
        delta if index in selected_indices else 0.0
        for index in range(study.selector_layout.width)
    )
    constant = floor - delta * (block_count - 1)
    return MatpowerMasterCut(
        coefficients=coefficients,
        constant=constant,
        source="jabr_nonpst_point_support_only",
        selected_tap_vector=tap,
        scenario_names=("nesta_case14_ieee",),
        probabilities=(1.0,),
        cglp_certificate_count=0,
        max_cglp_certificate_residual=0.0,
        raw_dual_row_count=0,
        missing_dual_row_count=0,
    )
