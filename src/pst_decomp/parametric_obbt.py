from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from .toy import AffineCut


TOLERANCE = 1e-8


@dataclass(frozen=True)
class LinearParametricRelaxation:
    """Linear relaxation in the convention A x >= b - B y."""

    a_matrix: tuple[tuple[float, ...], ...]
    b_vector: tuple[float, ...]
    b_matrix: tuple[tuple[float, ...], ...]
    variable_names: tuple[str, ...]
    y_names: tuple[str, ...]

    def __post_init__(self) -> None:
        row_count = len(self.a_matrix)
        if row_count == 0:
            raise ValueError("relaxation must have at least one row")
        if len(self.b_vector) != row_count or len(self.b_matrix) != row_count:
            raise ValueError("A, b, and B row counts must match")
        if any(len(row) != len(self.variable_names) for row in self.a_matrix):
            raise ValueError("all A rows must match variable count")
        if any(len(row) != len(self.y_names) for row in self.b_matrix):
            raise ValueError("all B rows must match y count")

    @property
    def row_count(self) -> int:
        return len(self.a_matrix)

    @property
    def x_dim(self) -> int:
        return len(self.variable_names)

    @property
    def y_dim(self) -> int:
        return len(self.y_names)

    def variable_index(self, name: str) -> int:
        try:
            return self.variable_names.index(name)
        except ValueError as exc:
            raise ValueError(f"unknown relaxation variable: {name}") from exc


@dataclass(frozen=True)
class ParametricOBBTCut:
    sense: Literal["lower", "upper"]
    variable_name: str
    variable_index: int
    bound_coefficients: tuple[float, ...]
    bound_constant: float
    r_coefficients: tuple[float, ...]
    q_coefficients: tuple[float, ...]
    rhs: float
    dual: tuple[float, ...]
    source_dual_status: str

    def bound_value(self, y: Sequence[int | float]) -> float:
        _check_width("y", y, len(self.bound_coefficients))
        return float(
            self.bound_constant
            + sum(coef * float(bit) for coef, bit in zip(self.bound_coefficients, y))
        )

    def linear_form_value(
        self,
        y: Sequence[int | float],
        x: Sequence[float],
    ) -> float:
        _check_width("y", y, len(self.r_coefficients))
        _check_width("x", x, len(self.q_coefficients))
        return float(
            sum(coef * float(value) for coef, value in zip(self.r_coefficients, y))
            + sum(coef * float(value) for coef, value in zip(self.q_coefficients, x))
        )

    def is_satisfied(
        self,
        y: Sequence[int | float],
        x: Sequence[float],
        tolerance: float = TOLERANCE,
    ) -> bool:
        return self.linear_form_value(y, x) + tolerance >= self.rhs


@dataclass(frozen=True)
class ParametricOBBTValidation:
    status: str
    lower_cut: ParametricOBBTCut
    upper_cut: ParametricOBBTCut
    recourse_cut: AffineCut
    lower_cut_valid_all_y: bool
    upper_cut_valid_all_y: bool
    recourse_dual_uses_parametric_cut: bool
    y_count: int
    feasible_point_count: int


def generate_parametric_obbt_cut(
    relaxation: LinearParametricRelaxation,
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    dual: Sequence[float],
    tolerance: float = TOLERANCE,
    source_dual_status: str = "provided",
) -> ParametricOBBTCut:
    dual_tuple = tuple(float(value) for value in dual)
    _check_width("dual", dual_tuple, relaxation.row_count)
    if any(value < -tolerance for value in dual_tuple):
        raise ValueError("dual certificate must be nonnegative")

    variable_index = relaxation.variable_index(variable_name)
    target_sign = 1.0 if sense == "lower" else -1.0
    stationarity = _transpose_matvec(relaxation.a_matrix, dual_tuple)
    target = tuple(
        target_sign if idx == variable_index else 0.0
        for idx in range(relaxation.x_dim)
    )
    if not _close_tuple(stationarity, target, tolerance):
        raise ValueError("dual certificate does not satisfy A^T lambda = +/- e_j")

    b_dot_dual = _dot(relaxation.b_vector, dual_tuple)
    b_transpose_dual = _transpose_matvec(relaxation.b_matrix, dual_tuple)
    unit_q = tuple(1.0 if idx == variable_index else 0.0 for idx in range(relaxation.x_dim))

    if sense == "lower":
        bound_coefficients = tuple(-value for value in b_transpose_dual)
        bound_constant = b_dot_dual
        r_coefficients = tuple(-value for value in bound_coefficients)
        q_coefficients = unit_q
        rhs = bound_constant
    elif sense == "upper":
        bound_coefficients = b_transpose_dual
        bound_constant = -b_dot_dual
        r_coefficients = bound_coefficients
        q_coefficients = tuple(-value for value in unit_q)
        rhs = -bound_constant
    else:
        raise ValueError("sense must be 'lower' or 'upper'")

    return ParametricOBBTCut(
        sense=sense,
        variable_name=variable_name,
        variable_index=variable_index,
        bound_coefficients=tuple(float(value) for value in bound_coefficients),
        bound_constant=float(bound_constant),
        r_coefficients=tuple(float(value) for value in r_coefficients),
        q_coefficients=tuple(float(value) for value in q_coefficients),
        rhs=float(rhs),
        dual=dual_tuple,
        source_dual_status=source_dual_status,
    )


def solve_parametric_obbt_cut(
    relaxation: LinearParametricRelaxation,
    *,
    variable_name: str,
    sense: Literal["lower", "upper"],
    y_fixed: Sequence[int | float],
    tolerance: float = TOLERANCE,
) -> ParametricOBBTCut:
    _check_width("y_fixed", y_fixed, relaxation.y_dim)
    try:
        from scipy.optimize import linprog
    except ImportError as exc:
        raise RuntimeError("scipy is required to solve OBBT dual LPs") from exc

    target_sign = 1.0 if sense == "lower" else -1.0
    variable_index = relaxation.variable_index(variable_name)
    objective = tuple(
        -(relaxation.b_vector[row] - _dot(relaxation.b_matrix[row], y_fixed))
        for row in range(relaxation.row_count)
    )
    equality_matrix = tuple(
        tuple(relaxation.a_matrix[row][col] for row in range(relaxation.row_count))
        for col in range(relaxation.x_dim)
    )
    equality_rhs = tuple(
        target_sign if idx == variable_index else 0.0
        for idx in range(relaxation.x_dim)
    )

    result = linprog(
        c=objective,
        A_eq=equality_matrix,
        b_eq=equality_rhs,
        bounds=[(0.0, None)] * relaxation.row_count,
        method="highs",
    )
    if not result.success:
        raise ValueError(f"OBBT dual LP failed: {result.message}")

    return generate_parametric_obbt_cut(
        relaxation,
        variable_name=variable_name,
        sense=sense,
        dual=tuple(float(value) for value in result.x),
        tolerance=tolerance,
        source_dual_status="optimal",
    )


def validate_parametric_cut_on_points(
    cut: ParametricOBBTCut,
    points: Sequence[tuple[Sequence[int | float], Sequence[float]]],
    tolerance: float = TOLERANCE,
) -> bool:
    return all(cut.is_satisfied(y, x, tolerance) for y, x in points)


def build_recourse_lower_bound_from_duals(
    *,
    objective: Sequence[float],
    recourse_matrix: Sequence[Sequence[float]],
    recourse_rhs: Sequence[float],
    technology_matrix: Sequence[Sequence[float]],
    parametric_cuts: Sequence[ParametricOBBTCut],
    recourse_dual: Sequence[float],
    parametric_dual: Sequence[float],
    tolerance: float = TOLERANCE,
) -> AffineCut:
    q = tuple(float(value) for value in objective)
    w_matrix = _normalize_matrix(recourse_matrix, len(q))
    rhs = tuple(float(value) for value in recourse_rhs)
    tech = tuple(tuple(float(value) for value in row) for row in technology_matrix)
    recourse_lambda = tuple(float(value) for value in recourse_dual)
    param_mu = tuple(float(value) for value in parametric_dual)

    if len(w_matrix) != len(rhs) or len(w_matrix) != len(tech):
        raise ValueError("recourse matrix, rhs, and technology row counts must match")
    if len(recourse_lambda) != len(w_matrix):
        raise ValueError("recourse dual width must match recourse rows")
    if len(param_mu) != len(parametric_cuts):
        raise ValueError("parametric dual width must match parametric cuts")
    if any(value < -tolerance for value in recourse_lambda + param_mu):
        raise ValueError("recourse and parametric duals must be nonnegative")

    y_dim = _infer_y_dim(tech, parametric_cuts)
    stationarity = [0.0 for _ in q]
    for row, multiplier in zip(w_matrix, recourse_lambda):
        for idx, value in enumerate(row):
            stationarity[idx] += multiplier * value
    for cut, multiplier in zip(parametric_cuts, param_mu):
        _check_width("parametric cut q", cut.q_coefficients, len(q))
        for idx, value in enumerate(cut.q_coefficients):
            stationarity[idx] += multiplier * value
    if not _close_tuple(tuple(stationarity), q, tolerance):
        raise ValueError("dual multipliers do not reproduce the recourse objective")

    coefficients = [0.0 for _ in range(y_dim)]
    for row, multiplier in zip(tech, recourse_lambda):
        _check_width("technology row", row, y_dim)
        for idx, value in enumerate(row):
            coefficients[idx] -= multiplier * value
    constant = _dot(rhs, recourse_lambda)
    for cut, multiplier in zip(parametric_cuts, param_mu):
        _check_width("parametric cut R", cut.r_coefficients, y_dim)
        for idx, value in enumerate(cut.r_coefficients):
            coefficients[idx] -= multiplier * value
        constant += multiplier * cut.rhs

    return AffineCut(
        coefficients=tuple(float(value) for value in coefficients),
        constant=float(constant),
        source="recourse_dual_parametric",
    )


def build_sample_parametric_obbt_validation() -> ParametricOBBTValidation:
    relaxation = LinearParametricRelaxation(
        a_matrix=((1.0,), (-1.0,)),
        b_vector=(1.0, -5.0),
        b_matrix=((2.0, -1.0), (1.0, -1.0)),
        variable_names=("z",),
        y_names=("build_a", "build_b"),
    )
    lower = solve_parametric_obbt_cut(
        relaxation,
        variable_name="z",
        sense="lower",
        y_fixed=(1, 0),
    )
    upper = solve_parametric_obbt_cut(
        relaxation,
        variable_name="z",
        sense="upper",
        y_fixed=(1, 0),
    )
    points = _sample_feasible_points()
    recourse_cut = build_recourse_lower_bound_from_duals(
        objective=(1.0,),
        recourse_matrix=(),
        recourse_rhs=(),
        technology_matrix=(),
        parametric_cuts=(lower,),
        recourse_dual=(),
        parametric_dual=(1.0,),
    )
    lower_valid = validate_parametric_cut_on_points(lower, points)
    upper_valid = validate_parametric_cut_on_points(upper, points)
    recourse_uses_parametric = (
        recourse_cut.coefficients == lower.bound_coefficients
        and abs(recourse_cut.constant - lower.bound_constant) <= TOLERANCE
    )
    status = "PASS" if lower_valid and upper_valid and recourse_uses_parametric else "FAIL"
    return ParametricOBBTValidation(
        status=status,
        lower_cut=lower,
        upper_cut=upper,
        recourse_cut=recourse_cut,
        lower_cut_valid_all_y=lower_valid,
        upper_cut_valid_all_y=upper_valid,
        recourse_dual_uses_parametric_cut=recourse_uses_parametric,
        y_count=4,
        feasible_point_count=len(points),
    )


def render_parametric_obbt_report(result: ParametricOBBTValidation) -> str:
    lines = [
        "# Parametric OBBT Validation",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `parametric_obbt_dual_cut_generation`",
        "- limitation: `toy linear-conic evidence before AC SOCP integration`",
        "",
        "## Generated Cuts",
        "",
        _format_cut("lower", result.lower_cut),
        _format_cut("upper", result.upper_cut),
        "",
        "## All-y Validity",
        "",
        f"- binary_y_vectors_checked: `{result.y_count}`",
        f"- feasible_points_checked: `{result.feasible_point_count}`",
        f"- lower_cut_valid_all_y: `{result.lower_cut_valid_all_y}`",
        f"- upper_cut_valid_all_y: `{result.upper_cut_valid_all_y}`",
        "",
        "## Luo-Mehrotra Recourse Link",
        "",
        f"- recourse_dual_uses_parametric_cut: `{result.recourse_dual_uses_parametric_cut}`",
        f"- recourse_coefficients: `{result.recourse_cut.coefficients}`",
        f"- recourse_constant: `{result.recourse_cut.constant:.10f}`",
        "",
        "## Interpretation",
        "",
        "This report verifies the planned pOBBT object directly: OBBT dual",
        "certificates generate lower and upper affine bounds, each bound is",
        "stored as `R y + Q x >= s`, and the resulting `Q x >= s - R y` row",
        "contributes through its dual multiplier to a recourse lower bound.",
    ]
    return "\n".join(lines) + "\n"


def _check_width(name: str, values: Sequence[object], expected: int) -> None:
    if len(values) != expected:
        raise ValueError(f"{name} width must be {expected}")


def _dot(left: Sequence[float], right: Sequence[float]) -> float:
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


def _close_tuple(
    left: Sequence[float],
    right: Sequence[float],
    tolerance: float,
) -> bool:
    return len(left) == len(right) and all(
        abs(float(a) - float(b)) <= tolerance for a, b in zip(left, right)
    )


def _normalize_matrix(
    matrix: Sequence[Sequence[float]],
    width: int,
) -> tuple[tuple[float, ...], ...]:
    rows = tuple(tuple(float(value) for value in row) for row in matrix)
    if any(len(row) != width for row in rows):
        raise ValueError("matrix row width does not match objective width")
    return rows


def _infer_y_dim(
    technology_matrix: Sequence[Sequence[float]],
    cuts: Sequence[ParametricOBBTCut],
) -> int:
    if technology_matrix:
        return len(technology_matrix[0])
    if cuts:
        return len(cuts[0].r_coefficients)
    return 0


def _sample_feasible_points() -> tuple[tuple[tuple[int, int], tuple[float]], ...]:
    points: list[tuple[tuple[int, int], tuple[float]]] = []
    for y0 in (0, 1):
        for y1 in (0, 1):
            y = (y0, y1)
            lower = 1.0 - 2.0 * y0 + y1
            upper = 5.0 + y0 - y1
            points.extend(
                (
                    (y, (lower,)),
                    (y, ((lower + upper) / 2.0,)),
                    (y, (upper,)),
                )
            )
    return tuple(points)


def _format_cut(label: str, cut: ParametricOBBTCut) -> str:
    return "\n".join(
        (
            f"### {label.title()} Cut",
            "",
            f"- sense: `{cut.sense}`",
            f"- variable: `{cut.variable_name}`",
            f"- bound_coefficients: `{cut.bound_coefficients}`",
            f"- bound_constant: `{cut.bound_constant:.10f}`",
            f"- r_coefficients: `{cut.r_coefficients}`",
        f"- q_coefficients: `{cut.q_coefficients}`",
        f"- rhs: `{cut.rhs:.10f}`",
        f"- source_dual_status: `{cut.source_dual_status}`",
        "",
    )
    )
