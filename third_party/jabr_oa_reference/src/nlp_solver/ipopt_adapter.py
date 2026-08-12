"""IPOPT adapter for AC-OPF NLP problems.

Implements the full extended conic quadratic OPF formulation using cyipopt,
supporting both NLP relaxation (Step 1) and fixed-integer subproblems (Step 4).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from src.config import OAConfig
from src.nlp_solver.base import NLPResult, NLPSolver
from src.power_system_model import PowerSystemCase

if TYPE_CHECKING:
    from src.model_builder import ModelData

# Small constant to protect atan2 from division by zero
_EPS = 1e-12


class IPOPTAdapter(NLPSolver):
    """NLP solver using IPOPT via cyipopt."""

    def __init__(self, config: OAConfig | None = None) -> None:
        self.config = config or OAConfig()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def solve_relaxation(
        self, case: PowerSystemCase, model: "ModelData"
    ) -> NLPResult:
        """Solve NLP with binary variables relaxed to [0,1]."""
        return self._solve(case, model, y_fixed=None)

    def solve_subproblem(
        self, case: PowerSystemCase, model: "ModelData", y_fixed: np.ndarray
    ) -> NLPResult:
        """Solve NLP with discrete variables fixed."""
        return self._solve(case, model, y_fixed=y_fixed)

    # ------------------------------------------------------------------ #
    # Core solver
    # ------------------------------------------------------------------ #

    def _solve(
        self,
        case: PowerSystemCase,
        model: "ModelData",
        y_fixed: np.ndarray | None,
    ) -> NLPResult:
        vmap = model.vmap
        N, E, G = vmap.N, vmap.E, vmap.G
        base = case.base_mva
        try:
            import cyipopt
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "cyipopt is required to solve NLP relaxation/subproblems. "
                "Install IPOPT and cyipopt before running OA end-to-end."
            ) from exc

        # ---- Decision variable: z = [x (num_x) ; y (num_y)] ----
        n_z = vmap.num_x + vmap.num_y

        # Variable bounds
        z_lb = np.concatenate([model.x_lb, np.zeros(vmap.num_y)])
        z_ub = np.concatenate([model.x_ub, np.ones(vmap.num_y)])

        if y_fixed is not None:
            # Fix discrete variables
            offset = vmap.num_x
            z_lb[offset:] = y_fixed
            z_ub[offset:] = y_fixed

        # Initial point
        z0 = np.concatenate([model.x0, model.y0.copy()])
        if y_fixed is not None:
            z0[vmap.num_x:] = y_fixed
        # Clip to bounds
        z0 = np.clip(z0, z_lb, z_ub)

        # ---- Build problem data (computes constraint layout) ----
        prob_data = _ProblemData(
            case,
            model,
            vmap.num_x,
            perspective_points=getattr(
                model, "perspective_points", self.config.perspective_points
            ),
        )
        m = prob_data.m

        # ---- Constraint bounds ----
        cl = np.zeros(m)
        cu = np.zeros(m)
        # PB_P, PB_Q, QC, AC: equality (cl=0, cu=0) — already set
        # GenP_lb, GenP_ub, GenQ_lb, GenQ_ub: cl=0, cu=+inf
        cu[prob_data.gp_lb_off:prob_data.gq_ub_off + G] = 1e20
        # Perspective cuts: c_i - tangent(Pg_i, alpha_i) >= 0
        perspective_end = (
            prob_data.perspective_off
            + G * prob_data.perspective_points
        )
        cu[prob_data.perspective_off:perspective_end] = 1e20
        # Flow limits: double-sided [-P_max, P_max]
        for idx, br in enumerate(prob_data.rated_branches):
            P_max_pu = br.rate_a / base
            cl[prob_data.flow_from_off + idx] = -P_max_pu
            cu[prob_data.flow_from_off + idx] = P_max_pu
            cl[prob_data.flow_to_off + idx] = -P_max_pu
            cu[prob_data.flow_to_off + idx] = P_max_pu
        # CapSOS1, IndSOS1: equality (cl=0, cu=0) — already set
        # Cap/Ind switching bounds: cl=0, cu=+inf
        sw_start = prob_data.cap_sw_lb_off
        sw_end = prob_data.ind_sw_ub_off + prob_data.total_gamma
        if sw_end > sw_start:
            cu[sw_start:sw_end] = 1e20

        # ---- Jacobian sparsity ----
        jac_rows, jac_cols = _build_jacobian_structure(prob_data)

        # ---- Hessian sparsity ----
        hess_rows, hess_cols = _build_hessian_structure(prob_data)

        # ---- Create IPOPT problem ----
        nlp = cyipopt.Problem(
            n=n_z,
            m=m,
            problem_obj=_Callbacks(
                prob_data,
                jac_rows,
                jac_cols,
                hess_rows,
                hess_cols,
                exact_quadratic_objective=y_fixed is not None,
            ),
            lb=z_lb,
            ub=z_ub,
            cl=cl,
            cu=cu,
        )

        # IPOPT options
        tol = self.config.ipopt_tol
        nlp.add_option("tol", tol)
        nlp.add_option("max_iter", 3000)
        nlp.add_option("print_level", 5 if self.config.verbose else 0)
        nlp.add_option("sb", "yes")  # suppress banner
        nlp.add_option("mu_strategy", "adaptive")
        nlp.add_option("warm_start_init_point", "yes")

        # Solve
        z_sol, info = nlp.solve(z0)

        # Parse status
        status_code = info["status"]
        if status_code in (0, 1):  # Solve_Succeeded or Solved_To_Acceptable_Level
            status = "optimal"
        elif status_code == 2:  # Infeasible_Problem_Detected
            status = "infeasible"
        elif status_code == -1:  # Maximum_Iterations_Exceeded
            status = "max_iter"
        else:
            status = "error"

        x_sol = z_sol[:vmap.num_x]
        y_sol = z_sol[vmap.num_x:]
        obj_val = info["obj_val"]

        # Extract multipliers
        mult_g = info["mult_g"]
        mult_qc = mult_g[prob_data.qc_off:prob_data.qc_off + E]
        mult_ac = mult_g[prob_data.ac_off:prob_data.ac_off + E]
        # LC multipliers occupy the leading block in the canonical layout:
        # [LC_eq, LC_ineq, QC, AC]
        mult_lc = mult_g[:prob_data.qc_off]

        return NLPResult(
            status=status,
            x=x_sol,
            y=y_sol,
            obj_value=obj_val,
            multipliers_qc=mult_qc,
            multipliers_ac=mult_ac,
            multipliers_lc=mult_lc,
        )


# ====================================================================== #
# Internal helper structures
# ====================================================================== #

class _ProblemData:
    """Pre-computed data shared across all IPOPT callbacks."""

    def __init__(
        self,
        case: PowerSystemCase,
        model: "ModelData",
        num_x: int,
        perspective_points: int = 5,
    ) -> None:
        vmap = model.vmap
        self.case = case
        self.model = model
        self.vmap = vmap
        self.num_x = num_x
        self.N = vmap.N
        self.E = vmap.E
        self.G = vmap.G
        self.base = case.base_mva
        self.perspective_points = perspective_points

        # Pre-extract G_bus and B_bus rows for fast access
        self.G_bus = model.G_bus  # (N, N)
        self.B_bus = model.B_bus  # (N, N)

        # Branch connectivity
        self.br_from = np.array([br.from_bus for br in case.branches])
        self.br_to = np.array([br.to_bus for br in case.branches])

        # Bus-branch incidence with orientation:
        #   +1 means the bus is the branch from-side, -1 means to-side.
        self.bus_incident: list[list[tuple[int, int]]] = [[] for _ in range(self.N)]
        for br in case.branches:
            self.bus_incident[br.from_bus].append((br.idx, 1))
            self.bus_incident[br.to_bus].append((br.idx, -1))

        # Branch electrical data.
        self.branch_g = np.zeros(self.E)
        self.branch_b = np.zeros(self.E)
        self.branch_tap_sq = np.ones(self.E)
        self.branch_shift = np.zeros(self.E)
        for br in case.branches:
            y_series = 1.0 / complex(br.r, br.x)
            self.branch_g[br.idx] = y_series.real
            self.branch_b[br.idx] = y_series.imag
            tap = br.tap if br.tap != 0.0 else 1.0
            self.branch_tap_sq[br.idx] = tap * tap
            self.branch_shift[br.idx] = np.deg2rad(br.shift)

        # Generator data (p.u. values)
        self.gen_bus = np.array([g.bus_idx for g in case.generators])
        self.gen_Pmin = np.array([g.Pmin / self.base for g in case.generators])
        self.gen_Pmax = np.array([g.Pmax / self.base for g in case.generators])
        self.gen_Qmin = np.array([g.Qmin / self.base for g in case.generators])
        self.gen_Qmax = np.array([g.Qmax / self.base for g in case.generators])
        self.gen_c0 = np.array([g.c0 for g in case.generators])
        self.gen_c1 = np.array([g.c1 for g in case.generators])
        self.gen_c2 = np.array([g.c2 for g in case.generators])

        # Perspective cut data for (36)-(37). These static LC inequalities
        # define the canonical cost variables c_i used by both the NLP
        # relaxation/subproblems and the master problems. Keeping them here
        # prevents the NLP from optimizing a different objective model than
        # Gurobi, which would contaminate the reported OAG.
        self.perspective_p_points: list[list[float]] = []
        self.perspective_slopes: list[list[float]] = []
        self.perspective_intercepts: list[list[float]] = []
        for gen in case.generators:
            if perspective_points <= 1:
                p_points = [0.5 * (gen.Pmin + gen.Pmax)]
            else:
                p_points = [
                    gen.Pmin
                    + k * (gen.Pmax - gen.Pmin) / (perspective_points - 1)
                    for k in range(perspective_points)
                ]
            self.perspective_p_points.append(p_points)
            self.perspective_slopes.append([
                (2.0 * gen.c2 * Pk + gen.c1) * self.base
                for Pk in p_points
            ])
            self.perspective_intercepts.append([
                gen.c0 - gen.c2 * Pk * Pk
                for Pk in p_points
            ])

        # Bus demand (p.u.)
        self.bus_Pd = np.array([b.Pd / self.base for b in case.buses])
        self.bus_Qd = np.array([b.Qd / self.base for b in case.buses])

        # Bus-generator mapping
        self.bus_gen_map = model.bus_gen_map
        self.bus_cap_map = model.bus_cap_map
        self.bus_ind_map = model.bus_ind_map

        # Rated branches for flow limits (eq.17-18)
        self.rated_branches = [br for br in case.branches if br.rate_a > 0]
        self.num_rated = len(self.rated_branches)

        # Capacitor/inductor counts
        self.C = len(case.capacitors)
        self.L_count = len(case.inductors)

        # Capacitor switching data (eq.22-24)
        sqrt2 = np.sqrt(2.0)
        self.cap_levels_pu: list[list[float]] = []
        self.cap_bus_idx: list[int] = []
        self.cap_u_max: list[float] = []
        self.cap_beta_start: list[int] = []
        self.cap_num_levels: list[int] = []
        beta_start = 0
        for cap in case.capacitors:
            self.cap_levels_pu.append([lvl / self.base for lvl in cap.levels])
            self.cap_bus_idx.append(cap.bus_idx)
            bus = case.buses[cap.bus_idx]
            self.cap_u_max.append(bus.Vmax ** 2 / sqrt2)
            self.cap_beta_start.append(beta_start)
            self.cap_num_levels.append(cap.num_levels)
            beta_start += cap.num_levels
        self.total_beta = beta_start

        # Inductor switching data (eq.25-27)
        self.ind_levels_pu: list[list[float]] = []
        self.ind_bus_idx: list[int] = []
        self.ind_u_max: list[float] = []
        self.ind_gamma_start: list[int] = []
        self.ind_num_levels: list[int] = []
        gamma_start = 0
        for ind in case.inductors:
            self.ind_levels_pu.append([lvl / self.base for lvl in ind.levels])
            self.ind_bus_idx.append(ind.bus_idx)
            bus = case.buses[ind.bus_idx]
            self.ind_u_max.append(bus.Vmax ** 2 / sqrt2)
            self.ind_gamma_start.append(gamma_start)
            self.ind_num_levels.append(ind.num_levels)
            gamma_start += ind.num_levels
        self.total_gamma = gamma_start

        # ---- Constraint offsets in canonical order: [LC_eq, LC_ineq, QC, AC] ----
        self.pbp_off = 0
        self.pbq_off = self.N
        self.pinj_off = self.pbq_off + self.N
        self.qinj_off = self.pinj_off + self.N
        self.cap_sos1_off = self.qinj_off + self.N
        self.ind_sos1_off = self.cap_sos1_off + self.C
        lc_eq_end = self.ind_sos1_off + self.L_count

        self.flow_from_off = lc_eq_end
        self.flow_to_off = self.flow_from_off + self.num_rated
        self.gp_lb_off = self.flow_to_off + self.num_rated
        self.gp_ub_off = self.gp_lb_off + self.G
        self.gq_lb_off = self.gp_ub_off + self.G
        self.gq_ub_off = self.gq_lb_off + self.G
        self.perspective_off = self.gq_ub_off + self.G
        self.cap_sw_lb_off = self.perspective_off + self.G * self.perspective_points
        self.cap_sw_ub_off = self.cap_sw_lb_off + self.total_beta
        self.ind_sw_lb_off = self.cap_sw_ub_off + self.total_beta
        self.ind_sw_ub_off = self.ind_sw_lb_off + self.total_gamma
        lc_ineq_end = self.ind_sw_ub_off + self.total_gamma

        self.qc_off = lc_ineq_end
        self.ac_off = self.qc_off + self.E
        self.m = self.ac_off + self.E

        # y variable offset in z
        self.y_off = num_x


# ====================================================================== #
# IPOPT Callbacks
# ====================================================================== #

class _Callbacks:
    """IPOPT callback object implementing objective, gradient,
    constraints, Jacobian, and Hessian."""

    def __init__(
        self,
        pd: _ProblemData,
        jac_rows: np.ndarray,
        jac_cols: np.ndarray,
        hess_rows: np.ndarray,
        hess_cols: np.ndarray,
        *,
        exact_quadratic_objective: bool,
    ) -> None:
        self.pd = pd
        self._jac_rows = jac_rows
        self._jac_cols = jac_cols
        self._hess_rows = hess_rows
        self._hess_cols = hess_cols
        self._exact_quadratic_objective = exact_quadratic_objective

    # ---- Objective -------------------------------------------------- #

    def objective(self, z: np.ndarray) -> float:
        pd = self.pd
        vm = pd.vmap
        if self._exact_quadratic_objective:
            return float(sum(
                pd.gen_c0[g] * z[pd.y_off + vm.alpha_idx(g)]
                + pd.gen_c1[g] * pd.base * z[vm.Pg_idx(g)]
                + pd.gen_c2[g] * (pd.base * z[vm.Pg_idx(g)]) ** 2
                for g in range(pd.G)
            ))
        # Paper problem (39) minimizes c^T x. The nonlinear generation cost is
        # represented by perspective cuts (36)-(37), so the NLP must optimize
        # the same c_i variables as the master problem rather than a separate
        # quadratic expression.
        return float(sum(z[vm.ci_idx(g)] for g in range(pd.G)))

    def gradient(self, z: np.ndarray) -> np.ndarray:
        pd = self.pd
        vm = pd.vmap
        n = len(z)
        grad = np.zeros(n)
        if self._exact_quadratic_objective:
            for g in range(pd.G):
                pg = z[vm.Pg_idx(g)]
                grad[vm.Pg_idx(g)] = (
                    pd.gen_c1[g] * pd.base
                    + 2.0 * pd.gen_c2[g] * pd.base ** 2 * pg
                )
                grad[pd.y_off + vm.alpha_idx(g)] = pd.gen_c0[g]
        else:
            for g in range(pd.G):
                grad[vm.ci_idx(g)] = 1.0
        return grad

    # ---- Constraints ------------------------------------------------ #

    def constraints(self, z: np.ndarray) -> np.ndarray:
        pd = self.pd
        vm = pd.vmap
        c = np.zeros(pd.m)

        _eval_power_balance_p(z, pd, vm, c)
        _eval_power_balance_q(z, pd, vm, c)
        _eval_network_injection_p(z, pd, vm, c)
        _eval_network_injection_q(z, pd, vm, c)
        _eval_qc(z, pd, vm, c)
        _eval_ac(z, pd, vm, c)
        _eval_gen_bounds(z, pd, vm, c)
        _eval_flow_limits(z, pd, vm, c)
        _eval_perspective_cuts(z, pd, vm, c)
        _eval_shunt_constraints(z, pd, vm, c)

        return c

    # ---- Jacobian --------------------------------------------------- #

    def jacobianstructure(self):
        return (self._jac_rows, self._jac_cols)

    def jacobian(self, z: np.ndarray) -> np.ndarray:
        pd = self.pd
        vm = pd.vmap
        vals = _eval_jacobian_values(z, pd, vm, self._jac_rows, self._jac_cols)
        return vals

    # ---- Hessian ---------------------------------------------------- #

    def hessianstructure(self):
        return (self._hess_rows, self._hess_cols)

    def hessian(self, z: np.ndarray, lagrange: np.ndarray, obj_factor: float) -> np.ndarray:
        return _eval_hessian_values(
            z,
            self.pd,
            self.pd.vmap,
            lagrange,
            obj_factor,
            self._hess_rows,
            self._hess_cols,
            exact_quadratic_objective=self._exact_quadratic_objective,
        )


# ====================================================================== #
# Constraint evaluation functions
# ====================================================================== #

def _eval_power_balance_p(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate real power injection balance (4)."""
    for i in range(pd.N):
        gen_sum = 0.0
        if i in pd.bus_gen_map:
            for g in pd.bus_gen_map[i]:
                gen_sum += z[vm.Pg_idx(g)]

        c[pd.pbp_off + i] = gen_sum - pd.bus_Pd[i] - z[vm.Pi_idx(i)]


def _eval_power_balance_q(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate reactive power injection balance (5)."""
    for i in range(pd.N):
        gen_sum = 0.0
        if i in pd.bus_gen_map:
            for g in pd.bus_gen_map[i]:
                gen_sum += z[vm.Qg_idx(g)]

        # Capacitor injections (eq.5: +Q_Ci)
        cap_sum = 0.0
        if i in pd.bus_cap_map:
            for cap_idx in pd.bus_cap_map[i]:
                cap_sum += z[vm.Qc_idx(cap_idx)]

        # Inductor injections (eq.5: +Q_Li)
        ind_sum = 0.0
        if i in pd.bus_ind_map:
            for ind_idx in pd.bus_ind_map[i]:
                ind_sum += z[vm.Ql_idx(ind_idx)]

        c[pd.pbq_off + i] = (
            gen_sum + cap_sum + ind_sum - pd.bus_Qd[i] - z[vm.Qi_idx(i)]
        )


def _eval_network_injection_p(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate real network injection definition (12)."""
    sqrt2 = np.sqrt(2.0)
    for i in range(pd.N):
        # R_ij + jT_ij stores V_i * conj(V_j) / tau_ij, so transformer taps and
        # phase shifts are already absorbed into the lifted branch variables.
        net = sqrt2 * pd.G_bus[i, i] * z[vm.u_idx(i)]
        for br_idx, orientation in pd.bus_incident[i]:
            R = z[vm.R_idx(br_idx)]
            T = z[vm.T_idx(br_idx)]
            net += -pd.branch_g[br_idx] * R - orientation * pd.branch_b[br_idx] * T

        c[pd.pinj_off + i] = z[vm.Pi_idx(i)] - net


def _eval_network_injection_q(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate reactive network injection definition (13)."""
    sqrt2 = np.sqrt(2.0)
    for i in range(pd.N):
        net = -sqrt2 * pd.B_bus[i, i] * z[vm.u_idx(i)]
        for br_idx, orientation in pd.bus_incident[i]:
            R = z[vm.R_idx(br_idx)]
            T = z[vm.T_idx(br_idx)]
            net += pd.branch_b[br_idx] * R - orientation * pd.branch_g[br_idx] * T

        c[pd.qinj_off + i] = z[vm.Qi_idx(i)] - net


def _eval_qc(z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray) -> None:
    """Evaluate QC constraints (14): 2*u_i*u_j/|tau_ij|^2 - R_ij^2 - T_ij^2 = 0."""
    for e in range(pd.E):
        i = pd.br_from[e]
        j = pd.br_to[e]
        ui = z[vm.u_idx(i)]
        uj = z[vm.u_idx(j)]
        R = z[vm.R_idx(e)]
        T = z[vm.T_idx(e)]
        c[pd.qc_off + e] = 2.0 * ui * uj / pd.branch_tap_sq[e] - R * R - T * T


def _eval_ac(z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray) -> None:
    """Evaluate AC constraints (15) with transformer phase shifts."""
    for e in range(pd.E):
        i = pd.br_from[e]
        j = pd.br_to[e]
        ti = z[vm.theta_idx(i)]
        tj = z[vm.theta_idx(j)]
        R = z[vm.R_idx(e)]
        T = z[vm.T_idx(e)]
        c[pd.ac_off + e] = -ti + tj + pd.branch_shift[e] + np.arctan2(T, R)


def _eval_gen_bounds(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate generator P/Q bound constraints (19)-(20).

    GenP_lb: Pg - Pmin*alpha >= 0
    GenP_ub: Pmax*alpha - Pg >= 0
    GenQ_lb: Qg - Qmin*alpha >= 0
    GenQ_ub: Qmax*alpha - Qg >= 0
    """
    for g in range(pd.G):
        Pg = z[vm.Pg_idx(g)]
        Qg = z[vm.Qg_idx(g)]
        alpha = z[pd.y_off + vm.alpha_idx(g)]

        c[pd.gp_lb_off + g] = Pg - pd.gen_Pmin[g] * alpha
        c[pd.gp_ub_off + g] = pd.gen_Pmax[g] * alpha - Pg
        c[pd.gq_lb_off + g] = Qg - pd.gen_Qmin[g] * alpha
        c[pd.gq_ub_off + g] = pd.gen_Qmax[g] * alpha - Qg


def _eval_flow_limits(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate branch flow limit constraints (17)-(18)."""
    sqrt2 = np.sqrt(2.0)
    for idx, br in enumerate(pd.rated_branches):
        e = br.idx
        i_bus = br.from_bus
        j_bus = br.to_bus
        g_e = pd.branch_g[e]
        b_e = pd.branch_b[e]
        tap_sq = pd.branch_tap_sq[e]
        ui = z[vm.u_idx(i_bus)]
        uj = z[vm.u_idx(j_bus)]
        R = z[vm.R_idx(e)]
        T = z[vm.T_idx(e)]
        # From-side: sqrt(2)*g*u_i/|tau|^2 - g*R - b*T
        c[pd.flow_from_off + idx] = sqrt2 * g_e * ui / tap_sq - g_e * R - b_e * T
        # To-side: sqrt(2)*g*u_j - g*R + b*T
        c[pd.flow_to_off + idx] = sqrt2 * g_e * uj - g_e * R + b_e * T


def _eval_perspective_cuts(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate perspective cut inequalities (36)-(37).

    The cut values are written as ``c_i - tangent(Pg_i, alpha_i) >= 0``.
    ``Pg_i`` is stored in p.u.; the slopes precomputed in ``_ProblemData``
    already include ``baseMVA`` so that the tangent is in native cost units.
    """
    for g in range(pd.G):
        Pg = z[vm.Pg_idx(g)]
        ci = z[vm.ci_idx(g)]
        alpha = z[pd.y_off + vm.alpha_idx(g)]
        for k in range(pd.perspective_points):
            row = pd.perspective_off + g * pd.perspective_points + k
            c[row] = (
                ci
                - pd.perspective_slopes[g][k] * Pg
                - pd.perspective_intercepts[g][k] * alpha
            )


def _eval_shunt_constraints(
    z: np.ndarray, pd: _ProblemData, vm, c: np.ndarray
) -> None:
    """Evaluate capacitor/inductor switching and SOS-1 constraints (22)-(27)."""
    sqrt2 = np.sqrt(2.0)

    # ---- Capacitor switching (eq.22-24) ----
    for j in range(pd.C):
        bus_idx = pd.cap_bus_idx[j]
        levels = pd.cap_levels_pu[j]
        m_j = pd.cap_num_levels[j]
        u_max = pd.cap_u_max[j]
        beta_start = pd.cap_beta_start[j]

        Qc = z[vm.Qc_idx(j)]
        u_i = z[vm.u_idx(bus_idx)]

        # SOS-1 (eq.24): sum(beta^(k)) - (m-1) = 0
        sos_val = 0.0
        for k in range(m_j):
            beta_k = z[pd.y_off + vm.beta_offset + beta_start + k]
            sos_val += beta_k
        c[pd.cap_sos1_off + j] = sos_val - (m_j - 1)

        # Switching constraints (eq.22) for each level k
        for k in range(m_j):
            beta_k = z[pd.y_off + vm.beta_offset + beta_start + k]
            Q_k = levels[k]
            # Lower bound: Qc - sqrt2*Q_k*u_i - beta_k*sqrt2*(Q_1 - Q_k)*u_max >= 0
            c[pd.cap_sw_lb_off + beta_start + k] = (
                Qc - sqrt2 * Q_k * u_i
                - beta_k * sqrt2 * (levels[0] - Q_k) * u_max
            )
            # Upper bound: -Qc + sqrt2*Q_k*u_i + beta_k*sqrt2*(Q_m - Q_k)*u_max >= 0
            c[pd.cap_sw_ub_off + beta_start + k] = (
                -Qc + sqrt2 * Q_k * u_i
                + beta_k * sqrt2 * (levels[-1] - Q_k) * u_max
            )

    # ---- Inductor switching (eq.25-27) ----
    for j in range(pd.L_count):
        bus_idx = pd.ind_bus_idx[j]
        levels = pd.ind_levels_pu[j]
        n_j = pd.ind_num_levels[j]
        u_max = pd.ind_u_max[j]
        gamma_start = pd.ind_gamma_start[j]

        Ql = z[vm.Ql_idx(j)]
        u_i = z[vm.u_idx(bus_idx)]

        # SOS-1 (eq.27): sum(gamma^(k)) - (n-1) = 0
        sos_val = 0.0
        for k in range(n_j):
            gamma_k = z[pd.y_off + vm.gamma_offset + gamma_start + k]
            sos_val += gamma_k
        c[pd.ind_sos1_off + j] = sos_val - (n_j - 1)

        # Switching constraints (eq.25) for each level k
        for k in range(n_j):
            gamma_k = z[pd.y_off + vm.gamma_offset + gamma_start + k]
            Q_k = levels[k]
            # Lower bound: Ql - sqrt2*Q_k*u_i - gamma_k*sqrt2*(Q_1 - Q_k)*u_max >= 0
            c[pd.ind_sw_lb_off + gamma_start + k] = (
                Ql - sqrt2 * Q_k * u_i
                - gamma_k * sqrt2 * (levels[0] - Q_k) * u_max
            )
            # Upper bound: -Ql + sqrt2*Q_k*u_i + gamma_k*sqrt2*(Q_n - Q_k)*u_max >= 0
            c[pd.ind_sw_ub_off + gamma_start + k] = (
                -Ql + sqrt2 * Q_k * u_i
                + gamma_k * sqrt2 * (levels[-1] - Q_k) * u_max
            )


# ====================================================================== #
# Jacobian
# ====================================================================== #

def _build_jacobian_structure(pd: _ProblemData) -> tuple[np.ndarray, np.ndarray]:
    """Pre-compute Jacobian sparsity pattern (rows, cols) in COO format."""
    vm = pd.vmap
    rows = []
    cols = []

    # --- PB_P constraints (4): sum Pg - Pd - P_i = 0 ---
    for i in range(pd.N):
        row = pd.pbp_off + i
        if i in pd.bus_gen_map:
            for g in pd.bus_gen_map[i]:
                rows.append(row); cols.append(vm.Pg_idx(g))
        rows.append(row); cols.append(vm.Pi_idx(i))

    # --- PB_Q constraints (5): sum Qg + Qc + Ql - Qd - Q_i = 0 ---
    for i in range(pd.N):
        row = pd.pbq_off + i
        if i in pd.bus_gen_map:
            for g in pd.bus_gen_map[i]:
                rows.append(row); cols.append(vm.Qg_idx(g))
        if i in pd.bus_cap_map:
            for cap_idx in pd.bus_cap_map[i]:
                rows.append(row); cols.append(vm.Qc_idx(cap_idx))
        if i in pd.bus_ind_map:
            for ind_idx in pd.bus_ind_map[i]:
                rows.append(row); cols.append(vm.Ql_idx(ind_idx))
        rows.append(row); cols.append(vm.Qi_idx(i))

    # --- P_i network definition (12) ---
    for i in range(pd.N):
        row = pd.pinj_off + i
        rows.append(row); cols.append(vm.Pi_idx(i))
        rows.append(row); cols.append(vm.u_idx(i))
        for br_idx, _orientation in pd.bus_incident[i]:
            rows.append(row); cols.append(vm.R_idx(br_idx))
            rows.append(row); cols.append(vm.T_idx(br_idx))

    # --- Q_i network definition (13) ---
    for i in range(pd.N):
        row = pd.qinj_off + i
        rows.append(row); cols.append(vm.Qi_idx(i))
        rows.append(row); cols.append(vm.u_idx(i))
        for br_idx, _orientation in pd.bus_incident[i]:
            rows.append(row); cols.append(vm.R_idx(br_idx))
            rows.append(row); cols.append(vm.T_idx(br_idx))

    # --- QC constraints ---
    for e in range(pd.E):
        row = pd.qc_off + e
        i = pd.br_from[e]
        j = pd.br_to[e]
        rows.append(row); cols.append(vm.u_idx(i))
        rows.append(row); cols.append(vm.u_idx(j))
        rows.append(row); cols.append(vm.R_idx(e))
        rows.append(row); cols.append(vm.T_idx(e))

    # --- AC constraints ---
    for e in range(pd.E):
        row = pd.ac_off + e
        i = pd.br_from[e]
        j = pd.br_to[e]
        rows.append(row); cols.append(vm.theta_idx(i))
        rows.append(row); cols.append(vm.theta_idx(j))
        rows.append(row); cols.append(vm.R_idx(e))
        rows.append(row); cols.append(vm.T_idx(e))

    # --- GenP_lb: d/d(Pg), d/d(alpha) ---
    for g in range(pd.G):
        row = pd.gp_lb_off + g
        rows.append(row); cols.append(vm.Pg_idx(g))
        rows.append(row); cols.append(pd.y_off + vm.alpha_idx(g))

    # --- GenP_ub ---
    for g in range(pd.G):
        row = pd.gp_ub_off + g
        rows.append(row); cols.append(vm.Pg_idx(g))
        rows.append(row); cols.append(pd.y_off + vm.alpha_idx(g))

    # --- GenQ_lb ---
    for g in range(pd.G):
        row = pd.gq_lb_off + g
        rows.append(row); cols.append(vm.Qg_idx(g))
        rows.append(row); cols.append(pd.y_off + vm.alpha_idx(g))

    # --- GenQ_ub ---
    for g in range(pd.G):
        row = pd.gq_ub_off + g
        rows.append(row); cols.append(vm.Qg_idx(g))
        rows.append(row); cols.append(pd.y_off + vm.alpha_idx(g))

    # --- Flow limits: FlowFrom (d/d(u_i), d/d(R), d/d(T)) ---
    for idx_r, br in enumerate(pd.rated_branches):
        e = br.idx
        row = pd.flow_from_off + idx_r
        rows.append(row); cols.append(vm.u_idx(br.from_bus))
        rows.append(row); cols.append(vm.R_idx(e))
        rows.append(row); cols.append(vm.T_idx(e))

    # --- Flow limits: FlowTo (d/d(u_j), d/d(R), d/d(T)) ---
    for idx_r, br in enumerate(pd.rated_branches):
        e = br.idx
        row = pd.flow_to_off + idx_r
        rows.append(row); cols.append(vm.u_idx(br.to_bus))
        rows.append(row); cols.append(vm.R_idx(e))
        rows.append(row); cols.append(vm.T_idx(e))

    # --- Perspective cuts: d/d(c_i), d/d(Pg_i), d/d(alpha_i) ---
    for g in range(pd.G):
        for k in range(pd.perspective_points):
            row = pd.perspective_off + g * pd.perspective_points + k
            rows.append(row); cols.append(vm.ci_idx(g))
            rows.append(row); cols.append(vm.Pg_idx(g))
            rows.append(row); cols.append(pd.y_off + vm.alpha_idx(g))

    # --- CapSOS1 (d/d(beta^(k)) = 1 for each level) ---
    for j in range(pd.C):
        row = pd.cap_sos1_off + j
        beta_start = pd.cap_beta_start[j]
        for k in range(pd.cap_num_levels[j]):
            rows.append(row); cols.append(pd.y_off + vm.beta_offset + beta_start + k)

    # --- IndSOS1 (d/d(gamma^(k)) = 1 for each level) ---
    for j in range(pd.L_count):
        row = pd.ind_sos1_off + j
        gamma_start = pd.ind_gamma_start[j]
        for k in range(pd.ind_num_levels[j]):
            rows.append(row); cols.append(pd.y_off + vm.gamma_offset + gamma_start + k)

    # --- CapSwitch_lb: d/d(Qc), d/d(u_i), d/d(beta^(k)) ---
    for j in range(pd.C):
        beta_start = pd.cap_beta_start[j]
        for k in range(pd.cap_num_levels[j]):
            row = pd.cap_sw_lb_off + beta_start + k
            rows.append(row); cols.append(vm.Qc_idx(j))
            rows.append(row); cols.append(vm.u_idx(pd.cap_bus_idx[j]))
            rows.append(row); cols.append(pd.y_off + vm.beta_offset + beta_start + k)

    # --- CapSwitch_ub: d/d(Qc), d/d(u_i), d/d(beta^(k)) ---
    for j in range(pd.C):
        beta_start = pd.cap_beta_start[j]
        for k in range(pd.cap_num_levels[j]):
            row = pd.cap_sw_ub_off + beta_start + k
            rows.append(row); cols.append(vm.Qc_idx(j))
            rows.append(row); cols.append(vm.u_idx(pd.cap_bus_idx[j]))
            rows.append(row); cols.append(pd.y_off + vm.beta_offset + beta_start + k)

    # --- IndSwitch_lb: d/d(Ql), d/d(u_i), d/d(gamma^(k)) ---
    for j in range(pd.L_count):
        gamma_start = pd.ind_gamma_start[j]
        for k in range(pd.ind_num_levels[j]):
            row = pd.ind_sw_lb_off + gamma_start + k
            rows.append(row); cols.append(vm.Ql_idx(j))
            rows.append(row); cols.append(vm.u_idx(pd.ind_bus_idx[j]))
            rows.append(row); cols.append(pd.y_off + vm.gamma_offset + gamma_start + k)

    # --- IndSwitch_ub: d/d(Ql), d/d(u_i), d/d(gamma^(k)) ---
    for j in range(pd.L_count):
        gamma_start = pd.ind_gamma_start[j]
        for k in range(pd.ind_num_levels[j]):
            row = pd.ind_sw_ub_off + gamma_start + k
            rows.append(row); cols.append(vm.Ql_idx(j))
            rows.append(row); cols.append(vm.u_idx(pd.ind_bus_idx[j]))
            rows.append(row); cols.append(pd.y_off + vm.gamma_offset + gamma_start + k)

    return np.array(rows, dtype=np.int32), np.array(cols, dtype=np.int32)


def _eval_jacobian_values(
    z: np.ndarray, pd: _ProblemData, vm, rows: np.ndarray, cols: np.ndarray
) -> np.ndarray:
    """Compute Jacobian values at z, matching the sparsity pattern."""
    sqrt2 = np.sqrt(2.0)
    vals = np.zeros(len(rows))
    idx = 0

    # --- PB_P (4) ---
    for i in range(pd.N):
        # d/d(Pg_g) = +1
        if i in pd.bus_gen_map:
            for _g in pd.bus_gen_map[i]:
                vals[idx] = 1.0
                idx += 1
        vals[idx] = -1.0  # d/d(P_i)
        idx += 1

    # --- PB_Q (5) ---
    for i in range(pd.N):
        # d/d(Qg_g) = +1
        if i in pd.bus_gen_map:
            for _g in pd.bus_gen_map[i]:
                vals[idx] = 1.0
                idx += 1
        # d/d(Qc) = +1
        if i in pd.bus_cap_map:
            for _cap_idx in pd.bus_cap_map[i]:
                vals[idx] = 1.0
                idx += 1
        # d/d(Ql) = +1
        if i in pd.bus_ind_map:
            for _ind_idx in pd.bus_ind_map[i]:
                vals[idx] = 1.0
                idx += 1
        vals[idx] = -1.0  # d/d(Q_i)
        idx += 1

    # --- P_i network definition (12): P_i - net_P ---
    for i in range(pd.N):
        vals[idx] = 1.0  # d/d(P_i)
        idx += 1
        vals[idx] = -sqrt2 * pd.G_bus[i, i]
        idx += 1
        for br_idx, orientation in pd.bus_incident[i]:
            vals[idx] = pd.branch_g[br_idx]
            idx += 1
            vals[idx] = orientation * pd.branch_b[br_idx]
            idx += 1

    # --- Q_i network definition (13): Q_i - net_Q ---
    for i in range(pd.N):
        vals[idx] = 1.0  # d/d(Q_i)
        idx += 1
        vals[idx] = sqrt2 * pd.B_bus[i, i]
        idx += 1
        for br_idx, orientation in pd.bus_incident[i]:
            vals[idx] = -pd.branch_b[br_idx]
            idx += 1
            vals[idx] = orientation * pd.branch_g[br_idx]
            idx += 1

    # --- QC ---
    for e in range(pd.E):
        i_bus = pd.br_from[e]
        j_bus = pd.br_to[e]
        ui = z[vm.u_idx(i_bus)]
        uj = z[vm.u_idx(j_bus)]
        R = z[vm.R_idx(e)]
        T = z[vm.T_idx(e)]
        tap_sq = pd.branch_tap_sq[e]
        vals[idx] = 2.0 * uj / tap_sq;   idx += 1  # d/d(u_i)
        vals[idx] = 2.0 * ui / tap_sq;   idx += 1  # d/d(u_j)
        vals[idx] = -2.0 * R;   idx += 1  # d/d(R)
        vals[idx] = -2.0 * T;   idx += 1  # d/d(T)

    # --- AC ---
    for e in range(pd.E):
        R = z[vm.R_idx(e)]
        T = z[vm.T_idx(e)]
        denom = R * R + T * T + _EPS
        vals[idx] = -1.0;             idx += 1  # d/d(theta_i)
        vals[idx] = 1.0;              idx += 1  # d/d(theta_j)
        vals[idx] = -T / denom;       idx += 1  # d/d(R)
        vals[idx] = R / denom;        idx += 1  # d/d(T)

    # --- GenP_lb: Pg - Pmin*alpha ---
    for g in range(pd.G):
        vals[idx] = 1.0;                    idx += 1  # d/d(Pg)
        vals[idx] = -pd.gen_Pmin[g];        idx += 1  # d/d(alpha)

    # --- GenP_ub: Pmax*alpha - Pg ---
    for g in range(pd.G):
        vals[idx] = -1.0;                   idx += 1  # d/d(Pg)
        vals[idx] = pd.gen_Pmax[g];         idx += 1  # d/d(alpha)

    # --- GenQ_lb: Qg - Qmin*alpha ---
    for g in range(pd.G):
        vals[idx] = 1.0;                    idx += 1  # d/d(Qg)
        vals[idx] = -pd.gen_Qmin[g];        idx += 1  # d/d(alpha)

    # --- GenQ_ub: Qmax*alpha - Qg ---
    for g in range(pd.G):
        vals[idx] = -1.0;                   idx += 1  # d/d(Qg)
        vals[idx] = pd.gen_Qmax[g];         idx += 1  # d/d(alpha)

    # --- FlowFrom: sqrt2*g*u_i/tap_sq - g*R - b*T ---
    for idx_r, br in enumerate(pd.rated_branches):
        e = br.idx
        g_e = pd.branch_g[e]
        b_e = pd.branch_b[e]
        tap_sq = pd.branch_tap_sq[e]
        vals[idx] = sqrt2 * g_e / tap_sq;   idx += 1  # d/d(u_i)
        vals[idx] = -g_e;                   idx += 1  # d/d(R)
        vals[idx] = -b_e;                   idx += 1  # d/d(T)

    # --- FlowTo: sqrt2*g*u_j - g*R + b*T ---
    for idx_r, br in enumerate(pd.rated_branches):
        e = br.idx
        g_e = pd.branch_g[e]
        b_e = pd.branch_b[e]
        vals[idx] = sqrt2 * g_e;             idx += 1  # d/d(u_j)
        vals[idx] = -g_e;                   idx += 1  # d/d(R)
        vals[idx] = b_e;                    idx += 1  # d/d(T)

    # --- Perspective cuts: c_i - slope_k*Pg_i - intercept_k*alpha_i ---
    for g in range(pd.G):
        for k in range(pd.perspective_points):
            vals[idx] = 1.0;                                      idx += 1
            vals[idx] = -pd.perspective_slopes[g][k];             idx += 1
            vals[idx] = -pd.perspective_intercepts[g][k];         idx += 1

    # --- CapSOS1: d/d(beta^(k)) = 1 ---
    for j in range(pd.C):
        for k in range(pd.cap_num_levels[j]):
            vals[idx] = 1.0;  idx += 1

    # --- IndSOS1: d/d(gamma^(k)) = 1 ---
    for j in range(pd.L_count):
        for k in range(pd.ind_num_levels[j]):
            vals[idx] = 1.0;  idx += 1

    # --- CapSwitch_lb: Qc - sqrt2*Q_k*u - beta*sqrt2*(Q_1-Q_k)*u_max ---
    for j in range(pd.C):
        levels = pd.cap_levels_pu[j]
        u_max = pd.cap_u_max[j]
        for k in range(pd.cap_num_levels[j]):
            Q_k = levels[k]
            vals[idx] = 1.0;                                      idx += 1  # d/d(Qc)
            vals[idx] = -sqrt2 * Q_k;                             idx += 1  # d/d(u)
            vals[idx] = -sqrt2 * (levels[0] - Q_k) * u_max;      idx += 1  # d/d(beta)

    # --- CapSwitch_ub: -Qc + sqrt2*Q_k*u + beta*sqrt2*(Q_m-Q_k)*u_max ---
    for j in range(pd.C):
        levels = pd.cap_levels_pu[j]
        u_max = pd.cap_u_max[j]
        for k in range(pd.cap_num_levels[j]):
            Q_k = levels[k]
            vals[idx] = -1.0;                                     idx += 1  # d/d(Qc)
            vals[idx] = sqrt2 * Q_k;                              idx += 1  # d/d(u)
            vals[idx] = sqrt2 * (levels[-1] - Q_k) * u_max;      idx += 1  # d/d(beta)

    # --- IndSwitch_lb: Ql - sqrt2*Q_k*u - gamma*sqrt2*(Q_1-Q_k)*u_max ---
    for j in range(pd.L_count):
        levels = pd.ind_levels_pu[j]
        u_max = pd.ind_u_max[j]
        for k in range(pd.ind_num_levels[j]):
            Q_k = levels[k]
            vals[idx] = 1.0;                                      idx += 1  # d/d(Ql)
            vals[idx] = -sqrt2 * Q_k;                             idx += 1  # d/d(u)
            vals[idx] = -sqrt2 * (levels[0] - Q_k) * u_max;      idx += 1  # d/d(gamma)

    # --- IndSwitch_ub: -Ql + sqrt2*Q_k*u + gamma*sqrt2*(Q_n-Q_k)*u_max ---
    for j in range(pd.L_count):
        levels = pd.ind_levels_pu[j]
        u_max = pd.ind_u_max[j]
        for k in range(pd.ind_num_levels[j]):
            Q_k = levels[k]
            vals[idx] = -1.0;                                     idx += 1  # d/d(Ql)
            vals[idx] = sqrt2 * Q_k;                              idx += 1  # d/d(u)
            vals[idx] = sqrt2 * (levels[-1] - Q_k) * u_max;      idx += 1  # d/d(gamma)

    return vals


# ====================================================================== #
# Hessian of the Lagrangian
# ====================================================================== #

def _build_hessian_structure(pd: _ProblemData) -> tuple[np.ndarray, np.ndarray]:
    """Pre-compute lower-triangular Hessian sparsity (rows, cols)."""
    vm = pd.vmap
    rows = []
    cols = []

    # Exact fixed-integer NLP objective: one Pg diagonal per generator.
    # These entries are retained with zero values for the relaxed NLP so both
    # callback modes share a stable sparsity pattern.
    for g in range(pd.G):
        pg_index = vm.Pg_idx(g)
        rows.append(pg_index)
        cols.append(pg_index)

    # QC constraint Hessian: for each branch e
    #   d²g/d(u_i)d(u_j) = 2  (but we need lower-tri: max(u_i,u_j), min(u_i,u_j))
    #   d²g/d(R)² = -2
    #   d²g/d(T)² = -2
    for e in range(pd.E):
        i_bus = pd.br_from[e]
        j_bus = pd.br_to[e]
        ui_idx = vm.u_idx(i_bus)
        uj_idx = vm.u_idx(j_bus)
        R_idx = vm.R_idx(e)
        T_idx = vm.T_idx(e)

        # (u_i, u_j) cross term — lower tri
        r, c = max(ui_idx, uj_idx), min(ui_idx, uj_idx)
        rows.append(r); cols.append(c)
        # (R, R)
        rows.append(R_idx); cols.append(R_idx)
        # (T, T)
        rows.append(T_idx); cols.append(T_idx)

    # AC constraint Hessian: for each branch e
    #   h = -theta_i + theta_j + atan2(T, R)
    #   Second derivatives of atan2(T, R):
    #   d²h/dR² = 2RT / (R²+T²)²
    #   d²h/dT² = -2RT / (R²+T²)²
    #   d²h/dRdT = (T²-R²) / (R²+T²)²
    for e in range(pd.E):
        R_idx = vm.R_idx(e)
        T_idx = vm.T_idx(e)
        # (R, R)
        rows.append(R_idx); cols.append(R_idx)
        # (T, T)
        rows.append(T_idx); cols.append(T_idx)
        # (T, R) — lower-tri: T_idx > R_idx
        r, c = max(T_idx, R_idx), min(T_idx, R_idx)
        rows.append(r); cols.append(c)

    return np.array(rows, dtype=np.int32), np.array(cols, dtype=np.int32)


def _eval_hessian_values(
    z: np.ndarray,
    pd: _ProblemData,
    vm,
    lagrange: np.ndarray,
    obj_factor: float,
    rows: np.ndarray,
    cols: np.ndarray,
    *,
    exact_quadratic_objective: bool,
) -> np.ndarray:
    """Compute Hessian of Lagrangian values at z."""
    vals = np.zeros(len(rows))
    idx = 0
    for g in range(pd.G):
        vals[idx] = (
            obj_factor * 2.0 * pd.gen_c2[g] * pd.base ** 2
            if exact_quadratic_objective else 0.0
        )
        idx += 1
    # QC Hessian
    for e in range(pd.E):
        lam = lagrange[pd.qc_off + e]
        # d²g/d(u_i)d(u_j) = 2 / |tau_ij|²
        vals[idx] = lam * 2.0 / pd.branch_tap_sq[e];  idx += 1
        # d²g/d(R)² = -2
        vals[idx] = lam * (-2.0);  idx += 1
        # d²g/d(T)² = -2
        vals[idx] = lam * (-2.0);  idx += 1

    # AC Hessian
    for e in range(pd.E):
        lam = lagrange[pd.ac_off + e]
        R = z[vm.R_idx(e)]
        T = z[vm.T_idx(e)]
        denom = (R * R + T * T + _EPS) ** 2
        # d²h/dR² = 2RT / denom
        vals[idx] = lam * 2.0 * R * T / denom;  idx += 1
        # d²h/dT² = -2RT / denom
        vals[idx] = lam * (-2.0) * R * T / denom;  idx += 1
        # d²h/dRdT = (T²-R²) / denom
        vals[idx] = lam * (T * T - R * R) / denom;  idx += 1

    return vals
