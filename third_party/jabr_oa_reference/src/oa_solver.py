"""Outer Approximation solver implementing Algorithm 1 from Jabr 2025.

Orchestrates the NLP relaxation, master problem, and NLP subproblem
in an iterative loop with OA cuts and integer cuts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np

from src.config import MasterType, OAConfig
from src.cut_generator import CutGenerator
from src.master_solver.gurobi_adapter import GurobiAdapter
from src.nlp_solver.ipopt_adapter import IPOPTAdapter
from src.utils.diagnostics import compute_solution_diagnostics
from src.utils.logger import OAIterationLogger
from src.utils.metrics import compute_oag

if TYPE_CHECKING:
    from src.model_builder import ModelData
    from src.power_system_model import PowerSystemCase


@dataclass
class OAResult:
    """Result of the OA algorithm."""

    status: str  # 'optimal', 'feasible', 'infeasible', 'max_iter'
    best_x: np.ndarray
    best_y: np.ndarray
    best_obj: float
    iterations: int
    oag: float
    best_master_obj: float | None = None
    penalty_value: float = 0.0
    max_penalty_slack: float = 0.0
    diagnostics: dict = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)


class OASolver:
    """Outer Approximation solver per Jabr 2025 Algorithm 1."""

    def __init__(self, config: OAConfig | None = None) -> None:
        self.config = config or OAConfig()

    def solve(self, case: "PowerSystemCase", model: "ModelData") -> OAResult:
        """Run the OA algorithm.

        Parameters
        ----------
        case : PowerSystemCase
        model : ModelData

        Returns
        -------
        OAResult
        """
        cfg = self.config
        log = OAIterationLogger(verbose=cfg.verbose)

        nlp = IPOPTAdapter(cfg)
        mip = GurobiAdapter(cfg)
        cut_gen = CutGenerator(model)

        # ================================================================
        # Step 0: Initialization
        # ================================================================
        z_old = float("inf")
        I = 0  # iteration counter
        best_sol_idx = -1  # BestSol
        K = 0  # cut-number index
        oa_cuts: list = []
        integer_cuts: list = []
        history: list[dict] = []

        # Store solutions indexed by iteration
        sol_x: dict[int, np.ndarray] = {}
        sol_y: dict[int, np.ndarray] = {}
        sol_obj: dict[int, float] = {}
        sol_master_obj: dict[int, float] = {}
        sol_penalty_value: dict[int, float] = {}
        sol_max_penalty_slack: dict[int, float] = {}

        log.log_step("Step 0", status="initialized")

        # ================================================================
        # Step 1: NLP Relaxation
        # ================================================================
        relax = nlp.solve_relaxation(case, model)

        if relax.status not in ("optimal",):
            log.log_step("Step 1", status=relax.status, note="NLP relaxation failed")
            result_status = "infeasible" if relax.status == "infeasible" else relax.status
            return OAResult(
                status=result_status,
                best_x=np.zeros(model.vmap.num_x),
                best_y=np.zeros(model.vmap.num_y),
                best_obj=float("inf"),
                iterations=0,
                oag=0.0,
                history=history,
            )

        # Check integrality of relaxed y
        y_relax = relax.y
        is_integer = np.all(np.abs(y_relax - np.round(y_relax)) <= cfg.int_tol)

        log.log_step(
            "Step 1",
            status="NLP Relaxation",
            obj=f"{relax.obj_value:.4f}",
            y_integer=is_integer,
        )

        if is_integer:
            oag = compute_oag(relax.obj_value, relax.obj_value)
            history.append({
                "step": "Step 1",
                "I": 0,
                "obj_nlp": relax.obj_value,
                "status": "integer_relaxation",
            })
            result = OAResult(
                status="optimal",
                best_x=relax.x,
                best_y=np.round(relax.y),
                best_obj=relax.obj_value,
                iterations=0,
                oag=oag,
                best_master_obj=relax.obj_value,
                diagnostics=compute_solution_diagnostics(
                    case,
                    model,
                    relax.x,
                    np.round(relax.y),
                    master_obj=relax.obj_value,
                    nlp_obj=relax.obj_value,
                ).to_dict(),
                history=history,
            )
            log.log_result(result)
            return result

        # ================================================================
        # Step 2: Generate initial OA cuts (K=1)
        # ================================================================
        K += 1
        new_oa = cut_gen.generate_oa_cuts(
            relax.x,
            relax.multipliers_qc,
            relax.multipliers_ac,
            iteration=K,
            penalty_multiplier=cfg.penalty_multiplier,
        )
        oa_cuts.extend(new_oa)

        # For MILP: also generate supporting half-spaces
        if cfg.master_type == MasterType.MILP:
            hs = cut_gen.generate_supporting_halfspaces(
                relax.x, relax.multipliers_qc, iteration=K
            )
            oa_cuts.extend(hs)

        ac_count = sum(1 for c in new_oa if c.constraint_type.startswith("AC"))
        qc_count = sum(1 for c in new_oa if c.constraint_type.startswith("QC"))
        log.log_step(
            "Step 2",
            OA_cuts=len(new_oa),
            AC=ac_count,
            QC=qc_count,
        )

        # ================================================================
        # Step 3: First master problem (I=1)
        # ================================================================
        I = 1
        master_res = mip.solve_master(case, model, oa_cuts, integer_cuts, I)

        history.append({
            "step": "Step 3",
            "I": I,
            "obj_master": master_res.obj_value,
            "obj_original": master_res.obj_original,
            "penalty_value": master_res.penalty_value,
            "max_penalty_slack": master_res.max_penalty_slack,
            "master_status": master_res.status,
            "oa_cuts_total": len(oa_cuts),
            "int_cuts_total": len(integer_cuts),
            "master_best_bound": master_res.best_bound,
            "master_relative_gap": master_res.relative_gap,
            "master_node_count": master_res.node_count,
            "master_runtime_seconds": master_res.runtime_seconds,
            "master_solution_count": master_res.solution_count,
            "master_solver_status_code": master_res.solver_status_code,
        })

        if master_res.status == "infeasible":
            log.log_step("Step 3", I=I, status="INFEASIBLE")
            return OAResult(
                status="infeasible",
                best_x=np.zeros(model.vmap.num_x),
                best_y=np.zeros(model.vmap.num_y),
                best_obj=float("inf"),
                iterations=I,
                oag=0.0,
                history=history,
            )
        if master_res.status != "optimal":
            log.log_step("Step 3", I=I, status=master_res.status)
            return OAResult(
                status=master_res.status,
                best_x=np.zeros(model.vmap.num_x),
                best_y=np.zeros(model.vmap.num_y),
                best_obj=float("inf"),
                iterations=I,
                oag=0.0,
                history=history,
            )

        log.log_step(
            "Step 3",
            master_type=cfg.master_type.value,
            I=I,
            obj=f"{master_res.obj_original:.4f}",
            status=master_res.status,
        )

        # Extract y^(1) and generate integer cut
        y_master = np.round(master_res.y).astype(float)
        sol_x[I] = master_res.x
        sol_y[I] = y_master
        sol_master_obj[I] = master_res.obj_original
        sol_penalty_value[I] = master_res.penalty_value
        sol_max_penalty_slack[I] = master_res.max_penalty_slack
        ic = cut_gen.generate_integer_cut(y_master, iteration=I, int_tol=cfg.int_tol)
        integer_cuts.append(ic)

        # ================================================================
        # Main loop: Step 4 ↔ Step 5
        # ================================================================
        while I <= cfg.max_iter:
            # ============================================================
            # Step 4: NLP Subproblem for fixed y^(I)
            # ============================================================
            sub = nlp.solve_subproblem(case, model, y_fixed=sol_y[I])

            if sub.status == "infeasible":
                # NLP infeasible → go to Step 5
                log.log_step("Step 4", I=I, status="NLP infeasible → Step 5")
                history.append({
                    "step": "Step 4",
                    "I": I,
                    "nlp_status": sub.status,
                })
            elif sub.status != "optimal":
                log.log_step("Step 4", I=I, status=sub.status)
                history.append({
                    "step": "Step 4",
                    "I": I,
                    "nlp_status": sub.status,
                })
                if best_sol_idx >= 0:
                    best_master_obj = sol_master_obj.get(best_sol_idx)
                    oag = compute_oag(sol_obj[best_sol_idx], best_master_obj)
                    result = OAResult(
                        status="feasible",
                        best_x=sol_x[best_sol_idx],
                        best_y=sol_y[best_sol_idx],
                        best_obj=sol_obj[best_sol_idx],
                        iterations=I,
                        oag=oag,
                        best_master_obj=best_master_obj,
                        penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                        max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                        diagnostics=compute_solution_diagnostics(
                            case,
                            model,
                            sol_x[best_sol_idx],
                            sol_y[best_sol_idx],
                            master_obj=best_master_obj,
                            nlp_obj=sol_obj[best_sol_idx],
                            penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                            max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                        ).to_dict(),
                        history=history,
                    )
                    log.log_result(result)
                    return result
                return OAResult(
                    status=sub.status,
                    best_x=np.zeros(model.vmap.num_x),
                    best_y=np.zeros(model.vmap.num_y),
                    best_obj=float("inf"),
                    iterations=I,
                    oag=0.0,
                    history=history,
                )
            else:
                z_new = sub.obj_value

                history.append({
                    "step": "Step 4",
                    "I": I,
                    "obj_nlp": z_new,
                    "obj_master_for_y": sol_master_obj.get(I),
                    "oag_current": compute_oag(z_new, sol_master_obj.get(I, z_new)),
                    "nlp_status": sub.status,
                })

                log.log_step(
                    "Step 4",
                    I=I,
                    obj=f"{z_new:.4f}",
                    z_old=f"{z_old:.4f}",
                )

                if z_new >= z_old:
                    # Convergence: objective did not improve
                    best_master_obj = sol_master_obj.get(best_sol_idx)
                    oag = compute_oag(sol_obj[best_sol_idx], best_master_obj)
                    status = "optimal" if oag <= cfg.oag_tol else "feasible"
                    log.log_step(
                        "Step 4",
                        note="z_new >= z_old → STOP",
                        OAG=f"{oag:.4f}%",
                    )
                    result = OAResult(
                        status=status,
                        best_x=sol_x[best_sol_idx],
                        best_y=sol_y[best_sol_idx],
                        best_obj=sol_obj[best_sol_idx],
                        iterations=I,
                        oag=oag,
                        best_master_obj=best_master_obj,
                        penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                        max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                        diagnostics=compute_solution_diagnostics(
                            case,
                            model,
                            sol_x[best_sol_idx],
                            sol_y[best_sol_idx],
                            master_obj=best_master_obj,
                            nlp_obj=sol_obj[best_sol_idx],
                            penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                            max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                        ).to_dict(),
                        history=history,
                    )
                    log.log_result(result)
                    return result

                # Improvement found
                z_old = z_new
                best_sol_idx = I
                sol_x[I] = sub.x
                sol_obj[I] = z_new

                # Generate new OA cuts from subproblem solution
                K += 1
                new_oa = cut_gen.generate_oa_cuts(
                    sub.x,
                    sub.multipliers_qc,
                    sub.multipliers_ac,
                    iteration=K,
                    penalty_multiplier=cfg.penalty_multiplier,
                )
                oa_cuts.extend(new_oa)

                if cfg.master_type == MasterType.MILP:
                    hs = cut_gen.generate_supporting_halfspaces(
                        sub.x, sub.multipliers_qc, iteration=K
                    )
                    oa_cuts.extend(hs)

            # ============================================================
            # Step 5: Enhanced master problem (I ← I+1)
            # ============================================================
            I += 1
            if I > cfg.max_iter:
                break

            master_res = mip.solve_master(
                case, model, oa_cuts, integer_cuts, I
            )

            history.append({
                "step": "Step 5",
                "I": I,
                "obj_master": master_res.obj_value,
                "obj_original": master_res.obj_original,
                "penalty_value": master_res.penalty_value,
                "max_penalty_slack": master_res.max_penalty_slack,
                "master_status": master_res.status,
                "oa_cuts_total": len(oa_cuts),
                "int_cuts_total": len(integer_cuts),
                "master_best_bound": master_res.best_bound,
                "master_relative_gap": master_res.relative_gap,
                "master_node_count": master_res.node_count,
                "master_runtime_seconds": master_res.runtime_seconds,
                "master_solution_count": master_res.solution_count,
                "master_solver_status_code": master_res.solver_status_code,
            })

            if master_res.status != "optimal":
                # Only an optimal master has a certified y^(I) for the next NLP
                # subproblem. Return the best verified NLP solution, if one
                # exists, without pretending the failed master was conclusive.
                status_label = (
                    "INFEASIBLE" if master_res.status == "infeasible"
                    else master_res.status
                )
                log.log_step("Step 5", I=I, status=status_label)
                if best_sol_idx >= 0:
                    best_master_obj = sol_master_obj.get(best_sol_idx)
                    oag = compute_oag(sol_obj[best_sol_idx], best_master_obj)
                    status = "optimal" if (
                        master_res.status == "infeasible" and oag <= cfg.oag_tol
                    ) else "feasible"
                    result = OAResult(
                        status=status,
                        best_x=sol_x[best_sol_idx],
                        best_y=sol_y[best_sol_idx],
                        best_obj=sol_obj[best_sol_idx],
                        iterations=I,
                        oag=oag,
                        best_master_obj=best_master_obj,
                        penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                        max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                        diagnostics=compute_solution_diagnostics(
                            case,
                            model,
                            sol_x[best_sol_idx],
                            sol_y[best_sol_idx],
                            master_obj=best_master_obj,
                            nlp_obj=sol_obj[best_sol_idx],
                            penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                            max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                        ).to_dict(),
                        history=history,
                    )
                    log.log_result(result)
                    return result
                return OAResult(
                    status=master_res.status,
                    best_x=np.zeros(model.vmap.num_x),
                    best_y=np.zeros(model.vmap.num_y),
                    best_obj=float("inf"),
                    iterations=I,
                    oag=0.0,
                    history=history,
                )

            log.log_step(
                "Step 5",
                master_type=cfg.master_type.value,
                I=I,
                obj=f"{master_res.obj_original:.4f}",
                status=master_res.status,
            )

            # Extract y^(I) and add integer cut
            y_master = np.round(master_res.y).astype(float)
            sol_x[I] = master_res.x
            sol_y[I] = y_master
            sol_master_obj[I] = master_res.obj_original
            sol_penalty_value[I] = master_res.penalty_value
            sol_max_penalty_slack[I] = master_res.max_penalty_slack
            ic = cut_gen.generate_integer_cut(
                y_master, iteration=I, int_tol=cfg.int_tol
            )
            integer_cuts.append(ic)

            # → back to Step 4

        # ================================================================
        # Max iterations reached
        # ================================================================
        if best_sol_idx >= 0:
            best_master_obj = sol_master_obj.get(best_sol_idx)
            oag = compute_oag(sol_obj[best_sol_idx], best_master_obj)
            status = "optimal" if oag <= cfg.oag_tol else "feasible"
            result = OAResult(
                status=status,
                best_x=sol_x[best_sol_idx],
                best_y=sol_y[best_sol_idx],
                best_obj=sol_obj[best_sol_idx],
                iterations=I,
                oag=oag,
                best_master_obj=best_master_obj,
                penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                diagnostics=compute_solution_diagnostics(
                    case,
                    model,
                    sol_x[best_sol_idx],
                    sol_y[best_sol_idx],
                    master_obj=best_master_obj,
                    nlp_obj=sol_obj[best_sol_idx],
                    penalty_value=sol_penalty_value.get(best_sol_idx, 0.0),
                    max_penalty_slack=sol_max_penalty_slack.get(best_sol_idx, 0.0),
                ).to_dict(),
                history=history,
            )
        else:
            result = OAResult(
                status="max_iter",
                best_x=np.zeros(model.vmap.num_x),
                best_y=np.zeros(model.vmap.num_y),
                best_obj=float("inf"),
                iterations=I,
                oag=0.0,
                history=history,
            )
        log.log_result(result)
        return result
