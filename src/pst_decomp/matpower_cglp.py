from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from scipy.optimize import linprog

from .luo_mehrotra_decomposition import FirstStageRegion, ScenarioCut, ScenarioNodeCut


@dataclass(frozen=True)
class MatpowerCGLPCertificate:
    node_id: str
    sigma_multipliers: tuple[float, ...]
    gamma_multipliers: tuple[float, ...]
    max_residual: float


@dataclass(frozen=True)
class MatpowerCGLPResult:
    scenario_cut: ScenarioCut
    certificates: tuple[MatpowerCGLPCertificate, ...]
    max_certificate_residual: float


def one_hot_region(width: int) -> FirstStageRegion:
    if width <= 0:
        raise ValueError("one-hot region width must be positive")
    ones = tuple(1.0 for _ in range(width))
    return FirstStageRegion((ones, tuple(-value for value in ones)), (1.0, -1.0))


def fixed_selector_region(width: int, selected_index: int) -> FirstStageRegion:
    if selected_index < 0 or selected_index >= width:
        raise ValueError("selected index is outside the one-hot region")
    fixed = tuple(1.0 if idx == selected_index else 0.0 for idx in range(width))
    base = one_hot_region(width)
    return FirstStageRegion(
        base.f_matrix + (fixed, tuple(-value for value in fixed)),
        base.a_vector + (1.0, -1.0),
    )


def selector_complement_region(width: int, selected_index: int) -> FirstStageRegion:
    if selected_index < 0 or selected_index >= width:
        raise ValueError("selected index is outside the one-hot region")
    base = one_hot_region(width)
    exclusion = tuple(-1.0 if idx == selected_index else 0.0 for idx in range(width))
    return FirstStageRegion(base.f_matrix + (exclusion,), base.a_vector + (0.0,))


def solve_matpower_local_cglp(
    *,
    scenario: str,
    y_current: Sequence[int | float],
    node_cuts: Sequence[ScenarioNodeCut],
    node_regions: Sequence[FirstStageRegion],
) -> MatpowerCGLPResult:
    if len(node_cuts) != len(node_regions) or not node_cuts:
        raise ValueError("CGLP node cuts and regions must be nonempty and aligned")
    y = tuple(float(value) for value in y_current)
    y_dim = len(y)
    if any(region.y_dim != y_dim for region in node_regions):
        raise ValueError("CGLP regions must share the master dimension")
    if any(len(node.coefficients) != y_dim for node in node_cuts):
        raise ValueError("CGLP node-cut width mismatch")

    zeta_index = y_dim
    offsets: tuple[tuple[int, int], ...] = ()
    total_variables = y_dim + 1
    for region in node_regions:
        sigma_start = total_variables
        gamma_start = sigma_start + region.row_count
        offsets += ((sigma_start, gamma_start),)
        total_variables = gamma_start + y_dim

    objective = [0.0] * total_variables
    for index, value in enumerate(y):
        objective[index] = -value
    objective[zeta_index] = -1.0
    rows: list[list[float]] = []
    rhs: list[float] = []
    for node, region, (sigma_start, gamma_start) in zip(node_cuts, node_regions, offsets):
        for column in range(y_dim):
            row = [0.0] * total_variables
            row[column] = 1.0
            for row_index, f_row in enumerate(region.f_matrix):
                row[sigma_start + row_index] = f_row[column]
            row[gamma_start + column] = -1.0
            rows.append(row)
            rhs.append(node.coefficients[column])
        row = [0.0] * total_variables
        row[zeta_index] = 1.0
        for row_index, a_value in enumerate(region.a_vector):
            row[sigma_start + row_index] = -a_value
        for column in range(y_dim):
            row[gamma_start + column] = 1.0
        rows.append(row)
        rhs.append(node.constant)

    bounds = [(None, None)] * (y_dim + 1) + [
        (0.0, None)
        for _ in range(total_variables - y_dim - 1)
    ]
    result = linprog(c=objective, A_ub=rows, b_ub=rhs, bounds=bounds, method="highs")
    if not result.success:
        raise ValueError(f"local CGLP solve failed for {scenario}: {result.message}")
    cut = ScenarioCut(
        scenario=scenario,
        coefficients=_clean_tuple(result.x[:y_dim]),
        constant=_clean_float(result.x[zeta_index]),
        leaf_count=len(node_cuts),
        cglp_objective=float(-result.fun),
        node_ids=tuple(node.leaf_id for node in node_cuts),
    )
    certificates = tuple(
        _certificate(cut, node, region, result.x, sigma_start, gamma_start)
        for node, region, (sigma_start, gamma_start) in zip(node_cuts, node_regions, offsets)
    )
    return MatpowerCGLPResult(
        scenario_cut=cut,
        certificates=certificates,
        max_certificate_residual=max(
            (certificate.max_residual for certificate in certificates),
            default=float("inf"),
        ),
    )


def _certificate(cut, node, region, solution, sigma_start, gamma_start):
    y_dim = len(cut.coefficients)
    sigma = tuple(float(value) for value in solution[sigma_start:gamma_start])
    gamma = tuple(float(value) for value in solution[gamma_start:gamma_start + y_dim])
    residuals = tuple(
        cut.coefficients[column]
        + sum(f_row[column] * value for f_row, value in zip(region.f_matrix, sigma))
        - gamma[column]
        - node.coefficients[column]
        for column in range(y_dim)
    )
    constant_residual = (
        cut.constant
        - sum(value * multiplier for value, multiplier in zip(region.a_vector, sigma))
        + sum(gamma)
        - node.constant
    )
    feasibility_residuals = residuals + (constant_residual,) + tuple(-value for value in sigma + gamma)
    return MatpowerCGLPCertificate(
        node_id=node.leaf_id,
        sigma_multipliers=sigma,
        gamma_multipliers=gamma,
        max_residual=max((max(0.0, value) for value in feasibility_residuals), default=0.0),
    )


def _clean_float(value: float, tolerance: float = 1e-9) -> float:
    return 0.0 if abs(float(value)) <= tolerance else float(value)


def _clean_tuple(values, tolerance: float = 1e-9) -> tuple[float, ...]:
    return tuple(_clean_float(value, tolerance) for value in values)
