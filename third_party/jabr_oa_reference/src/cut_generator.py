"""OA cut and integer cut generation for the Outer Approximation algorithm.

Implements formulas (46)-(48), (66)-(68) for OA cuts and (59)-(60),
(79)-(80) for integer cuts from Jabr 2025.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from src.model_builder import ModelData


@dataclass
class OACut:
    """A single OA linearization cut.

    The cut has the form:  sum(x_coef[i] * x[i]) <= rhs + slack
    where slack >= 0 is a penalty variable with the given weight in the objective.

    For AC- cuts the direction is >= so the constraint is stored as
    sum(-x_coef[i] * x[i]) <= -rhs + slack  (i.e. we negate to <=).
    Actually, we always store the cut in the canonical form:
        sum(x_coef[i] * x[i]) <= rhs   (+ slack on the RHS)
    """

    iteration: int
    constraint_type: str      # 'QC+', 'AC-', 'AC+'
    branch_idx: int
    x_coef: dict[int, float]  # variable_index -> coefficient
    rhs: float
    weight: float             # penalty weight for the slack variable


@dataclass
class IntegerCut:
    """Integer cut to exclude a known binary solution.

    sum_{j in B1} y_j - sum_{j in B0} y_j <= |B1| - 1
    """

    iteration: int
    B1: set[int] = field(default_factory=set)
    B0: set[int] = field(default_factory=set)


class CutGenerator:
    """Generates OA cuts and integer cuts from NLP solutions."""

    def __init__(self, model: "ModelData") -> None:
        self._model = model
        self._vmap = model.vmap
        case = model.case
        self._E = self._vmap.E
        self._br_from = [br.from_bus for br in case.branches]
        self._br_to = [br.to_bus for br in case.branches]

        # Branch electrical data (same computation as _ProblemData)
        self._branch_tap_sq = np.ones(self._E)
        self._branch_shift = np.zeros(self._E)
        for br in case.branches:
            tap = br.tap if br.tap != 0.0 else 1.0
            self._branch_tap_sq[br.idx] = tap * tap
            self._branch_shift[br.idx] = np.deg2rad(br.shift)

    # ------------------------------------------------------------------ #
    # OA Cuts
    # ------------------------------------------------------------------ #

    def generate_oa_cuts(
        self,
        x_sol: np.ndarray,
        mult_qc: np.ndarray,
        mult_ac: np.ndarray,
        iteration: int,
        penalty_multiplier: float = 100.0,
    ) -> list[OACut]:
        """Generate OA cuts from an NLP solution point.

        For each branch:
        - QC+ cut if mult_qc[e] > 0  (eq.48/68)
        - AC- cut if mult_ac[e] < 0  (eq.46/66)
        - AC+ cut if mult_ac[e] > 0  (eq.47/67)
        """
        vm = self._vmap
        cuts: list[OACut] = []

        for e in range(self._E):
            i_bus = self._br_from[e]
            j_bus = self._br_to[e]

            ui = x_sol[vm.u_idx(i_bus)]
            uj = x_sol[vm.u_idx(j_bus)]
            R = x_sol[vm.R_idx(e)]
            T = x_sol[vm.T_idx(e)]
            tap_sq = self._branch_tap_sq[e]

            # --- QC constraint ---
            # g_e(x) = 2*ui*uj / tap_sq - R^2 - T^2
            lam_qc = mult_qc[e]
            if lam_qc > 0:
                # Gradient of g_e
                dg_dui = 2.0 * uj / tap_sq
                dg_duj = 2.0 * ui / tap_sq
                dg_dR = -2.0 * R
                dg_dT = -2.0 * T

                g_val = 2.0 * ui * uj / tap_sq - R * R - T * T

                # Cut: g(x*) + grad(g)^T (x - x*) <= 0
                # => grad(g)^T x <= grad(g)^T x* - g(x*)
                x_coef: dict[int, float] = {}
                x_coef[vm.u_idx(i_bus)] = dg_dui
                x_coef[vm.u_idx(j_bus)] = x_coef.get(vm.u_idx(j_bus), 0.0) + dg_duj
                x_coef[vm.R_idx(e)] = dg_dR
                x_coef[vm.T_idx(e)] = dg_dT

                grad_dot_xstar = (
                    dg_dui * ui + dg_duj * uj + dg_dR * R + dg_dT * T
                )
                rhs = grad_dot_xstar - g_val

                cuts.append(OACut(
                    iteration=iteration,
                    constraint_type="QC+",
                    branch_idx=e,
                    x_coef=x_coef,
                    rhs=rhs,
                    weight=penalty_multiplier * abs(lam_qc),
                ))

            # --- AC constraint ---
            # h_e(x) = -theta_i + theta_j + shift_e + atan2(T, R)
            ti = x_sol[vm.theta_idx(i_bus)]
            tj = x_sol[vm.theta_idx(j_bus)]
            shift = self._branch_shift[e]

            denom = R * R + T * T + 1e-12
            dh_dti = -1.0
            dh_dtj = 1.0
            dh_dR = -T / denom
            dh_dT = R / denom

            h_val = -ti + tj + shift + np.arctan2(T, R)

            lam_ac = mult_ac[e]

            if lam_ac < 0:
                # AC- cut: h(x*) + grad(h)^T (x - x*) >= 0
                # => -grad(h)^T x <= -grad(h)^T x* + h(x*)
                x_coef_ac: dict[int, float] = {}
                x_coef_ac[vm.theta_idx(i_bus)] = -dh_dti
                x_coef_ac[vm.theta_idx(j_bus)] = -dh_dtj
                x_coef_ac[vm.R_idx(e)] = x_coef_ac.get(vm.R_idx(e), 0.0) - dh_dR
                x_coef_ac[vm.T_idx(e)] = x_coef_ac.get(vm.T_idx(e), 0.0) - dh_dT

                grad_dot_xstar_ac = (
                    dh_dti * ti + dh_dtj * tj + dh_dR * R + dh_dT * T
                )
                rhs_ac = -grad_dot_xstar_ac + h_val

                cuts.append(OACut(
                    iteration=iteration,
                    constraint_type="AC-",
                    branch_idx=e,
                    x_coef=x_coef_ac,
                    rhs=rhs_ac,
                    weight=penalty_multiplier * abs(lam_ac),
                ))

            elif lam_ac > 0:
                # AC+ cut: h(x*) + grad(h)^T (x - x*) <= 0
                # => grad(h)^T x <= grad(h)^T x* - h(x*)
                x_coef_ac2: dict[int, float] = {}
                x_coef_ac2[vm.theta_idx(i_bus)] = dh_dti
                x_coef_ac2[vm.theta_idx(j_bus)] = dh_dtj
                x_coef_ac2[vm.R_idx(e)] = x_coef_ac2.get(vm.R_idx(e), 0.0) + dh_dR
                x_coef_ac2[vm.T_idx(e)] = x_coef_ac2.get(vm.T_idx(e), 0.0) + dh_dT

                grad_dot_xstar_ac2 = (
                    dh_dti * ti + dh_dtj * tj + dh_dR * R + dh_dT * T
                )
                rhs_ac2 = grad_dot_xstar_ac2 - h_val

                cuts.append(OACut(
                    iteration=iteration,
                    constraint_type="AC+",
                    branch_idx=e,
                    x_coef=x_coef_ac2,
                    rhs=rhs_ac2,
                    weight=penalty_multiplier * abs(lam_ac),
                ))

        return cuts

    # ------------------------------------------------------------------ #
    # Supporting half-spaces (for MILP, eq.82)
    # ------------------------------------------------------------------ #

    def generate_supporting_halfspaces(
        self,
        x_sol: np.ndarray,
        mult_qc: np.ndarray,
        iteration: int,
    ) -> list[OACut]:
        """Generate supporting half-spaces for QC- branches (MILP only).

        For branches where mult_qc[e] <= 0:
          u_i* u_j + u_j* u_i - R_e* R_e - T_e* T_e >= 0  (eq.82)

        These are valid cuts (no slack needed).
        """
        vm = self._vmap
        cuts: list[OACut] = []

        for e in range(self._E):
            if mult_qc[e] > 0:
                continue  # Only for QC- (non-positive multiplier)

            i_bus = self._br_from[e]
            j_bus = self._br_to[e]

            ui = x_sol[vm.u_idx(i_bus)]
            uj = x_sol[vm.u_idx(j_bus)]
            R = x_sol[vm.R_idx(e)]
            T = x_sol[vm.T_idx(e)]
            tap_sq = self._branch_tap_sq[e]

            # (u_j*/|tau|^2) u_i + (u_i*/|tau|^2) u_j - R_e* R_e - T_e* T_e >= 0
            # => R_e* R_e + T_e* T_e - (u_j*/|tau|^2) u_i - (u_i*/|tau|^2) u_j <= 0
            # Store as: coef^T x <= rhs  with rhs = 0
            x_coef: dict[int, float] = {}
            x_coef[vm.R_idx(e)] = R
            x_coef[vm.T_idx(e)] = T
            # Note: u_i and u_j may be the same bus for self-loops (unlikely)
            x_coef[vm.u_idx(i_bus)] = -uj / tap_sq
            x_coef[vm.u_idx(j_bus)] = (
                x_coef.get(vm.u_idx(j_bus), 0.0) - ui / tap_sq
            )

            cuts.append(OACut(
                iteration=iteration,
                constraint_type="QC-HS",
                branch_idx=e,
                x_coef=x_coef,
                rhs=0.0,
                weight=0.0,  # No slack needed
            ))

        return cuts

    # ------------------------------------------------------------------ #
    # Integer Cuts
    # ------------------------------------------------------------------ #

    def generate_integer_cut(
        self,
        y_sol: np.ndarray,
        iteration: int,
        int_tol: float = 1e-5,
    ) -> IntegerCut:
        """Generate an integer cut excluding the current binary solution.

        B1 = {j : y_j >= 1 - tol}
        B0 = {j : y_j <= tol}
        Cut: sum_{j in B1} y_j - sum_{j in B0} y_j <= |B1| - 1
        """
        B1: set[int] = set()
        B0: set[int] = set()

        for j in range(len(y_sol)):
            if y_sol[j] >= 1.0 - int_tol:
                B1.add(j)
            elif y_sol[j] <= int_tol:
                B0.add(j)

        return IntegerCut(iteration=iteration, B1=B1, B0=B0)
