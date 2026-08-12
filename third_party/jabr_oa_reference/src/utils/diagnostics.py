"""Solution diagnostics and switching summaries for OA results."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING

import numpy as np

from src.nlp_solver.ipopt_adapter import _Callbacks, _ProblemData

if TYPE_CHECKING:
    from src.model_builder import ModelData
    from src.power_system_model import PowerSystemCase


@dataclass
class SwitchingSummary:
    """Counts and selected levels for discrete switching variables."""

    generators_off: int
    capacitors_connected: int
    inductors_connected: int
    alpha: list[float]
    capacitor_levels: list[float]
    inductor_levels: list[float]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SolutionDiagnostics:
    """Numerical residuals explaining an OA solution."""

    max_p_balance: float
    max_q_balance: float
    max_qc_residual: float
    max_ac_residual: float
    max_gen_bound_violation: float
    max_shunt_violation: float
    max_binary_violation: float
    master_obj: float | None = None
    nlp_obj: float | None = None
    objective_gap: float | None = None
    quadratic_cost: float | None = None
    cost_model_gap: float | None = None
    penalty_value: float = 0.0
    max_penalty_slack: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def summarize_switching(
    case: "PowerSystemCase", model: "ModelData", y: np.ndarray, tol: float = 0.5
) -> SwitchingSummary:
    """Summarize generator and shunt switching decisions.

    For switched shunts, the paper's beta/gamma convention selects the level
    whose binary indicator is zero. Capacitor level 0 is off; inductor level 0
    is the final level in the parsed ascending list.
    """
    vm = model.vmap

    alpha = [float(y[vm.alpha_idx(g)]) for g in range(vm.G)]
    generators_off = sum(1 for val in alpha if val < tol)

    capacitor_levels: list[float] = []
    beta_start = 0
    for cap in case.capacitors:
        beta = y[vm.beta_offset + beta_start: vm.beta_offset + beta_start + cap.num_levels]
        selected = int(np.argmin(beta)) if cap.num_levels else 0
        level = cap.levels[selected] if cap.num_levels else 0.0
        capacitor_levels.append(float(level))
        beta_start += cap.num_levels

    inductor_levels: list[float] = []
    gamma_start = 0
    for ind in case.inductors:
        gamma = y[
            vm.gamma_offset + gamma_start:
            vm.gamma_offset + gamma_start + ind.num_levels
        ]
        selected = int(np.argmin(gamma)) if ind.num_levels else 0
        level = ind.levels[selected] if ind.num_levels else 0.0
        inductor_levels.append(float(level))
        gamma_start += ind.num_levels

    return SwitchingSummary(
        generators_off=generators_off,
        capacitors_connected=sum(1 for level in capacitor_levels if abs(level) > 1e-9),
        inductors_connected=sum(1 for level in inductor_levels if abs(level) > 1e-9),
        alpha=alpha,
        capacitor_levels=capacitor_levels,
        inductor_levels=inductor_levels,
    )


def compute_solution_diagnostics(
    case: "PowerSystemCase",
    model: "ModelData",
    x: np.ndarray,
    y: np.ndarray,
    *,
    master_obj: float | None = None,
    nlp_obj: float | None = None,
    penalty_value: float = 0.0,
    max_penalty_slack: float = 0.0,
) -> SolutionDiagnostics:
    """Compute residuals for an x/y solution."""
    pd = _ProblemData(
        case,
        model,
        model.vmap.num_x,
        perspective_points=getattr(model, "perspective_points", 5),
    )
    callbacks = _Callbacks(
        pd,
        np.array([], dtype=np.int32),
        np.array([], dtype=np.int32),
        np.array([], dtype=np.int32),
        np.array([], dtype=np.int32),
        exact_quadratic_objective=True,
    )
    z = np.concatenate([x, y])
    c = callbacks.constraints(z)

    gen_start = pd.gp_lb_off
    gen_end = pd.gq_ub_off + pd.G
    gen_violation = _max_negative_violation(c[gen_start:gen_end])

    shunt_parts = []
    if pd.C:
        shunt_parts.append(np.abs(c[pd.cap_sos1_off:pd.cap_sos1_off + pd.C]))
    if pd.L_count:
        shunt_parts.append(np.abs(c[pd.ind_sos1_off:pd.ind_sos1_off + pd.L_count]))
    if pd.total_beta:
        shunt_parts.append(_negative_violations(c[pd.cap_sw_lb_off:pd.cap_sw_ub_off + pd.total_beta]))
    if pd.total_gamma:
        shunt_parts.append(_negative_violations(c[pd.ind_sw_lb_off:pd.ind_sw_ub_off + pd.total_gamma]))
    shunt_violation = max((float(np.max(part)) for part in shunt_parts if len(part)), default=0.0)

    objective_gap = None
    if master_obj is not None and nlp_obj is not None:
        objective_gap = float(nlp_obj - master_obj)

    quadratic_cost = _quadratic_generation_cost(case, model, x, y)
    canonical_cost = sum(float(x[model.vmap.ci_idx(g)]) for g in range(model.vmap.G))

    return SolutionDiagnostics(
        max_p_balance=max(
            _max_abs(c[pd.pbp_off:pd.pbp_off + pd.N]),
            _max_abs(c[pd.pinj_off:pd.pinj_off + pd.N]),
        ),
        max_q_balance=max(
            _max_abs(c[pd.pbq_off:pd.pbq_off + pd.N]),
            _max_abs(c[pd.qinj_off:pd.qinj_off + pd.N]),
        ),
        max_qc_residual=_max_abs(c[pd.qc_off:pd.qc_off + pd.E]),
        max_ac_residual=_max_abs(c[pd.ac_off:pd.ac_off + pd.E]),
        max_gen_bound_violation=gen_violation,
        max_shunt_violation=shunt_violation,
        max_binary_violation=_binary_violation(y),
        master_obj=None if master_obj is None else float(master_obj),
        nlp_obj=None if nlp_obj is None else float(nlp_obj),
        objective_gap=objective_gap,
        quadratic_cost=quadratic_cost,
        cost_model_gap=quadratic_cost - canonical_cost,
        penalty_value=float(penalty_value),
        max_penalty_slack=float(max_penalty_slack),
    )


def _max_abs(values: np.ndarray) -> float:
    return 0.0 if len(values) == 0 else float(np.max(np.abs(values)))


def _negative_violations(values: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, -values)


def _max_negative_violation(values: np.ndarray) -> float:
    return 0.0 if len(values) == 0 else float(np.max(_negative_violations(values)))


def _binary_violation(y: np.ndarray) -> float:
    if len(y) == 0:
        return 0.0
    return float(np.max(np.minimum(np.abs(y), np.abs(y - 1.0))))


def _quadratic_generation_cost(
    case: "PowerSystemCase", model: "ModelData", x: np.ndarray, y: np.ndarray
) -> float:
    """Evaluate the original quadratic generation-cost expression (6).

    The OA implementation optimizes the canonical c_i variables from the
    perspective-cut model. This diagnostic keeps the original quadratic cost
    visible, so reported results can explain the approximation gap caused by
    using a finite number of perspective cuts.
    """
    vm = model.vmap
    total = 0.0
    for g, gen in enumerate(case.generators):
        Pg_mw = float(x[vm.Pg_idx(g)] * case.base_mva)
        alpha = float(y[vm.alpha_idx(g)])
        total += gen.c0 * alpha + gen.c1 * Pg_mw + gen.c2 * Pg_mw * Pg_mw
    return float(total)
