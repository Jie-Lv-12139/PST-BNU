"""NLP solver abstract base class and result data structure."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np

from src.power_system_model import PowerSystemCase


@dataclass
class NLPResult:
    """Result of an NLP solve (relaxation or subproblem).

    Attributes
    ----------
    status : str
        'optimal', 'infeasible', or 'error'.
    x : np.ndarray
        Continuous variable solution vector (num_x,).
    y : np.ndarray
        Discrete variable solution vector (num_y,).
        For relaxation: continuous values in [0,1].
        For subproblem: the fixed input values.
    obj_value : float
        Objective function value at the solution.
    multipliers_qc : np.ndarray
        Lagrange multipliers for QC constraints (E,).
    multipliers_ac : np.ndarray
        Lagrange multipliers for AC constraints (E,).
    multipliers_lc : np.ndarray
        Lagrange multipliers for linear constraints.
    """

    status: str
    x: np.ndarray
    y: np.ndarray
    obj_value: float
    multipliers_qc: np.ndarray
    multipliers_ac: np.ndarray
    multipliers_lc: np.ndarray


class NLPSolver(ABC):
    """Abstract interface for NLP solvers used in the OA algorithm."""

    @abstractmethod
    def solve_relaxation(
        self, case: PowerSystemCase, model: "ModelData"
    ) -> NLPResult:
        """Solve the NLP relaxation (binary variables relaxed to [0,1]).

        This is Step 1 of the OA algorithm.
        """

    @abstractmethod
    def solve_subproblem(
        self, case: PowerSystemCase, model: "ModelData", y_fixed: np.ndarray
    ) -> NLPResult:
        """Solve the NLP subproblem with discrete variables fixed.

        This is Step 4 of the OA algorithm.
        """
