"""Model builder: assembles optimization model data from a power system case.

Produces a :class:`ModelData` object containing the admittance matrix,
variable mapper, constraint indexer, variable bounds, and a flat-start
initial point for the extended conic quadratic OPF formulation.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix

from src.power_system_model import PowerSystemCase
from src.utils.admittance import build_ybus
from src.utils.constraint_indexer import ConstraintIndexer
from src.utils.variable_mapper import VariableMapper


@dataclass
class ModelData:
    """All data required to formulate NLP / master problems.

    Attributes
    ----------
    case : PowerSystemCase
        Original case reference.
    vmap : VariableMapper
        Variable index layout.
    cidx : ConstraintIndexer
        Constraint count / offset layout.
    Ybus : csr_matrix
        Complex bus admittance matrix (N×N).
    G_bus : np.ndarray
        Real part of Y_bus as dense array.
    B_bus : np.ndarray
        Imaginary part of Y_bus as dense array.
    x_lb : np.ndarray
        Lower bounds for continuous variables x  (num_x,).
    x_ub : np.ndarray
        Upper bounds for continuous variables x  (num_x,).
    x0 : np.ndarray
        Flat-start initial point for x  (num_x,).
    y0 : np.ndarray
        Initial point for discrete variables y  (num_y,).
    bus_gen_map : dict[int, list[int]]
        bus_idx → list of generator indices connected to that bus.
    bus_cap_map : dict[int, list[int]]
        bus_idx → list of capacitor bank indices.
    bus_ind_map : dict[int, list[int]]
        bus_idx → list of inductor bank indices.
    perspective_points : int
        Number of sampled points used for the static perspective cuts
        defining c_i in the canonical paper formulation.
    """

    case: PowerSystemCase
    vmap: VariableMapper
    cidx: ConstraintIndexer
    Ybus: csr_matrix
    G_bus: np.ndarray
    B_bus: np.ndarray
    x_lb: np.ndarray
    x_ub: np.ndarray
    x0: np.ndarray
    y0: np.ndarray
    bus_gen_map: dict[int, list[int]]
    bus_cap_map: dict[int, list[int]]
    bus_ind_map: dict[int, list[int]]
    perspective_points: int = 5


class ModelBuilder:
    """Builds a :class:`ModelData` from a :class:`PowerSystemCase`."""

    def __init__(self, case: PowerSystemCase, perspective_points: int = 5) -> None:
        self.case = case
        self.perspective_points = perspective_points

    def build(self) -> ModelData:
        case = self.case
        vmap = VariableMapper.from_case(case)
        cidx = ConstraintIndexer.from_case(
            case, perspective_points=self.perspective_points
        )
        Ybus = build_ybus(case)
        Ybus_dense = Ybus.toarray()
        G_bus = Ybus_dense.real.copy()
        B_bus = Ybus_dense.imag.copy()

        x_lb, x_ub = self._build_bounds(case, vmap)
        x0 = self._build_initial_point(case, vmap)
        # Clip initial point to feasible region (MATPOWER Vm can exceed Vmax)
        x0 = np.clip(x0, x_lb, x_ub)
        y0 = self._build_initial_binary_point(case, vmap)

        bus_gen_map = self._build_bus_device_map(
            [g.bus_idx for g in case.generators]
        )
        bus_cap_map = self._build_bus_device_map(
            [c.bus_idx for c in case.capacitors]
        )
        bus_ind_map = self._build_bus_device_map(
            [ind.bus_idx for ind in case.inductors]
        )

        return ModelData(
            case=case,
            vmap=vmap,
            cidx=cidx,
            Ybus=Ybus,
            G_bus=G_bus,
            B_bus=B_bus,
            x_lb=x_lb,
            x_ub=x_ub,
            x0=x0,
            y0=y0,
            bus_gen_map=bus_gen_map,
            bus_cap_map=bus_cap_map,
            bus_ind_map=bus_ind_map,
            perspective_points=self.perspective_points,
        )

    # ------------------------------------------------------------------ #

    @staticmethod
    def _build_bounds(
        case: PowerSystemCase, vmap: VariableMapper
    ) -> tuple[np.ndarray, np.ndarray]:
        """Create lower / upper bound arrays for continuous variables."""
        INF = 1e20
        lb = np.full(vmap.num_x, -INF)
        ub = np.full(vmap.num_x, INF)

        sqrt2 = np.sqrt(2.0)

        # u_i bounds:  u_min = Vmin^2 / sqrt(2),  u_max = Vmax^2 / sqrt(2)
        for bus in case.buses:
            idx = vmap.u_idx(bus.idx)
            lb[idx] = bus.Vmin ** 2 / sqrt2
            ub[idx] = bus.Vmax ** 2 / sqrt2

        # R_ij >= 0  (eq 16)
        for br in case.branches:
            lb[vmap.R_idx(br.idx)] = 0.0
            # Upper bound: R_ij <= u_i_max * u_j_max (loose)
            # We use a generous upper bound
            ub[vmap.R_idx(br.idx)] = INF

        # T_ij: free (both signs)
        # theta_i: free (or bounded by angle spread, but loose for now)
        for bus in case.buses:
            lb[vmap.theta_idx(bus.idx)] = -np.pi
            ub[vmap.theta_idx(bus.idx)] = np.pi

        # P_Gi, Q_Gi bounds
        for gen in case.generators:
            lb[vmap.Pg_idx(gen.idx)] = 0.0  # non-negative always
            ub[vmap.Pg_idx(gen.idx)] = gen.Pmax / case.base_mva
            lb[vmap.Qg_idx(gen.idx)] = gen.Qmin / case.base_mva
            ub[vmap.Qg_idx(gen.idx)] = gen.Qmax / case.base_mva

        # P_i, Q_i (nodal injections): free
        for bus in case.buses:
            lb[vmap.Pi_idx(bus.idx)] = -INF
            ub[vmap.Pi_idx(bus.idx)] = INF
            lb[vmap.Qi_idx(bus.idx)] = -INF
            ub[vmap.Qi_idx(bus.idx)] = INF

        # Q_Ci, Q_Li
        for cap in case.capacitors:
            lb[vmap.Qc_idx(cap.idx)] = 0.0
            ub[vmap.Qc_idx(cap.idx)] = INF
        for ind in case.inductors:
            lb[vmap.Ql_idx(ind.idx)] = -INF
            ub[vmap.Ql_idx(ind.idx)] = 0.0

        # c_i (cost upper bound): >= 0
        for gen in case.generators:
            lb[vmap.ci_idx(gen.idx)] = 0.0
            ub[vmap.ci_idx(gen.idx)] = INF

        return lb, ub

    @staticmethod
    def _build_initial_point(
        case: PowerSystemCase, vmap: VariableMapper
    ) -> np.ndarray:
        """Flat-start initial point for the NLP solver.

        Uses MATPOWER voltage solution as initial guess for u, R, T, theta.
        """
        x0 = np.zeros(vmap.num_x)
        sqrt2 = np.sqrt(2.0)

        # u_i = Vm^2 / sqrt(2)
        for bus in case.buses:
            x0[vmap.u_idx(bus.idx)] = bus.Vm ** 2 / sqrt2

        # theta_i = Va in radians
        for bus in case.buses:
            x0[vmap.theta_idx(bus.idx)] = np.deg2rad(bus.Va)

        # R_ij + j T_ij = V_i * conj(V_j) / tau_ij
        # where tau_ij is the off-nominal transformer tap (1 for lines).
        for br in case.branches:
            Vi = case.buses[br.from_bus].Vm
            Vj = case.buses[br.to_bus].Vm
            ti = np.deg2rad(case.buses[br.from_bus].Va)
            tj = np.deg2rad(case.buses[br.to_bus].Va)
            tap = br.tap if br.tap != 0.0 else 1.0
            shift = np.deg2rad(br.shift)
            magnitude = Vi * Vj / tap
            angle = ti - tj - shift
            x0[vmap.R_idx(br.idx)] = magnitude * np.cos(angle)
            x0[vmap.T_idx(br.idx)] = magnitude * np.sin(angle)

        # P_Gi = initial dispatch (in p.u.)
        for gen in case.generators:
            x0[vmap.Pg_idx(gen.idx)] = gen.Pg / case.base_mva
            x0[vmap.Qg_idx(gen.idx)] = gen.Qg / case.base_mva

        # P_i, Q_i: compute from generation - demand
        bus_Pg = np.zeros(vmap.N)
        bus_Qg = np.zeros(vmap.N)
        for gen in case.generators:
            bus_Pg[gen.bus_idx] += gen.Pg / case.base_mva
            bus_Qg[gen.bus_idx] += gen.Qg / case.base_mva
        for bus in case.buses:
            Pd_pu = bus.Pd / case.base_mva
            Qd_pu = bus.Qd / case.base_mva
            x0[vmap.Pi_idx(bus.idx)] = bus_Pg[bus.idx] - Pd_pu
            x0[vmap.Qi_idx(bus.idx)] = bus_Qg[bus.idx] - Qd_pu

        # c_i is in native cost units and must use MW dispatch, not p.u.
        for gen in case.generators:
            x0[vmap.ci_idx(gen.idx)] = (
                gen.c0 + gen.c1 * gen.Pg + gen.c2 * gen.Pg ** 2
            )

        return x0

    @staticmethod
    def _build_initial_binary_point(
        case: PowerSystemCase, vmap: VariableMapper
    ) -> np.ndarray:
        """Initial y point satisfying generator and switched-shunt sums.

        Generators start online. For switched shunts, beta/gamma use the
        paper convention where exactly one level indicator is zero; the zero
        indicator identifies the selected level. We start each shunt in its
        off level to satisfy the SOS-style equalities.
        """
        y0 = np.ones(vmap.num_y)

        beta_start = 0
        for cap in case.capacitors:
            # Capacitor off state is levels[0] = 0.
            y0[vmap.beta_offset + beta_start] = 0.0
            beta_start += cap.num_levels

        gamma_start = 0
        for ind in case.inductors:
            # Inductor off state is levels[-1] = 0.
            off_k = ind.num_levels - 1
            y0[vmap.gamma_offset + gamma_start + off_k] = 0.0
            gamma_start += ind.num_levels

        return y0

    @staticmethod
    def _build_bus_device_map(bus_indices: list[int]) -> dict[int, list[int]]:
        """Map bus index to list of device indices connected to it."""
        m: dict[int, list[int]] = {}
        for dev_idx, bus_idx in enumerate(bus_indices):
            m.setdefault(bus_idx, []).append(dev_idx)
        return m
