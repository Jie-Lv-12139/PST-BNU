from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Sequence


TOLERANCE = 1e-9


@dataclass(frozen=True)
class AffineCut:
    coefficients: tuple[float, ...]
    constant: float
    source: str = ""

    def value(self, y: Sequence[int]) -> float:
        if len(y) != len(self.coefficients):
            raise ValueError("y width does not match cut coefficient width")
        return float(
            self.constant
            + sum(coef * int(bit) for coef, bit in zip(self.coefficients, y))
        )


@dataclass(frozen=True)
class Scenario:
    name: str
    rows: tuple[AffineCut, ...]

    def value(self, y: Sequence[int]) -> float:
        row_values = tuple(row.value(y) for row in self.rows)
        return float(max((0.0,) + row_values))

    def active_cut_at(self, y: Sequence[int]) -> AffineCut:
        zero = AffineCut(
            coefficients=tuple(0.0 for _ in range(len(y))),
            constant=0.0,
            source=f"{self.name}:nonnegative",
        )
        candidates = (zero,) + self.rows
        return max(candidates, key=lambda cut: (cut.value(y), cut.source))


@dataclass(frozen=True)
class SolveResult:
    best_y: tuple[int, ...]
    objective: float
    risk: float
    first_stage_cost: float


@dataclass(frozen=True)
class IterationRecord:
    iteration: int
    master_y: tuple[int, ...]
    lower_bound: float
    true_objective: float
    aggregate_cut: AffineCut
    cut_valid: bool


@dataclass(frozen=True)
class DecompositionResult:
    best_y: tuple[int, ...]
    objective: float
    lower_bound: float
    iterations: int
    cut_count: int
    all_cuts_valid: bool
    history: tuple[IterationRecord, ...]


@dataclass(frozen=True)
class ToyProblem:
    num_first_stage: int
    first_stage_costs: tuple[float, ...]
    scenarios: tuple[Scenario, ...]
    probability_vertices: tuple[tuple[float, ...], ...]

    @classmethod
    def sample(cls) -> ToyProblem:
        return cls(
            num_first_stage=2,
            first_stage_costs=(0.25, 0.4),
            scenarios=(
                Scenario(
                    name="stress_high_load",
                    rows=(
                        AffineCut((2.0, -1.0), 4.0, "s0:r0"),
                        AffineCut((-1.0, 2.0), 3.0, "s0:r1"),
                    ),
                ),
                Scenario(
                    name="stress_reverse_flow",
                    rows=(
                        AffineCut((1.0, 1.0), 1.0, "s1:r0"),
                        AffineCut((-2.0, 0.5), 5.0, "s1:r1"),
                    ),
                ),
            ),
            probability_vertices=(
                (0.5, 0.5),
                (0.8, 0.2),
                (0.2, 0.8),
            ),
        )

    def first_stage_cost(self, y: Sequence[int]) -> float:
        if len(y) != self.num_first_stage:
            raise ValueError("y width does not match problem width")
        return float(
            sum(cost * int(bit) for cost, bit in zip(self.first_stage_costs, y))
        )

    def scenario_value(self, scenario_index: int, y: Sequence[int]) -> float:
        return self.scenarios[scenario_index].value(y)

    def scenario_values(self, y: Sequence[int]) -> tuple[float, ...]:
        return tuple(scenario.value(y) for scenario in self.scenarios)

    def worst_probability_vertex(self, y: Sequence[int]) -> tuple[float, ...]:
        values = self.scenario_values(y)
        return max(
            self.probability_vertices,
            key=lambda weights: sum(w * v for w, v in zip(weights, values)),
        )

    def risk_value(self, y: Sequence[int]) -> float:
        values = self.scenario_values(y)
        return float(
            max(
                sum(w * v for w, v in zip(weights, values))
                for weights in self.probability_vertices
            )
        )

    def objective_value(self, y: Sequence[int]) -> float:
        return self.first_stage_cost(y) + self.risk_value(y)


def all_binary_vectors(width: int) -> tuple[tuple[int, ...], ...]:
    if width < 0:
        raise ValueError("width must be nonnegative")
    return tuple(tuple(int(bit) for bit in bits) for bits in product((0, 1), repeat=width))


def parametric_obbt_lower_cut(b: float, b_y: tuple[float, ...]) -> AffineCut:
    return AffineCut(
        coefficients=tuple(-float(value) for value in b_y),
        constant=float(b),
        source="parametric_obbt_lower",
    )


def scenario_cut_at(scenario: Scenario, y: tuple[int, ...]) -> AffineCut:
    return scenario.active_cut_at(y)


def aggregate_cut(
    cuts: Sequence[AffineCut],
    weights: Sequence[float],
) -> AffineCut:
    if len(cuts) != len(weights):
        raise ValueError("cut count must match weight count")
    if not cuts:
        raise ValueError("at least one cut is required")

    width = len(cuts[0].coefficients)
    if any(len(cut.coefficients) != width for cut in cuts):
        raise ValueError("all cuts must use the same coefficient width")

    coefficients = tuple(
        sum(float(weight) * cut.coefficients[idx] for cut, weight in zip(cuts, weights))
        for idx in range(width)
    )
    constant = sum(float(weight) * cut.constant for cut, weight in zip(cuts, weights))
    return AffineCut(coefficients, float(constant), source="aggregate")


def validate_cut(
    cut: AffineCut,
    y: Sequence[int],
    true_value: float,
    tolerance: float = TOLERANCE,
) -> bool:
    return cut.value(y) <= float(true_value) + tolerance


def exhaustive_solve(problem: ToyProblem) -> SolveResult:
    candidates = tuple(
        SolveResult(
            best_y=y,
            objective=problem.objective_value(y),
            risk=problem.risk_value(y),
            first_stage_cost=problem.first_stage_cost(y),
        )
        for y in all_binary_vectors(problem.num_first_stage)
    )
    return min(candidates, key=lambda result: (result.objective, result.best_y))


def _master_solve(
    problem: ToyProblem,
    cuts: tuple[AffineCut, ...],
) -> tuple[tuple[int, ...], float]:
    candidates = tuple(
        (
            y,
            problem.first_stage_cost(y)
            + max((0.0,) + tuple(cut.value(y) for cut in cuts)),
        )
        for y in all_binary_vectors(problem.num_first_stage)
    )
    return min(candidates, key=lambda item: (item[1], item[0]))


def _aggregate_cut_at(problem: ToyProblem, y: tuple[int, ...]) -> AffineCut:
    scenario_cuts = tuple(scenario_cut_at(scenario, y) for scenario in problem.scenarios)
    weights = problem.worst_probability_vertex(y)
    return aggregate_cut(scenario_cuts, weights)


def _cut_valid_for_problem(problem: ToyProblem, cut: AffineCut) -> bool:
    return all(
        validate_cut(cut, y, problem.risk_value(y))
        for y in all_binary_vectors(problem.num_first_stage)
    )


def decompose(
    problem: ToyProblem,
    max_iterations: int = 20,
    tolerance: float = 1e-8,
) -> DecompositionResult:
    cuts: tuple[AffineCut, ...] = ()
    history: tuple[IterationRecord, ...] = ()
    incumbent: SolveResult | None = None
    all_valid = True
    lower_bound = float("-inf")

    for iteration in range(1, max_iterations + 1):
        master_y, lower_bound = _master_solve(problem, cuts)
        true_result = SolveResult(
            best_y=master_y,
            objective=problem.objective_value(master_y),
            risk=problem.risk_value(master_y),
            first_stage_cost=problem.first_stage_cost(master_y),
        )
        incumbent = (
            true_result
            if incumbent is None
            else min((incumbent, true_result), key=lambda result: (result.objective, result.best_y))
        )
        cut = _aggregate_cut_at(problem, master_y)
        cut_valid = _cut_valid_for_problem(problem, cut)
        all_valid = all_valid and cut_valid
        history = history + (
            IterationRecord(
                iteration=iteration,
                master_y=master_y,
                lower_bound=lower_bound,
                true_objective=true_result.objective,
                aggregate_cut=cut,
                cut_valid=cut_valid,
            ),
        )
        cuts = cuts + (cut,)

        next_y, next_lower_bound = _master_solve(problem, cuts)
        if incumbent.objective <= next_lower_bound + tolerance:
            return DecompositionResult(
                best_y=incumbent.best_y,
                objective=incumbent.objective,
                lower_bound=next_lower_bound,
                iterations=iteration,
                cut_count=len(cuts),
                all_cuts_valid=all_valid,
                history=history,
            )
        lower_bound = next_lower_bound

    if incumbent is None:
        raise RuntimeError("decomposition did not evaluate any incumbent")
    return DecompositionResult(
        best_y=incumbent.best_y,
        objective=incumbent.objective,
        lower_bound=lower_bound,
        iterations=max_iterations,
        cut_count=len(cuts),
        all_cuts_valid=all_valid,
        history=history,
    )
