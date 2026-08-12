"""OA solver configuration and parameter management."""

from dataclasses import dataclass, field
from enum import Enum


class MasterType(Enum):
    """Master problem formulation type."""
    MISOCP = "misocp"
    MILP = "milp"


@dataclass
class OAConfig:
    """Configuration for the OA algorithm.

    Attributes:
        master_type: MISOCP or MILP master problem.
        max_iter: Maximum OA iterations.
        oag_tol: OA Gap tolerance (%) to declare optimal.
        int_tol: Tolerance for checking integrality of y variables.
        penalty_multiplier: Multiplier for penalty weights (w = mult * |lambda|).
        perspective_points: Number of sampling points for perspective cuts.
        poly_param: Parameter p for polyhedral approx (2^p sides).  MILP only.
        pmin_fraction: Fraction of Pmax used as Pmin (paper: 0.2).
        gurobi_mipgap: Gurobi MIPGap tolerance.
        gurobi_timelimit: Gurobi time limit in seconds.
        ipopt_tol: IPOPT convergence tolerance.
        verbose: Enable verbose logging.
    """
    master_type: MasterType = MasterType.MISOCP
    max_iter: int = 20
    oag_tol: float = 0.01        # percent
    int_tol: float = 1e-5
    penalty_multiplier: float = 100.0
    perspective_points: int = 5
    poly_param: int = 10          # 2^10 = 1024 sides
    pmin_fraction: float = 0.2
    gurobi_mipgap: float = 1e-5  # 0.001%
    gurobi_timelimit: float = 600.0
    gurobi_threads: int = 0       # 0 lets Gurobi choose automatically
    ipopt_tol: float = 1e-8
    verbose: bool = False
