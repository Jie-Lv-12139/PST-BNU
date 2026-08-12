"""MILP master problem construction strategy.

Same as MISOCP but replaces the rotated SOC constraints with a polyhedral
approximation (parameter p -> 2^p linear inequalities) and adds supporting
half-spaces (eq.82) for QC- branches.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import gurobipy as gp

    from src.config import OAConfig
    from src.cut_generator import IntegerCut, OACut
    from src.model_builder import ModelData
    from src.power_system_model import PowerSystemCase


class MILPStrategy:
    """Construct the MILP master problem inside a Gurobi model."""

    def build(
        self,
        grb_model: "gp.Model",
        case: "PowerSystemCase",
        model: "ModelData",
        x_vars: list,
        y_vars: list,
        oa_cuts: list["OACut"],
        integer_cuts: list["IntegerCut"],
        config: "OAConfig",
    ) -> list:
        """Add all constraints and return the list of slack variables.

        The MILP strategy differs from MISOCP in two ways:
        1. Rotated SOC is replaced by a linear polyhedral approximation.
        2. Supporting half-spaces (eq.82) are included for QC- branches
           (these come as OACut entries with constraint_type='QC-HS').
        """
        import gurobipy as gp

        vm = model.vmap
        base = case.base_mva
        N, E, G = vm.N, vm.E, vm.G

        # Pre-compute branch electrical data
        branch_g = np.zeros(E)
        branch_b = np.zeros(E)
        branch_tap_sq = np.ones(E)
        for br in case.branches:
            y_s = 1.0 / complex(br.r, br.x)
            branch_g[br.idx] = y_s.real
            branch_b[br.idx] = y_s.imag
            tap = br.tap if br.tap != 0.0 else 1.0
            branch_tap_sq[br.idx] = tap * tap

        # Bus-branch incidence
        bus_incident: list[list[tuple[int, int]]] = [[] for _ in range(N)]
        for br in case.branches:
            bus_incident[br.from_bus].append((br.idx, 1))
            bus_incident[br.to_bus].append((br.idx, -1))

        sqrt2 = np.sqrt(2.0)

        # ---- Real-power LC equalities: (4) and (12) ----
        for i in range(N):
            lhs = gp.LinExpr()
            if i in model.bus_gen_map:
                for g in model.bus_gen_map[i]:
                    lhs.add(x_vars[vm.Pg_idx(g)], 1.0)
            Pd_pu = case.buses[i].Pd / base
            grb_model.addConstr(
                lhs - Pd_pu - x_vars[vm.Pi_idx(i)] == 0,
                name=f"pb_p_{i}",
            )
            net = gp.LinExpr()
            net.add(x_vars[vm.u_idx(i)], sqrt2 * model.G_bus[i, i])
            for br_idx, orientation in bus_incident[i]:
                net.add(x_vars[vm.R_idx(br_idx)], -branch_g[br_idx])
                net.add(x_vars[vm.T_idx(br_idx)], -orientation * branch_b[br_idx])
            grb_model.addConstr(
                x_vars[vm.Pi_idx(i)] - net == 0,
                name=f"pinj_{i}",
            )

        # ---- Reactive-power LC equalities: (5) and (13) ----
        for i in range(N):
            lhs = gp.LinExpr()
            if i in model.bus_gen_map:
                for g in model.bus_gen_map[i]:
                    lhs.add(x_vars[vm.Qg_idx(g)], 1.0)
            # Capacitor injections (eq.5: +Q_Ci)
            if i in model.bus_cap_map:
                for cap_idx in model.bus_cap_map[i]:
                    lhs.add(x_vars[vm.Qc_idx(cap_idx)], 1.0)
            # Inductor injections (eq.5: +Q_Li)
            if i in model.bus_ind_map:
                for ind_idx in model.bus_ind_map[i]:
                    lhs.add(x_vars[vm.Ql_idx(ind_idx)], 1.0)
            Qd_pu = case.buses[i].Qd / base
            grb_model.addConstr(
                lhs - Qd_pu - x_vars[vm.Qi_idx(i)] == 0,
                name=f"pb_q_{i}",
            )
            net = gp.LinExpr()
            net.add(x_vars[vm.u_idx(i)], -sqrt2 * model.B_bus[i, i])
            for br_idx, orientation in bus_incident[i]:
                net.add(x_vars[vm.R_idx(br_idx)], branch_b[br_idx])
                net.add(x_vars[vm.T_idx(br_idx)], -orientation * branch_g[br_idx])
            grb_model.addConstr(
                x_vars[vm.Qi_idx(i)] - net == 0,
                name=f"qinj_{i}",
            )

        # ---- Generator P/Q bounds ----
        for g_idx, gen in enumerate(case.generators):
            Pg = x_vars[vm.Pg_idx(g_idx)]
            Qg = x_vars[vm.Qg_idx(g_idx)]
            alpha = y_vars[vm.alpha_idx(g_idx)]
            grb_model.addConstr(Pg >= (gen.Pmin / base) * alpha, name=f"gen_p_lb_{g_idx}")
            grb_model.addConstr(Pg <= (gen.Pmax / base) * alpha, name=f"gen_p_ub_{g_idx}")
            grb_model.addConstr(Qg >= (gen.Qmin / base) * alpha, name=f"gen_q_lb_{g_idx}")
            grb_model.addConstr(Qg <= (gen.Qmax / base) * alpha, name=f"gen_q_ub_{g_idx}")

        # ---- Linear polyhedral outer approximation of the rotated SOC ----
        # For every angle direction d_k = (cos_k, sin_k), the cone implies
        # d_k·(R,T) <= sqrt(2*u_i*u_j/tap_sq). We upper-bound the square-root
        # term by AM-GM:
        #   sqrt(2*u_i*u_j/tap_sq) <= 0.5 * (eta*u_i + 2*u_j/(tap_sq*eta))
        # using eta selected at the voltage-bound midpoint. This yields a
        # valid linear outer approximation and keeps this strategy a true MILP.
        p = config.poly_param  # default 10
        num_sides = 2 ** p
        angles = np.linspace(0, 2 * np.pi, num_sides, endpoint=False)
        cos_k = np.cos(angles)
        sin_k = np.sin(angles)

        for br in case.branches:
            e = br.idx
            ui = x_vars[vm.u_idx(br.from_bus)]
            uj = x_vars[vm.u_idx(br.to_bus)]
            Re = x_vars[vm.R_idx(e)]
            Te = x_vars[vm.T_idx(e)]
            ts = branch_tap_sq[e]
            ui_idx = vm.u_idx(br.from_bus)
            uj_idx = vm.u_idx(br.to_bus)
            ui_lb, ui_ub = model.x_lb[ui_idx], model.x_ub[ui_idx]
            uj_lb, uj_ub = model.x_lb[uj_idx], model.x_ub[uj_idx]
            eta_min = np.sqrt(max(2.0 * uj_lb / (ts * ui_ub), 1e-12))
            eta_max = np.sqrt(max(2.0 * uj_ub / (ts * ui_lb), 1e-12))
            # Every AM-GM tangent below is a global upper bound on the
            # rotated-cone radius. Using several tangents keeps the model
            # linear while avoiding the overly loose single-midpoint bound.
            eta_values = np.geomspace(eta_min, eta_max, num=5)

            # Linear outer approximation of the disk
            for eta_idx, eta in enumerate(eta_values):
                for k_idx in range(num_sides):
                    rhs = 0.5 * (
                        eta * ui
                        + (2.0 / (ts * eta)) * uj
                    )
                    grb_model.addConstr(
                        cos_k[k_idx] * Re + sin_k[k_idx] * Te <= rhs,
                        name=f"poly_{e}_{eta_idx}_{k_idx}",
                    )

        # ---- Perspective cuts ----
        ell = getattr(model, "perspective_points", config.perspective_points)
        for g_idx, gen in enumerate(case.generators):
            ci = x_vars[vm.ci_idx(g_idx)]
            Pg = x_vars[vm.Pg_idx(g_idx)]
            alpha = y_vars[vm.alpha_idx(g_idx)]
            Pmin_mw = gen.Pmin
            Pmax_mw = gen.Pmax
            for k in range(ell):
                if ell > 1:
                    Pk = Pmin_mw + k * (Pmax_mw - Pmin_mw) / (ell - 1)
                else:
                    Pk = (Pmin_mw + Pmax_mw) / 2.0
                slope = (2.0 * gen.c2 * Pk + gen.c1) * base
                intercept = gen.c0 - gen.c2 * Pk * Pk
                grb_model.addConstr(
                    ci >= slope * Pg + intercept * alpha,
                    name=f"persp_{g_idx}_{k}",
                )

        # ---- Flow limits ----
        for br in case.branches:
            if br.rate_a <= 0:
                continue
            e = br.idx
            g_e = branch_g[e]
            b_e = branch_b[e]
            tap_sq = branch_tap_sq[e]
            P_max_pu = br.rate_a / base
            flow_from = (
                sqrt2 * g_e * x_vars[vm.u_idx(br.from_bus)] / tap_sq
                - g_e * x_vars[vm.R_idx(e)]
                - b_e * x_vars[vm.T_idx(e)]
            )
            grb_model.addConstr(flow_from >= -P_max_pu, name=f"flow_from_lb_{e}")
            grb_model.addConstr(flow_from <= P_max_pu, name=f"flow_from_ub_{e}")
            flow_to = (
                sqrt2 * g_e * x_vars[vm.u_idx(br.to_bus)]
                - g_e * x_vars[vm.R_idx(e)]
                + b_e * x_vars[vm.T_idx(e)]
            )
            grb_model.addConstr(flow_to >= -P_max_pu, name=f"flow_to_lb_{e}")
            grb_model.addConstr(flow_to <= P_max_pu, name=f"flow_to_ub_{e}")

        # ---- OA cuts with penalty slack ----
        slack_vars: list = []
        for cut_idx, cut in enumerate(oa_cuts):
            lhs = gp.LinExpr()
            for var_idx, coef in cut.x_coef.items():
                lhs.add(x_vars[var_idx], coef)

            if cut.weight > 0:
                s = grb_model.addVar(
                    lb=0.0, name=f"slack_{cut.constraint_type}_{cut_idx}"
                )
                slack_vars.append((s, cut.weight))
                grb_model.addConstr(
                    lhs <= cut.rhs + s,
                    name=f"oa_{cut.constraint_type}_{cut_idx}",
                )
            else:
                # Supporting half-spaces (QC-HS) — no slack
                grb_model.addConstr(
                    lhs <= cut.rhs,
                    name=f"oa_{cut.constraint_type}_{cut_idx}",
                )

        # ---- Integer cuts ----
        for ic_idx, ic in enumerate(integer_cuts):
            lhs = gp.LinExpr()
            for j in ic.B1:
                lhs.add(y_vars[j], 1.0)
            for j in ic.B0:
                lhs.add(y_vars[j], -1.0)
            grb_model.addConstr(
                lhs <= len(ic.B1) - 1,
                name=f"intcut_{ic_idx}",
            )

        # ---- Capacitor switching constraints (eqs 22-24) ----
        beta_start = 0
        for j, cap in enumerate(case.capacitors):
            bus_idx = cap.bus_idx
            levels_pu = [lvl / base for lvl in cap.levels]
            m_j = cap.num_levels
            bus = case.buses[bus_idx]
            u_max = bus.Vmax ** 2 / sqrt2

            sos = gp.LinExpr()
            for k in range(m_j):
                sos.add(y_vars[vm.beta_offset + beta_start + k], 1.0)
            grb_model.addConstr(sos == m_j - 1, name=f"cap_sos1_{j}")

            Qc = x_vars[vm.Qc_idx(j)]
            u_i = x_vars[vm.u_idx(bus_idx)]
            for k in range(m_j):
                Q_k = levels_pu[k]
                beta_k = y_vars[vm.beta_offset + beta_start + k]
                grb_model.addConstr(
                    Qc - sqrt2 * Q_k * u_i
                    >= sqrt2 * (levels_pu[0] - Q_k) * u_max * beta_k,
                    name=f"cap_sw_lb_{j}_{k}",
                )
                grb_model.addConstr(
                    Qc - sqrt2 * Q_k * u_i
                    <= sqrt2 * (levels_pu[-1] - Q_k) * u_max * beta_k,
                    name=f"cap_sw_ub_{j}_{k}",
                )
            beta_start += m_j

        # ---- Inductor switching constraints (eqs 25-27) ----
        gamma_start = 0
        for j, ind in enumerate(case.inductors):
            bus_idx = ind.bus_idx
            levels_pu = [lvl / base for lvl in ind.levels]
            n_j = ind.num_levels
            bus = case.buses[bus_idx]
            u_max = bus.Vmax ** 2 / sqrt2

            sos = gp.LinExpr()
            for k in range(n_j):
                sos.add(y_vars[vm.gamma_offset + gamma_start + k], 1.0)
            grb_model.addConstr(sos == n_j - 1, name=f"ind_sos1_{j}")

            Ql = x_vars[vm.Ql_idx(j)]
            u_i = x_vars[vm.u_idx(bus_idx)]
            for k in range(n_j):
                Q_k = levels_pu[k]
                gamma_k = y_vars[vm.gamma_offset + gamma_start + k]
                grb_model.addConstr(
                    Ql - sqrt2 * Q_k * u_i
                    >= sqrt2 * (levels_pu[0] - Q_k) * u_max * gamma_k,
                    name=f"ind_sw_lb_{j}_{k}",
                )
                grb_model.addConstr(
                    Ql - sqrt2 * Q_k * u_i
                    <= sqrt2 * (levels_pu[-1] - Q_k) * u_max * gamma_k,
                    name=f"ind_sw_ub_{j}_{k}",
                )
            gamma_start += n_j

        return slack_vars
