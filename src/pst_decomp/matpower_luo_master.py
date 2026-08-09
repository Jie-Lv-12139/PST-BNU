from __future__ import annotations

import math
import operator
from dataclasses import dataclass
from math import inf
from typing import Sequence

import highspy
from scipy.optimize import Bounds as ScipyBounds
from scipy.optimize import LinearConstraint, milp


DEFAULT_MAX_WALL_SECONDS = 1800.0
MASTER_SELECTOR_DECODE_TOLERANCE = 1e-5


@dataclass(frozen=True)
class MatpowerMasterCut:
    coefficients: tuple[float, ...]
    constant: float
    source: str
    selected_tap_vector: tuple[int, ...] | None
    scenario_names: tuple[str, ...]
    probabilities: tuple[float, ...]
    cglp_certificate_count: int
    max_cglp_certificate_residual: float
    raw_dual_row_count: int
    missing_dual_row_count: int

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("master cut y width mismatch")
        return float(
            self.constant
            + sum(
                coefficient * float(value)
                for coefficient, value in zip(self.coefficients, y)
            )
        )


@dataclass(frozen=True)
class MatpowerMasterFeasibilityCut:
    """Globally valid selector-space feasibility condition ``phi(y) <= 0``."""

    coefficients: tuple[float, ...]
    constant: float
    source: str
    selected_tap_vector: tuple[int, ...]
    scenario_name: str
    primal_slack: float
    dual_objective: float
    dual_objective_gap: float
    dual_relative_gap: float
    anchor_margin: float
    numerical_profile: str
    certificate_kind: str = "conic_dual"
    certified_completion_count: int = 0
    excluded_pure_selector_count: int = 0
    support_literal_count: int = 0

    def value(self, y: Sequence[int | float]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("master feasibility cut y width mismatch")
        return float(
            self.constant
            + sum(
                coefficient * float(value)
                for coefficient, value in zip(self.coefficients, y)
            )
        )


@dataclass(frozen=True)
class MatpowerMasterSolution:
    status: str
    selected_tap_vector: tuple[int, ...]
    y: tuple[int, ...]
    eta: float
    lower_bound: float
    active_cut_count: int
    max_cut_violation: float


class FactorizedMasterWorkspace:
    def __init__(self, study, global_floor: float) -> None:
        self.study = study
        self.layout = study.selector_layout
        self.global_floor = float(global_floor)
        if not math.isfinite(self.global_floor):
            raise ValueError("master global floor must be finite")

        self._model = highspy.Highs()
        self._model.setOptionValue("output_flag", False)
        self._model.setOptionValue("threads", 1)
        self._model.setOptionValue("mip_rel_gap", 0.0)
        self._model.setOptionValue("mip_abs_gap", 0.0)
        self._y = self._model.addVariables(
            self.layout.width,
            lb=0.0,
            ub=1.0,
            obj=0.0,
            type=highspy.HighsVarType.kInteger,
            out_array=True,
        )
        self._eta = self._model.addVariable(
            lb=self.global_floor,
            ub=highspy.kHighsInf,
            obj=1.0,
        )
        for device_index in range(len(self.layout.block_sizes)):
            block = self.layout.block_slice(device_index)
            self._model.addConstr(
                self._model.qsum(self._y[index] for index in range(block.start, block.stop))
                == 1.0
            )
        self._tie_objective = _additive_tie_objective(self.layout)
        self._cuts: list[MatpowerMasterCut] = []
        self._feasibility_cuts: list[MatpowerMasterFeasibilityCut] = []
        self._excluded: list[tuple[int, ...]] = []
        self._excluded_set: set[tuple[int, ...]] = set()
        self.model_build_count = 1
        self.logical_solve_count = 0
        self.reoptimization_count = 0
        self._last_tap: tuple[int, ...] | None = None

    @property
    def cut_count(self) -> int:
        return len(self._cuts)

    @property
    def excluded_tap_count(self) -> int:
        return len(self._excluded)

    @property
    def feasibility_cut_count(self) -> int:
        return len(self._feasibility_cuts)

    def solve(
        self,
        cuts: Sequence[MatpowerMasterCut],
        *,
        feasibility_cuts: Sequence[MatpowerMasterFeasibilityCut] = (),
        excluded_tap_vectors: Sequence[Sequence[int]] = (),
    ) -> MatpowerMasterSolution:
        self._append_new_cuts(cuts)
        self._append_new_feasibility_cuts(feasibility_cuts)
        self._append_new_exclusions(excluded_tap_vectors)
        self.logical_solve_count += 1
        self._set_primary_objective()
        self._warm_start_primary()
        self._model.run()
        self.reoptimization_count += 1
        if self._model.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            return _infeasible_master_solution(self.study)

        primary = float(self._model.getObjectiveValue())
        primary_values = tuple(float(value) for value in self._model.allVariableValues())
        tie_row = self._model.addConstr(self._eta <= primary + 1e-7)
        self._set_tie_objective()
        self._model.run()
        self.reoptimization_count += 1
        values = (
            tuple(float(value) for value in self._model.allVariableValues())
            if self._model.getModelStatus() == highspy.HighsModelStatus.kOptimal
            else primary_values
        )
        self._model.removeConstr(tie_row)
        self._set_primary_objective()
        solution = _master_solution_from_values(
            self.study,
            self._cuts,
            self._feasibility_cuts,
            self.global_floor,
            values,
        )
        self._last_tap = solution.selected_tap_vector
        return solution

    def _append_new_cuts(self, cuts: Sequence[MatpowerMasterCut]) -> None:
        if len(cuts) < len(self._cuts):
            raise ValueError("persistent master cuts must be append-only")
        for index, prior in enumerate(self._cuts):
            if cuts[index] != prior:
                raise ValueError("persistent master cuts must be append-only")
        for cut in cuts[len(self._cuts):]:
            if len(cut.coefficients) != self.layout.width:
                raise ValueError("master cut width must match the selector layout")
            self._model.addConstr(
                self._eta
                - self._model.qsum(
                    float(coefficient) * self._y[index]
                    for index, coefficient in enumerate(cut.coefficients)
                )
                >= float(cut.constant)
            )
            self._cuts.append(cut)

    def _append_new_feasibility_cuts(
        self,
        cuts: Sequence[MatpowerMasterFeasibilityCut],
    ) -> None:
        if len(cuts) < len(self._feasibility_cuts):
            raise ValueError(
                "persistent master feasibility cuts must be append-only"
            )
        for index, prior in enumerate(self._feasibility_cuts):
            if cuts[index] != prior:
                raise ValueError(
                    "persistent master feasibility cuts must be append-only"
                )
        for cut in cuts[len(self._feasibility_cuts):]:
            if len(cut.coefficients) != self.layout.width:
                raise ValueError(
                    "master feasibility cut width must match the selector layout"
                )
            self._model.addConstr(
                self._model.qsum(
                    float(coefficient) * self._y[index]
                    for index, coefficient in enumerate(cut.coefficients)
                )
                <= -float(cut.constant)
            )
            self._feasibility_cuts.append(cut)

    def _append_new_exclusions(
        self,
        excluded_tap_vectors: Sequence[Sequence[int]],
    ) -> None:
        if len(excluded_tap_vectors) < len(self._excluded):
            raise ValueError("persistent master exclusions must be append-only")
        for index, prior in enumerate(self._excluded):
            if self.study.validate_tap_vector(excluded_tap_vectors[index]) != prior:
                raise ValueError("persistent master exclusions must be append-only")
        for raw_tap in excluded_tap_vectors[len(self._excluded):]:
            tap = self.study.validate_tap_vector(raw_tap)
            if tap in self._excluded_set:
                raise ValueError("excluded master tap vectors must be unique")
            encoded = self.layout.encode(tap)
            self._model.addConstr(
                self._model.qsum(
                    float(value) * self._y[index]
                    for index, value in enumerate(encoded)
                )
                <= float(len(self.layout.block_sizes) - 1)
            )
            self._excluded.append(tap)
            self._excluded_set.add(tap)

    def _set_primary_objective(self) -> None:
        self._model.setObjective(self._eta, highspy.ObjSense.kMinimize)

    def _set_tie_objective(self) -> None:
        self._model.setObjective(
            self._model.qsum(
                coefficient * self._y[index]
                for index, coefficient in enumerate(self._tie_objective[:-1])
            ),
            highspy.ObjSense.kMinimize,
        )

    def _warm_start_primary(self) -> None:
        if self._last_tap is None or self._last_tap in self._excluded_set:
            return
        y = self.layout.encode(self._last_tap)
        if any(cut.value(y) > 1e-9 for cut in self._feasibility_cuts):
            return
        eta = max(
            self.global_floor,
            max((cut.value(y) for cut in self._cuts), default=self.global_floor),
        )
        values = tuple(float(value) for value in y) + (eta,)
        self._model.setSolution(
            len(values),
            list(range(len(values))),
            values,
        )


def normalise_iteration_limit(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("max_iterations must be a positive integer or None")
    try:
        limit = operator.index(value)
    except TypeError as exc:
        raise ValueError(
            "max_iterations must be a positive integer or None"
        ) from exc
    if limit <= 0:
        raise ValueError("max_iterations must be a positive integer or None")
    return limit


def normalise_wall_limit(value):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("max_wall_seconds must be positive and finite or None")
    try:
        limit = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "max_wall_seconds must be positive and finite or None"
        ) from exc
    if not math.isfinite(limit) or limit <= 0.0:
        raise ValueError("max_wall_seconds must be positive and finite or None")
    return limit


def master_lb_improved(current, previous):
    tolerance = 1e-9 * max(1.0, abs(current), abs(previous))
    return current > previous + tolerance


def perspective_structure_counts(contexts):
    perspectives = tuple(
        context.perspective
        for context in contexts
        if context.perspective is not None
    )
    if not perspectives:
        assert all(context.perspective is None for context in contexts)
        return 0, 0
    assert len(perspectives) == len(contexts)
    local_copy_counts = {item.local_copy_count for item in perspectives}
    anchor_counts = {item.anchor_count for item in perspectives}
    assert len(local_copy_counts) == 1
    assert len(anchor_counts) == 1
    return next(iter(local_copy_counts)), next(iter(anchor_counts))


def solve_factorized_master(
    study,
    cuts: Sequence[MatpowerMasterCut],
    global_floor: float,
    *,
    feasibility_cuts: Sequence[MatpowerMasterFeasibilityCut] = (),
    excluded_tap_vectors: Sequence[Sequence[int]] = (),
    workspace: FactorizedMasterWorkspace | None = None,
) -> MatpowerMasterSolution:
    if workspace is not None:
        if workspace.study is not study:
            raise ValueError("persistent master workspace study mismatch")
        if float(global_floor) != workspace.global_floor:
            raise ValueError("persistent master workspace floor mismatch")
        return workspace.solve(
            cuts,
            feasibility_cuts=feasibility_cuts,
            excluded_tap_vectors=excluded_tap_vectors,
        )
    layout = study.selector_layout
    master_cuts = tuple(cuts)
    master_feasibility_cuts = tuple(feasibility_cuts)
    floor = float(global_floor)
    if not math.isfinite(floor):
        raise ValueError("master global floor must be finite")
    if any(len(cut.coefficients) != layout.width for cut in master_cuts):
        raise ValueError("master cut width must match the selector layout")
    if any(
        len(cut.coefficients) != layout.width
        for cut in master_feasibility_cuts
    ):
        raise ValueError(
            "master feasibility cut width must match the selector layout"
        )
    excluded = tuple(
        study.validate_tap_vector(tap_vector)
        for tap_vector in excluded_tap_vectors
    )
    if len(frozenset(excluded)) != len(excluded):
        raise ValueError("excluded master tap vectors must be unique")

    variable_count = layout.width + 1
    objective = [0.0] * layout.width + [1.0]
    rows: list[list[float]] = []
    lower: list[float] = []
    upper: list[float] = []
    for device_index in range(len(layout.block_sizes)):
        block = layout.block_slice(device_index)
        rows.append(
            [
                1.0 if block.start <= index < block.stop else 0.0
                for index in range(variable_count)
            ]
        )
        lower.append(1.0)
        upper.append(1.0)
    for cut in master_cuts:
        rows.append([-value for value in cut.coefficients] + [1.0])
        lower.append(cut.constant)
        upper.append(inf)
    for cut in master_feasibility_cuts:
        rows.append([float(value) for value in cut.coefficients] + [0.0])
        lower.append(-inf)
        upper.append(-float(cut.constant))
    for tap_vector in excluded:
        encoded = layout.encode(tap_vector)
        rows.append([float(value) for value in encoded] + [0.0])
        lower.append(-inf)
        upper.append(float(len(layout.block_sizes) - 1))

    bounds = ScipyBounds(
        [0.0] * layout.width + [floor],
        [1.0] * layout.width + [inf],
    )
    integrality = [1] * layout.width + [0]
    result = milp(
        c=objective,
        integrality=integrality,
        bounds=bounds,
        constraints=LinearConstraint(rows, lower, upper),
        options={"disp": False, "mip_rel_gap": 0.0},
    )
    if not result.success or result.x is None:
        return _infeasible_master_solution(study)

    primary = float(
        result.fun
        if result.fun is not None
        else sum(value * coefficient for value, coefficient in zip(result.x, objective))
    )
    tie_rows = rows + [objective]
    tie_result = milp(
        c=_additive_tie_objective(layout),
        integrality=integrality,
        bounds=bounds,
        constraints=LinearConstraint(
            tie_rows,
            lower + [-inf],
            upper + [primary + 1e-7],
        ),
        options={"disp": False, "mip_rel_gap": 0.0},
    )
    values = (
        tie_result.x
        if tie_result.success and tie_result.x is not None
        else result.x
    )
    return _master_solution_from_values(
        study,
        master_cuts,
        master_feasibility_cuts,
        floor,
        values,
    )


def _infeasible_master_solution(study) -> MatpowerMasterSolution:
    layout = study.selector_layout
    zero_tap = tuple(0 for _ in layout.tap_values_by_device)
    return MatpowerMasterSolution(
        status="infeasible",
        selected_tap_vector=zero_tap,
        y=layout.encode(zero_tap),
        eta=inf,
        lower_bound=inf,
        active_cut_count=0,
        max_cut_violation=inf,
    )


def _master_solution_from_values(
    study,
    cuts: Sequence[MatpowerMasterCut],
    feasibility_cuts: Sequence[MatpowerMasterFeasibilityCut],
    floor: float,
    values,
) -> MatpowerMasterSolution:
    layout = study.selector_layout
    selected_tap = layout.decode(
        values[: layout.width],
        tolerance=MASTER_SELECTOR_DECODE_TOLERANCE,
    )
    y = layout.encode(selected_tap)
    if any(cut.value(y) > 1e-7 for cut in feasibility_cuts):
        raise RuntimeError("master returned a selector violating a feasibility cut")
    eta = max(floor, max((cut.value(y) for cut in cuts), default=floor))
    slacks = [eta - cut.value(y) for cut in cuts]
    return MatpowerMasterSolution(
        status="optimal",
        selected_tap_vector=selected_tap,
        y=y,
        eta=eta,
        lower_bound=eta,
        active_cut_count=sum(abs(slack) <= 1e-7 for slack in slacks),
        max_cut_violation=max(
            (max(0.0, -slack) for slack in slacks),
            default=0.0,
        ),
    )


def _additive_tie_objective(layout) -> list[float]:
    base = max(layout.block_sizes) + 1
    coefficients = tuple(
        abs(tap) + 0.25 * local_index / (base ** (device_index + 1))
        for device_index, block in enumerate(layout.tap_values_by_device)
        for local_index, tap in enumerate(block)
    )
    return [float(value) for value in coefficients] + [0.0]
