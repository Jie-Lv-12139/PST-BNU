"""MISOCP master problem construction strategy.

Builds the Mixed-Integer Second-Order Cone Program that serves as the
master problem in the OA algorithm.  Includes:
  - Power balance equalities (eqs 4+12, 5+13)
  - Generator P/Q bounds with alpha (eqs 19-20)
  - Rotated second-order cone for QC (eq 49/52)
  - Perspective cuts (eqs 36-37)
  - OA cuts with penalty slack variables (eqs 53-55 / 72-74)
  - Integer cuts (eqs 59/79)
  - Flow limits (eqs 17-18, only if rate_a > 0)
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


class MISOCPStrategy:
    """Construct the MISOCP master problem inside a Gurobi model."""

    def build(
        self,
        grb_model: "gp.Model",
        case: "PowerSystemCase",
        model: "ModelData",
        x_vars: list,      # list of gp.Var, length num_x
        y_vars: list,       # list of gp.Var, length num_y
        oa_cuts: list["OACut"],
        integer_cuts: list["IntegerCut"],
        config: "OAConfig",
    ) -> list:
        """Add all constraints and return the list of slack variables.

        Returns
        -------
        slack_vars : list[gp.Var]
            Penalty slack variables (one per OA cut that has weight > 0).
            Their coefficients in the objective = weight.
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

        # ============================================================== #
        # 1. Real-power LC equalities: (4) and (12)
        # ============================================================== #
        for i in range(N):
            lhs = gp.LinExpr()
            # Generation at bus i
            if i in model.bus_gen_map:
                for g in model.bus_gen_map[i]:
                    lhs.add(x_vars[vm.Pg_idx(g)], 1.0)
            # Demand
            Pd_pu = case.buses[i].Pd / base
            grb_model.addConstr(
                lhs - Pd_pu - x_vars[vm.Pi_idx(i)] == 0,
                name=f"pb_p_{i}",
            )
            # Network: sqrt(2)*G_ii*u_i + sum_branches(-g*R - s*b*T)
            net = gp.LinExpr()
            net.add(x_vars[vm.u_idx(i)], sqrt2 * model.G_bus[i, i])
            for br_idx, orientation in bus_incident[i]:
                net.add(x_vars[vm.R_idx(br_idx)], -branch_g[br_idx])
                net.add(x_vars[vm.T_idx(br_idx)], -orientation * branch_b[br_idx])
            grb_model.addConstr(
                x_vars[vm.Pi_idx(i)] - net == 0,
                name=f"pinj_{i}",
            )

        # ============================================================== #
        # 2. Reactive-power LC equalities: (5) and (13)
        # ============================================================== #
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
            # Network: -sqrt(2)*B_ii*u_i + sum_branches(b*R - s*g*T)
            net = gp.LinExpr()
            net.add(x_vars[vm.u_idx(i)], -sqrt2 * model.B_bus[i, i])
            for br_idx, orientation in bus_incident[i]:
                net.add(x_vars[vm.R_idx(br_idx)], branch_b[br_idx])
                net.add(x_vars[vm.T_idx(br_idx)], -orientation * branch_g[br_idx])
            grb_model.addConstr(
                x_vars[vm.Qi_idx(i)] - net == 0,
                name=f"qinj_{i}",
            )

        # ============================================================== #
        # 3. Generator P/Q bounds with alpha (eqs 19-20)
        # ============================================================== #
        for g_idx, gen in enumerate(case.generators):
            Pg = x_vars[vm.Pg_idx(g_idx)]
            Qg = x_vars[vm.Qg_idx(g_idx)]
            alpha = y_vars[vm.alpha_idx(g_idx)]
            Pmin_pu = gen.Pmin / base
            Pmax_pu = gen.Pmax / base
            Qmin_pu = gen.Qmin / base
            Qmax_pu = gen.Qmax / base
            grb_model.addConstr(Pg >= Pmin_pu * alpha, name=f"gen_p_lb_{g_idx}")
            grb_model.addConstr(Pg <= Pmax_pu * alpha, name=f"gen_p_ub_{g_idx}")
            grb_model.addConstr(Qg >= Qmin_pu * alpha, name=f"gen_q_lb_{g_idx}")
            grb_model.addConstr(Qg <= Qmax_pu * alpha, name=f"gen_q_ub_{g_idx}")

        # ============================================================== #
        # 4. Rotated SOC: R^2 + T^2 <= 2*u_i*u_j / tap_sq (eq 49/52)
        # ============================================================== #
        for br in case.branches:
            e = br.idx
            ui = x_vars[vm.u_idx(br.from_bus)]
            uj = x_vars[vm.u_idx(br.to_bus)]
            Re = x_vars[vm.R_idx(e)]
            Te = x_vars[vm.T_idx(e)]
            ts = branch_tap_sq[e]
            # R^2 + T^2 <= (2/tap_sq) * u_i * u_j
            grb_model.addQConstr(
                Re * Re + Te * Te - (2.0 / ts) * ui * uj <= 0,
                name=f"soc_{e}",
            )

        # ============================================================== #
        # 5. Perspective cuts (eqs 36-37)
        # ============================================================== #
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
                # c_i >= (2*c2*Pk + c1) * Pg_MW + (c0 - c2*Pk^2) * alpha
                # Pg_MW = Pg_pu * base
                slope = (2.0 * gen.c2 * Pk + gen.c1) * base
                intercept = gen.c0 - gen.c2 * Pk * Pk
                grb_model.addConstr(
                    ci >= slope * Pg + intercept * alpha,
                    name=f"persp_{g_idx}_{k}",
                )

        # ============================================================== #
        # 6. Flow limits (eqs 17-18, only if rate_a > 0)
        # ============================================================== #
        for br in case.branches:
            if br.rate_a <= 0:
                continue
            e = br.idx
            i_bus = br.from_bus
            j_bus = br.to_bus
            g_e = branch_g[e]
            b_e = branch_b[e]
            tap_sq = branch_tap_sq[e]
            P_max_pu = br.rate_a / base

            # From-side: -P_max <= sqrt(2)*g*u_i/|tau|^2 - g*R - b*T <= P_max
            flow_from = (
                sqrt2 * g_e * x_vars[vm.u_idx(i_bus)] / tap_sq
                - g_e * x_vars[vm.R_idx(e)]
                - b_e * x_vars[vm.T_idx(e)]
            )
            grb_model.addConstr(flow_from >= -P_max_pu, name=f"flow_from_lb_{e}")
            grb_model.addConstr(flow_from <= P_max_pu, name=f"flow_from_ub_{e}")

            # To-side: -P_max <= sqrt(2)*g*u_j - g*R + b*T <= P_max
            flow_to = (
                sqrt2 * g_e * x_vars[vm.u_idx(j_bus)]
                - g_e * x_vars[vm.R_idx(e)]
                + b_e * x_vars[vm.T_idx(e)]
            )
            grb_model.addConstr(flow_to >= -P_max_pu, name=f"flow_to_lb_{e}")
            grb_model.addConstr(flow_to <= P_max_pu, name=f"flow_to_ub_{e}")

        # ============================================================== #
        # 7. OA cuts with penalty slack (eqs 53-55 / 72-74)
        # ============================================================== #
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
                # No slack (e.g., supporting half-spaces)
                grb_model.addConstr(
                    lhs <= cut.rhs,
                    name=f"oa_{cut.constraint_type}_{cut_idx}",
                )

        # ============================================================== #
        # 8. Integer cuts (eqs 59/79)
        # ============================================================== #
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

        # ============================================================== #
        # 9. Capacitor switching constraints (eqs 22-24)
        # ============================================================== #
        beta_start = 0
        for j, cap in enumerate(case.capacitors):
            bus_idx = cap.bus_idx
            levels_pu = [lvl / base for lvl in cap.levels]
            m_j = cap.num_levels
            bus = case.buses[bus_idx]
            u_max = bus.Vmax ** 2 / sqrt2

            # SOS-1 (eq.24): sum(beta^(k)) = m - 1
            sos = gp.LinExpr()
            for k in range(m_j):
                sos.add(y_vars[vm.beta_offset + beta_start + k], 1.0)
            grb_model.addConstr(sos == m_j - 1, name=f"cap_sos1_{j}")

            # Switching bounds (eq.22) for each level k
            Qc = x_vars[vm.Qc_idx(j)]
            u_i = x_vars[vm.u_idx(bus_idx)]
            for k in range(m_j):
                Q_k = levels_pu[k]
                beta_k = y_vars[vm.beta_offset + beta_start + k]
                # Lower: Qc - sqrt2*Q_k*u_i >= beta_k*sqrt2*(Q_1 - Q_k)*u_max
                grb_model.addConstr(
                    Qc - sqrt2 * Q_k * u_i
                    >= sqrt2 * (levels_pu[0] - Q_k) * u_max * beta_k,
                    name=f"cap_sw_lb_{j}_{k}",
                )
                # Upper: Qc - sqrt2*Q_k*u_i <= beta_k*sqrt2*(Q_m - Q_k)*u_max
                grb_model.addConstr(
                    Qc - sqrt2 * Q_k * u_i
                    <= sqrt2 * (levels_pu[-1] - Q_k) * u_max * beta_k,
                    name=f"cap_sw_ub_{j}_{k}",
                )

            beta_start += m_j

        # ============================================================== #
        # 10. Inductor switching constraints (eqs 25-27)
        # ============================================================== #
        gamma_start = 0
        for j, ind in enumerate(case.inductors):
            bus_idx = ind.bus_idx
            levels_pu = [lvl / base for lvl in ind.levels]
            n_j = ind.num_levels
            bus = case.buses[bus_idx]
            u_max = bus.Vmax ** 2 / sqrt2

            # SOS-1 (eq.27): sum(gamma^(k)) = n - 1
            sos = gp.LinExpr()
            for k in range(n_j):
                sos.add(y_vars[vm.gamma_offset + gamma_start + k], 1.0)
            grb_model.addConstr(sos == n_j - 1, name=f"ind_sos1_{j}")

            # Switching bounds (eq.25) for each level k
            Ql = x_vars[vm.Ql_idx(j)]
            u_i = x_vars[vm.u_idx(bus_idx)]
            for k in range(n_j):
                Q_k = levels_pu[k]
                gamma_k = y_vars[vm.gamma_offset + gamma_start + k]
                # Lower: Ql - sqrt2*Q_k*u_i >= gamma_k*sqrt2*(Q_1 - Q_k)*u_max
                grb_model.addConstr(
                    Ql - sqrt2 * Q_k * u_i
                    >= sqrt2 * (levels_pu[0] - Q_k) * u_max * gamma_k,
                    name=f"ind_sw_lb_{j}_{k}",
                )
                # Upper: Ql - sqrt2*Q_k*u_i <= gamma_k*sqrt2*(Q_n - Q_k)*u_max
                grb_model.addConstr(
                    Ql - sqrt2 * Q_k * u_i
                    <= sqrt2 * (levels_pu[-1] - Q_k) * u_max * gamma_k,
                    name=f"ind_sw_ub_{j}_{k}",
                )

            gamma_start += n_j

        return slack_vars
