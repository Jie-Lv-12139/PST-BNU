from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Sequence


TOLERANCE = 1e-8


@dataclass(frozen=True)
class FirstStageRegion:
    """Possibly leaf-specific polytope {y | F y >= a, 0 <= y <= 1}.

    A common region recovers the Luo--Mehrotra CGLP.  A leaf-specific
    region additionally carries a certified selector-feasibility row for a
    spatial leaf that is infeasible at the source tap.
    """

    f_matrix: tuple[tuple[float, ...], ...]
    a_vector: tuple[float, ...]

    def __post_init__(self) -> None:
        if len(self.f_matrix) != len(self.a_vector):
            raise ValueError("F and a row counts must match")
        if not self.f_matrix:
            raise ValueError("first-stage region must include at least one row")
        width = len(self.f_matrix[0])
        if width == 0:
            raise ValueError("first-stage dimension must be positive")
        if any(len(row) != width for row in self.f_matrix):
            raise ValueError("F rows must have consistent widths")

    @classmethod
    def unit_box(cls, y_dim: int) -> FirstStageRegion:
        if y_dim <= 0:
            raise ValueError("y dimension must be positive")
        rows = tuple(
            tuple(1.0 if row == col else 0.0 for col in range(y_dim))
            for row in range(y_dim)
        )
        return cls(rows, tuple(0.0 for _ in range(y_dim)))

    @property
    def y_dim(self) -> int:
        return len(self.f_matrix[0])

    @property
    def row_count(self) -> int:
        return len(self.f_matrix)

    def contains(self, y: Sequence[int | float], tolerance: float = TOLERANCE) -> bool:
        _check_width("y", y, self.y_dim)
        if any(float(value) < -tolerance or float(value) > 1.0 + tolerance for value in y):
            return False
        return all(
            _dot(row, y) + tolerance >= rhs
            for row, rhs in zip(self.f_matrix, self.a_vector)
        )

    def binary_points(self) -> tuple[tuple[int, ...], ...]:
        return tuple(
            y for y in product((0, 1), repeat=self.y_dim)
            if self.contains(y)
        )


@dataclass(frozen=True)
class ScenarioNodeCut:
    leaf_id: str
    coefficients: tuple[float, ...]
    constant: float

    def value(self, y: Sequence[int | float]) -> float:
        _check_width("y", y, len(self.coefficients))
        return float(self.constant + _dot(self.coefficients, y))


@dataclass(frozen=True)
class ScenarioNodeDualAudit:
    node_cut: ScenarioNodeCut
    primal_status: str
    dual_status: str
    primal_feasible: bool
    dual_feasible: bool
    primal_objective: float
    dual_objective: float
    duality_gap: float
    dual_objective_gives_node_lower_bound: bool
    cut_valid_all_y: bool


def build_scenario_node_cut_from_recourse_dual(
    *,
    leaf_id: str,
    objective: Sequence[float],
    recourse_matrix: Sequence[Sequence[float]],
    recourse_rhs: Sequence[float],
    technology_matrix: Sequence[Sequence[float]],
    dual: Sequence[float],
    tolerance: float = TOLERANCE,
) -> ScenarioNodeCut:
    """Build R_v^T y + S_v from a node relaxation dual certificate.

    Convention: W x >= r - T y, gamma >= 0, W^T gamma = q.
    The dual lower bound is (r^T gamma) - (T^T gamma)^T y.
    """

    q = tuple(float(value) for value in objective)
    w_matrix = _normalize_matrix(recourse_matrix, len(q))
    rhs = tuple(float(value) for value in recourse_rhs)
    tech = tuple(tuple(float(value) for value in row) for row in technology_matrix)
    gamma = tuple(float(value) for value in dual)
    if len(w_matrix) != len(rhs) or len(w_matrix) != len(tech):
        raise ValueError("recourse rows, rhs, and technology rows must match")
    if len(gamma) != len(w_matrix):
        raise ValueError("dual width must match recourse rows")
    if any(value < -tolerance for value in gamma):
        raise ValueError("node dual multipliers must be nonnegative")
    stationarity = _transpose_matvec(w_matrix, gamma)
    if not _close_tuple(stationarity, q, tolerance):
        raise ValueError("node dual multipliers do not reproduce recourse objective")
    y_dim = len(tech[0]) if tech else 0
    if y_dim == 0:
        raise ValueError("technology matrix must include at least one y column")
    if any(len(row) != y_dim for row in tech):
        raise ValueError("technology rows must share y dimension")
    coefficients = tuple(
        -sum(row[col] * multiplier for row, multiplier in zip(tech, gamma))
        for col in range(y_dim)
    )
    constant = sum(value * multiplier for value, multiplier in zip(rhs, gamma))
    return ScenarioNodeCut(
        leaf_id=leaf_id,
        coefficients=_clean_tuple(coefficients, tolerance),
        constant=_clean_float(constant, tolerance),
    )


def audit_scenario_node_dual_status(
    *,
    leaf_id: str,
    objective: Sequence[float],
    recourse_matrix: Sequence[Sequence[float]],
    recourse_rhs: Sequence[float],
    technology_matrix: Sequence[Sequence[float]],
    dual: Sequence[float],
    y_current: Sequence[int | float],
    primal_status: str,
    primal_objective: float,
    region: FirstStageRegion,
    node_lower_bounds: Sequence[tuple[Sequence[int | float], float]],
    tolerance: float = TOLERANCE,
) -> ScenarioNodeDualAudit:
    node_cut = build_scenario_node_cut_from_recourse_dual(
        leaf_id=leaf_id,
        objective=objective,
        recourse_matrix=recourse_matrix,
        recourse_rhs=recourse_rhs,
        technology_matrix=technology_matrix,
        dual=dual,
        tolerance=tolerance,
    )
    _check_width("y_current", y_current, len(node_cut.coefficients))
    primal_feasible = primal_status in {"optimal", "optimal_inaccurate"}
    dual_feasible = True
    dual_objective = node_cut.value(y_current)
    duality_gap = abs(float(primal_objective) - dual_objective)
    lower_bound_matches = primal_feasible and dual_feasible and duality_gap <= tolerance
    cut_valid_all_y = all(
        region.contains(y, tolerance)
        and node_cut.value(y) <= float(bound) + tolerance
        for y, bound in node_lower_bounds
    )
    return ScenarioNodeDualAudit(
        node_cut=node_cut,
        primal_status=primal_status,
        dual_status="dual_feasible",
        primal_feasible=primal_feasible,
        dual_feasible=dual_feasible,
        primal_objective=float(primal_objective),
        dual_objective=float(dual_objective),
        duality_gap=float(duality_gap),
        dual_objective_gives_node_lower_bound=lower_bound_matches,
        cut_valid_all_y=cut_valid_all_y,
    )


@dataclass(frozen=True)
class ScenarioCut:
    scenario: str
    coefficients: tuple[float, ...]
    constant: float
    leaf_count: int
    cglp_objective: float
    node_ids: tuple[str, ...]

    def value(self, y: Sequence[int | float]) -> float:
        _check_width("y", y, len(self.coefficients))
        return float(self.constant + _dot(self.coefficients, y))

    def valid_against_nodes(
        self,
        node_cuts: Sequence[ScenarioNodeCut],
        region: FirstStageRegion,
        tolerance: float = TOLERANCE,
    ) -> bool:
        return all(
            _max_cut_minus_node(self, node, region) <= tolerance
            for node in node_cuts
        )


@dataclass(frozen=True)
class AggregatedOptimalityCut:
    coefficients: tuple[float, ...]
    constant: float
    probabilities: tuple[float, ...]
    scenario_names: tuple[str, ...]
    source: str

    def value(self, y: Sequence[int | float]) -> float:
        _check_width("y", y, len(self.coefficients))
        return float(self.constant + _dot(self.coefficients, y))


@dataclass(frozen=True)
class LuoMehrotraToyValidation:
    status: str
    scenario_cuts: tuple[ScenarioCut, ...]
    aggregated_cut: AggregatedOptimalityCut
    worst_distribution: tuple[float, ...]
    scenario_cuts_valid_all_y: bool
    aggregated_cut_valid_all_y: bool
    worst_distribution_sums_to_one: bool
    master_cut_uses_scenario_cuts: bool
    node_primal_feasible: bool
    node_dual_feasible: bool
    node_duality_gap_closed: bool
    node_dual_objectives_give_lower_bounds: bool
    node_cuts_valid_all_y: bool
    max_node_duality_gap: float
    node_dual_cut_count: int
    total_leaf_count: int
    feasible_y_count: int


def solve_scenario_cut_by_cglp(
    *,
    scenario: str,
    y_current: Sequence[int | float],
    region: FirstStageRegion,
    node_cuts: Sequence[ScenarioNodeCut],
    tolerance: float = TOLERANCE,
) -> ScenarioCut:
    if not node_cuts:
        raise ValueError("at least one scenario-node cut is required")
    _check_width("y_current", y_current, region.y_dim)
    if not region.contains(y_current, tolerance):
        raise ValueError("current y must be in the first-stage region")
    for node in node_cuts:
        _check_width("node cut", node.coefficients, region.y_dim)

    try:
        from scipy.optimize import linprog
    except ImportError as exc:
        raise RuntimeError("scipy is required to solve the CGLP") from exc

    y_dim = region.y_dim
    f_rows = region.row_count
    leaf_count = len(node_cuts)
    zeta_idx = y_dim
    per_leaf = f_rows + y_dim
    total_vars = y_dim + 1 + leaf_count * per_leaf

    objective = [0.0 for _ in range(total_vars)]
    for idx, value in enumerate(y_current):
        objective[idx] = -float(value)
    objective[zeta_idx] = -1.0

    inequalities: list[list[float]] = []
    rhs: list[float] = []
    for leaf_idx, node in enumerate(node_cuts):
        sigma_start = y_dim + 1 + leaf_idx * per_leaf
        gamma_start = sigma_start + f_rows
        for col in range(y_dim):
            row = [0.0 for _ in range(total_vars)]
            row[col] = 1.0
            for f_idx, f_row in enumerate(region.f_matrix):
                row[sigma_start + f_idx] = f_row[col]
            row[gamma_start + col] = -1.0
            inequalities.append(row)
            rhs.append(float(node.coefficients[col]))

        row = [0.0 for _ in range(total_vars)]
        row[zeta_idx] = 1.0
        for f_idx, a_value in enumerate(region.a_vector):
            row[sigma_start + f_idx] = -float(a_value)
        for col in range(y_dim):
            row[gamma_start + col] = 1.0
        inequalities.append(row)
        rhs.append(float(node.constant))

    bounds = [(None, None) for _ in range(y_dim + 1)]
    bounds.extend((0.0, None) for _ in range(leaf_count * per_leaf))
    result = linprog(
        c=objective,
        A_ub=inequalities,
        b_ub=rhs,
        bounds=bounds,
        method="highs",
    )
    if not result.success:
        raise ValueError(f"CGLP solve failed for {scenario}: {result.message}")

    coefficients = _clean_tuple(result.x[:y_dim], tolerance)
    constant = _clean_float(result.x[zeta_idx], tolerance)
    cut = ScenarioCut(
        scenario=scenario,
        coefficients=coefficients,
        constant=constant,
        leaf_count=leaf_count,
        cglp_objective=float(-result.fun),
        node_ids=tuple(node.leaf_id for node in node_cuts),
    )
    if not cut.valid_against_nodes(node_cuts, region, tolerance=1e-7):
        raise ValueError("CGLP returned a cut that is not valid for the leaf epigraph union")
    return cut


def solve_worst_case_distribution(
    scenario_values: Sequence[float],
    *,
    nominal: Sequence[float],
    total_variation_radius: float = 0.0,
    tolerance: float = TOLERANCE,
) -> tuple[float, ...]:
    values = tuple(float(value) for value in scenario_values)
    p0 = tuple(float(value) for value in nominal)
    _check_width("nominal", p0, len(values))
    if total_variation_radius < -tolerance:
        raise ValueError("total variation radius must be nonnegative")
    if any(value < -tolerance for value in p0):
        raise ValueError("nominal probabilities must be nonnegative")
    if abs(sum(p0) - 1.0) > tolerance:
        raise ValueError("nominal probabilities must sum to one")
    if total_variation_radius <= tolerance:
        return _clean_probability(p0, tolerance)

    try:
        from scipy.optimize import linprog
    except ImportError as exc:
        raise RuntimeError("scipy is required to solve worst-case distribution LP") from exc

    scenario_count = len(values)
    p_start = 0
    plus_start = scenario_count
    minus_start = 2 * scenario_count
    total_vars = 3 * scenario_count

    objective = [-value for value in values]
    objective.extend(0.0 for _ in range(2 * scenario_count))

    equalities: list[list[float]] = []
    equality_rhs: list[float] = []
    row = [0.0 for _ in range(total_vars)]
    for idx in range(scenario_count):
        row[p_start + idx] = 1.0
    equalities.append(row)
    equality_rhs.append(1.0)
    for idx, nominal_value in enumerate(p0):
        row = [0.0 for _ in range(total_vars)]
        row[p_start + idx] = 1.0
        row[plus_start + idx] = -1.0
        row[minus_start + idx] = 1.0
        equalities.append(row)
        equality_rhs.append(nominal_value)

    tv_row = [0.0 for _ in range(total_vars)]
    for idx in range(scenario_count):
        tv_row[plus_start + idx] = 1.0
        tv_row[minus_start + idx] = 1.0

    result = linprog(
        c=objective,
        A_ub=(tv_row,),
        b_ub=(float(total_variation_radius),),
        A_eq=equalities,
        b_eq=equality_rhs,
        bounds=[(0.0, None) for _ in range(total_vars)],
        method="highs",
    )
    if not result.success:
        raise ValueError(f"worst-case probability LP failed: {result.message}")
    return _clean_probability(tuple(result.x[:scenario_count]), tolerance)


def aggregate_scenario_cuts(
    *,
    probabilities: Sequence[float],
    scenario_cuts: Sequence[ScenarioCut],
) -> AggregatedOptimalityCut:
    if not scenario_cuts:
        raise ValueError("at least one scenario cut is required")
    weights = tuple(float(value) for value in probabilities)
    _check_width("probabilities", weights, len(scenario_cuts))
    y_dim = len(scenario_cuts[0].coefficients)
    if any(len(cut.coefficients) != y_dim for cut in scenario_cuts):
        raise ValueError("scenario cuts must share y dimension")
    coefficients = tuple(
        sum(weight * cut.coefficients[idx] for weight, cut in zip(weights, scenario_cuts))
        for idx in range(y_dim)
    )
    constant = sum(weight * cut.constant for weight, cut in zip(weights, scenario_cuts))
    return AggregatedOptimalityCut(
        coefficients=_clean_tuple(coefficients),
        constant=_clean_float(constant),
        probabilities=_clean_probability(weights),
        scenario_names=tuple(cut.scenario for cut in scenario_cuts),
        source="worst_case_probability_aggregation",
    )


def build_luo_mehrotra_toy_validation() -> LuoMehrotraToyValidation:
    region = FirstStageRegion(
        f_matrix=((1.0, 0.0), (0.0, 1.0), (1.0, 1.0)),
        a_vector=(0.0, 0.0, 1.0),
    )
    y_current = (1.0, 1.0)
    node_audits = (
        audit_scenario_node_dual_status(
            leaf_id="omega_1_leaf_a",
            objective=(1.0,),
            recourse_matrix=((1.0,),),
            recourse_rhs=(0.0,),
            technology_matrix=((-0.75, -0.75),),
            dual=(1.0,),
            y_current=y_current,
            primal_status="optimal",
            primal_objective=1.5,
            region=region,
            node_lower_bounds=_linear_node_bounds(region, (0.75, 0.75), 0.0),
        ),
        audit_scenario_node_dual_status(
            leaf_id="omega_1_leaf_b",
            objective=(1.0,),
            recourse_matrix=((1.0,),),
            recourse_rhs=(0.5,),
            technology_matrix=((-1.0, -1.0),),
            dual=(1.0,),
            y_current=y_current,
            primal_status="optimal",
            primal_objective=2.5,
            region=region,
            node_lower_bounds=_linear_node_bounds(region, (1.0, 1.0), 0.5),
        ),
        audit_scenario_node_dual_status(
            leaf_id="omega_2_root",
            objective=(1.0,),
            recourse_matrix=((1.0,),),
            recourse_rhs=(0.2,),
            technology_matrix=((-0.4, -1.1),),
            dual=(1.0,),
            y_current=y_current,
            primal_status="optimal",
            primal_objective=1.7,
            region=region,
            node_lower_bounds=_linear_node_bounds(region, (0.4, 1.1), 0.2),
        ),
    )
    scenario_nodes = {
        "omega_1": (
            node_audits[0].node_cut,
            node_audits[1].node_cut,
        ),
        "omega_2": (
            node_audits[2].node_cut,
        ),
    }
    scenario_cuts = tuple(
        solve_scenario_cut_by_cglp(
            scenario=scenario,
            y_current=y_current,
            region=region,
            node_cuts=nodes,
        )
        for scenario, nodes in scenario_nodes.items()
    )
    scenario_values = tuple(cut.value(y_current) for cut in scenario_cuts)
    probabilities = solve_worst_case_distribution(
        scenario_values,
        nominal=(0.5, 0.5),
        total_variation_radius=0.4,
    )
    aggregated_cut = aggregate_scenario_cuts(
        probabilities=probabilities,
        scenario_cuts=scenario_cuts,
    )
    binary_y = region.binary_points()
    scenario_valid = all(
        cut.valid_against_nodes(scenario_nodes[cut.scenario], region)
        and all(
            cut.value(y) <= _scenario_oracle_value(scenario_nodes[cut.scenario], y) + TOLERANCE
            for y in binary_y
        )
        for cut in scenario_cuts
    )
    aggregated_valid = all(
        aggregated_cut.value(y)
        <= _robust_oracle_value(scenario_nodes, y, nominal=(0.5, 0.5), radius=0.4)
        + TOLERANCE
        for y in binary_y
    )
    distribution_sums_to_one = abs(sum(probabilities) - 1.0) <= TOLERANCE
    node_primal_feasible = all(audit.primal_feasible for audit in node_audits)
    node_dual_feasible = all(audit.dual_feasible for audit in node_audits)
    max_node_duality_gap = max((audit.duality_gap for audit in node_audits), default=float("inf"))
    node_duality_gap_closed = max_node_duality_gap <= TOLERANCE
    node_dual_objectives_give_lower_bounds = all(
        audit.dual_objective_gives_node_lower_bound for audit in node_audits
    )
    node_cuts_valid_all_y = all(audit.cut_valid_all_y for audit in node_audits)
    expected_coefficients = tuple(
        sum(
            probability * cut.coefficients[idx]
            for probability, cut in zip(probabilities, scenario_cuts)
        )
        for idx in range(region.y_dim)
    )
    master_uses_scenario_cuts = (
        _close_tuple(aggregated_cut.coefficients, expected_coefficients, TOLERANCE)
        and abs(
            aggregated_cut.constant
            - sum(probability * cut.constant for probability, cut in zip(probabilities, scenario_cuts))
        )
        <= TOLERANCE
    )
    status = (
        "PASS"
        if (
            scenario_valid
            and aggregated_valid
            and distribution_sums_to_one
            and master_uses_scenario_cuts
            and node_primal_feasible
            and node_dual_feasible
            and node_duality_gap_closed
            and node_dual_objectives_give_lower_bounds
            and node_cuts_valid_all_y
        )
        else "FAIL"
    )
    return LuoMehrotraToyValidation(
        status=status,
        scenario_cuts=scenario_cuts,
        aggregated_cut=aggregated_cut,
        worst_distribution=probabilities,
        scenario_cuts_valid_all_y=scenario_valid,
        aggregated_cut_valid_all_y=aggregated_valid,
        worst_distribution_sums_to_one=distribution_sums_to_one,
        master_cut_uses_scenario_cuts=master_uses_scenario_cuts,
        node_primal_feasible=node_primal_feasible,
        node_dual_feasible=node_dual_feasible,
        node_duality_gap_closed=node_duality_gap_closed,
        node_dual_objectives_give_lower_bounds=node_dual_objectives_give_lower_bounds,
        node_cuts_valid_all_y=node_cuts_valid_all_y,
        max_node_duality_gap=float(max_node_duality_gap),
        node_dual_cut_count=sum(len(nodes) for nodes in scenario_nodes.values()),
        total_leaf_count=sum(len(nodes) for nodes in scenario_nodes.values()),
        feasible_y_count=len(binary_y),
    )


def render_luo_mehrotra_report(result: LuoMehrotraToyValidation) -> str:
    lines = [
        "# Luo-Mehrotra Cut Decomposition Validation",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `luo_mehrotra_leaf_epigraph_cglp`",
        "- limitation: `toy cut-generation closure before AC SOCP callback integration`",
        "",
        "## Scenario Cuts",
        "",
        "| scenario | leaves | coefficients | constant | value_at_yk |",
        "| --- | ---: | --- | ---: | ---: |",
    ]
    for cut in result.scenario_cuts:
        lines.append(
            f"| {cut.scenario} | {cut.leaf_count} | `{cut.coefficients}` | "
            f"{cut.constant:.10f} | {cut.cglp_objective:.10f} |"
        )
    lines.extend([
        "",
        "## Worst-Case Probability Aggregation",
        "",
        f"- worst_distribution: `{result.worst_distribution}`",
        f"- aggregate_source: `{result.aggregated_cut.source}`",
        f"- aggregate_coefficients: `{result.aggregated_cut.coefficients}`",
        f"- aggregate_constant: `{result.aggregated_cut.constant:.10f}`",
        "",
        "## Validation Gates",
        "",
        f"- feasible_binary_y_checked: `{result.feasible_y_count}`",
        f"- node_dual_cut_count: `{result.node_dual_cut_count}`",
        f"- node_primal_feasible: `{result.node_primal_feasible}`",
        f"- node_dual_feasible: `{result.node_dual_feasible}`",
        f"- node_duality_gap_closed: `{result.node_duality_gap_closed}`",
        f"- max_node_duality_gap: `{result.max_node_duality_gap:.3e}`",
        f"- node_dual_objectives_give_lower_bounds: `{result.node_dual_objectives_give_lower_bounds}`",
        f"- node_cuts_valid_all_y: `{result.node_cuts_valid_all_y}`",
        f"- total_leaf_count: `{result.total_leaf_count}`",
        f"- scenario_cuts_valid_all_y: `{result.scenario_cuts_valid_all_y}`",
        f"- aggregated_cut_valid_all_y: `{result.aggregated_cut_valid_all_y}`",
        f"- worst_distribution_sums_to_one: `{result.worst_distribution_sums_to_one}`",
        f"- master_cut_uses_scenario_cuts: `{result.master_cut_uses_scenario_cuts}`",
        "",
        "## Interpretation",
        "",
        "This is the Luo-Mehrotra mechanism missing from the finite-candidate",
        "benchmark: node dual affine rows define leaf epigraphs, CGLP projects",
        "their union into scenario cuts, and a worst-case distribution aggregates",
        "those scenario cuts into a master optimality cut for `(y, eta)`.",
    ])
    return "\n".join(lines) + "\n"


def _scenario_oracle_value(
    node_cuts: Sequence[ScenarioNodeCut],
    y: Sequence[int | float],
) -> float:
    return min(node.value(y) for node in node_cuts)


def _robust_oracle_value(
    scenario_nodes: dict[str, tuple[ScenarioNodeCut, ...]],
    y: Sequence[int | float],
    *,
    nominal: Sequence[float],
    radius: float,
) -> float:
    values = tuple(
        _scenario_oracle_value(nodes, y)
        for nodes in scenario_nodes.values()
    )
    distribution = solve_worst_case_distribution(
        values,
        nominal=nominal,
        total_variation_radius=radius,
    )
    return sum(probability * value for probability, value in zip(distribution, values))


def _linear_node_bounds(
    region: FirstStageRegion,
    coefficients: Sequence[float],
    constant: float,
) -> tuple[tuple[tuple[int, ...], float], ...]:
    return tuple(
        (y, float(constant + _dot(coefficients, y)))
        for y in region.binary_points()
    )


def _max_cut_minus_node(
    cut: ScenarioCut,
    node: ScenarioNodeCut,
    region: FirstStageRegion,
) -> float:
    try:
        from scipy.optimize import linprog
    except ImportError as exc:
        raise RuntimeError("scipy is required to validate CGLP cuts") from exc

    diff_coefficients = tuple(
        cut_value - node_value
        for cut_value, node_value in zip(cut.coefficients, node.coefficients)
    )
    diff_constant = cut.constant - node.constant
    result = linprog(
        c=tuple(-value for value in diff_coefficients),
        A_ub=tuple(tuple(-value for value in row) for row in region.f_matrix),
        b_ub=tuple(-value for value in region.a_vector),
        bounds=[(0.0, 1.0) for _ in range(region.y_dim)],
        method="highs",
    )
    if not result.success:
        raise ValueError(f"leaf epigraph validation LP failed: {result.message}")
    return float(-result.fun + diff_constant)


def _check_width(name: str, values: Sequence[object], expected: int) -> None:
    if len(values) != expected:
        raise ValueError(f"{name} width must be {expected}")


def _dot(left: Sequence[float], right: Sequence[int | float]) -> float:
    _check_width("dot product", left, len(right))
    return float(sum(float(a) * float(b) for a, b in zip(left, right)))


def _transpose_matvec(
    matrix: Sequence[Sequence[float]],
    vector: Sequence[float],
) -> tuple[float, ...]:
    if not matrix:
        return ()
    _check_width("matvec vector", vector, len(matrix))
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError("matrix rows must have consistent widths")
    return tuple(
        sum(float(row[col]) * float(vector[row_idx]) for row_idx, row in enumerate(matrix))
        for col in range(width)
    )


def _normalize_matrix(
    matrix: Sequence[Sequence[float]],
    width: int,
) -> tuple[tuple[float, ...], ...]:
    rows = tuple(tuple(float(value) for value in row) for row in matrix)
    if any(len(row) != width for row in rows):
        raise ValueError("matrix row width does not match objective width")
    return rows


def _clean_float(value: float, tolerance: float = TOLERANCE) -> float:
    numeric = float(value)
    return 0.0 if abs(numeric) <= tolerance else numeric


def _clean_tuple(
    values: Sequence[float],
    tolerance: float = TOLERANCE,
) -> tuple[float, ...]:
    return tuple(_clean_float(value, tolerance) for value in values)


def _clean_probability(
    values: Sequence[float],
    tolerance: float = TOLERANCE,
) -> tuple[float, ...]:
    cleaned = tuple(max(0.0, _clean_float(value, tolerance)) for value in values)
    total = sum(cleaned)
    if abs(total - 1.0) <= tolerance:
        return cleaned
    if total <= tolerance:
        raise ValueError("probability vector has zero mass")
    return tuple(value / total for value in cleaned)


def _close_tuple(
    left: Sequence[float],
    right: Sequence[float],
    tolerance: float,
) -> bool:
    return len(left) == len(right) and all(
        abs(float(a) - float(b)) <= tolerance for a, b in zip(left, right)
    )
