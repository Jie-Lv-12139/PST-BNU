"""Gurobi-based MIP solver for the OA master problem."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from src.config import MasterType, OAConfig
from src.master_solver.base import MIPResult, MIPSolver
from src.master_solver.strategies.milp_strategy import MILPStrategy
from src.master_solver.strategies.misocp_strategy import MISOCPStrategy

if TYPE_CHECKING:
    from src.cut_generator import IntegerCut, OACut
    from src.model_builder import ModelData
    from src.power_system_model import PowerSystemCase


class GurobiAdapter(MIPSolver):
    """Solve the master problem using Gurobi with configurable strategy."""

    def __init__(self, config: OAConfig | None = None) -> None:
        self.config = config or OAConfig()

    def solve_master(
        self,
        case: "PowerSystemCase",
        model: "ModelData",
        oa_cuts: list["OACut"],
        integer_cuts: list["IntegerCut"],
        iteration: int,
    ) -> MIPResult:
        import gurobipy as gp
        from gurobipy import GRB

        vm = model.vmap
        cfg = self.config

        env = gp.Env(empty=True)
        env.setParam("OutputFlag", 1 if cfg.verbose else 0)
        env.start()
        m = gp.Model("OA_Master", env=env)

        # ---- Gurobi parameters ----
        m.Params.MIPGap = cfg.gurobi_mipgap
        m.Params.TimeLimit = cfg.gurobi_timelimit
        if cfg.gurobi_threads > 0:
            m.Params.Threads = cfg.gurobi_threads

        # ---- Decision variables ----
        x_vars = []
        for i in range(vm.num_x):
            x_vars.append(
                m.addVar(lb=model.x_lb[i], ub=model.x_ub[i], name=f"x_{i}")
            )

        y_vars = []
        for j in range(vm.num_y):
            y_vars.append(
                m.addVar(vtype=GRB.BINARY, name=f"y_{j}")
            )

        m.update()

        # ---- Strategy ----
        if cfg.master_type == MasterType.MISOCP:
            strategy = MISOCPStrategy()
        else:
            strategy = MILPStrategy()

        slack_vars = strategy.build(
            m, case, model, x_vars, y_vars, oa_cuts, integer_cuts, cfg
        )

        # ---- Objective ----
        obj = gp.LinExpr()
        # Sum of c_i (perspective cost variables)
        for g_idx in range(vm.G):
            obj.add(x_vars[vm.ci_idx(g_idx)], 1.0)
        # Penalty slack terms
        for s_var, weight in slack_vars:
            obj.add(s_var, weight)

        m.setObjective(obj, GRB.MINIMIZE)

        # ---- Solve ----
        m.optimize()

        # ---- Extract result ----
        best_bound = (
            float(m.ObjBound)
            if np.isfinite(float(m.ObjBound)) else float("-inf")
        )
        common = {
            "best_bound": best_bound,
            "relative_gap": (
                float(m.MIPGap)
                if m.SolCount > 0 and np.isfinite(float(m.MIPGap))
                else float("inf")
            ),
            "node_count": float(m.NodeCount),
            "runtime_seconds": float(m.Runtime),
            "solution_count": int(m.SolCount),
            "solver_status_code": int(m.Status),
        }
        if m.Status == GRB.OPTIMAL:
            x_sol = np.array([v.X for v in x_vars])
            y_sol = np.array([v.X for v in y_vars])
            total_obj = m.ObjVal
            # Original objective = sum of c_i only
            obj_original = sum(
                x_vars[vm.ci_idx(g)].X for g in range(vm.G)
            )
            penalty_value = sum(weight * s_var.X for s_var, weight in slack_vars)
            max_penalty_slack = max(
                (abs(s_var.X) for s_var, _weight in slack_vars),
                default=0.0,
            )
            return MIPResult(
                status="optimal",
                x=x_sol,
                y=y_sol,
                obj_value=total_obj,
                obj_original=obj_original,
                penalty_value=penalty_value,
                max_penalty_slack=max_penalty_slack,
                **common,
            )
        elif m.Status == GRB.INFEASIBLE:
            return MIPResult(
                status="infeasible",
                x=np.zeros(vm.num_x),
                y=np.zeros(vm.num_y),
                obj_value=float("inf"),
                obj_original=float("inf"),
                **common,
            )
        else:
            status_map = {
                GRB.INF_OR_UNBD: "infeasible_or_unbounded",
                GRB.TIME_LIMIT: "time_limit",
                GRB.SUBOPTIMAL: "suboptimal",
                GRB.NUMERIC: "numeric_error",
            }
            return MIPResult(
                status=status_map.get(m.Status, f"gurobi_status_{m.Status}"),
                x=np.zeros(vm.num_x),
                y=np.zeros(vm.num_y),
                obj_value=float("inf"),
                obj_original=float("inf"),
                **common,
            )
