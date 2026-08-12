"""MIP solver abstract base class and result data structure."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from src.cut_generator import IntegerCut, OACut
    from src.model_builder import ModelData
    from src.power_system_model import PowerSystemCase


@dataclass
class MIPResult:
    """Result of a master MIP solve.

    Attributes
    ----------
    status : str
        'optimal', 'infeasible', or 'error'.
    x : np.ndarray
        Continuous variable solution (num_x,).
    y : np.ndarray
        Discrete variable solution (num_y,).
    obj_value : float
        Total objective including penalty terms.
    obj_original : float
        Objective without penalty terms (sum of c_i).
    penalty_value : float
        Objective contribution from OA penalty slacks.
    max_penalty_slack : float
        Maximum slack value used by an OA cut.
    """

    status: str
    x: np.ndarray
    y: np.ndarray
    obj_value: float
    obj_original: float
    penalty_value: float = 0.0
    max_penalty_slack: float = 0.0
    best_bound: float = float("-inf")
    relative_gap: float = float("inf")
    node_count: float = 0.0
    runtime_seconds: float = 0.0
    solution_count: int = 0
    solver_status_code: int = -1


class MIPSolver(ABC):
    """Abstract interface for master MIP solvers."""

    @abstractmethod
    def solve_master(
        self,
        case: "PowerSystemCase",
        model: "ModelData",
        oa_cuts: list["OACut"],
        integer_cuts: list["IntegerCut"],
        iteration: int,
    ) -> MIPResult:
        """Solve the master MISOCP or MILP problem."""
