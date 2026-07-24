from __future__ import annotations

import math
import re
from typing import Any

from experiments.case30_b2_global_lb_gate import (
    classify_b2_threshold,
    parse_gurobi_progress,
)


_CONSTRAINT_VIOLATION = re.compile(
    r"max constraint violation\s+\(([^)]+)\)\s+exceeds tolerance",
    flags=re.IGNORECASE,
)
_MODEL_FINGERPRINT = re.compile(r"Model fingerprint:\s+(\S+)")
_NUMERIC_FOCUS = re.compile(r"^\s*NumericFocus\s+(\d+)\s*$")
_FATAL_NUMERICAL_MARKERS = (
    "Numerical trouble encountered",
    "Numeric error",
    "unscaled primal violation",
    "unscaled dual violation",
)


def parse_numeric_robustness(text: str) -> dict[str, Any]:
    progress = parse_gurobi_progress(text)
    maximum_constraint_violation: float | None = None
    model_fingerprint: str | None = None
    numeric_focus: int | None = None
    fatal_markers: list[str] = []
    for line in text.splitlines():
        match = _CONSTRAINT_VIOLATION.search(line)
        if match is not None:
            candidate = _optional_finite(match.group(1))
            if candidate is not None:
                maximum_constraint_violation = max(
                    candidate,
                    maximum_constraint_violation or 0.0,
                )
        match = _MODEL_FINGERPRINT.search(line)
        if match is not None:
            model_fingerprint = match.group(1)
        match = _NUMERIC_FOCUS.match(line)
        if match is not None:
            numeric_focus = int(match.group(1))
        for marker in _FATAL_NUMERICAL_MARKERS:
            if marker.lower() in line.lower() and marker not in fatal_markers:
                fatal_markers.append(marker)
    return {
        **progress,
        "numeric_focus": numeric_focus,
        "model_fingerprint": model_fingerprint,
        "large_matrix_coefficient_range_warning": (
            "Model contains large matrix coefficient range" in text
        ),
        "maximum_logged_constraint_violation": (
            maximum_constraint_violation
        ),
        "fatal_numerical_markers": fatal_markers,
    }


def classify_numeric_robustness(
    *,
    lower_bound: float | None,
    relaxation_incumbent: float | None,
    target: float,
    final_summary_found: bool,
    fatal_numerical_markers: list[str] | tuple[str, ...],
    maximum_logged_constraint_violation: float | None,
    maximum_allowed_constraint_violation: float,
) -> str:
    allowed = _required_nonnegative_finite(
        maximum_allowed_constraint_violation,
        "maximum allowed constraint violation",
    )
    violation = _optional_finite(maximum_logged_constraint_violation)
    numerical_gate_passes = (
        not fatal_numerical_markers
        and (violation is None or violation <= allowed)
    )
    if not final_summary_found or not numerical_gate_passes:
        return "PARTIAL_B2_NUMERICAL_ROBUSTNESS_NOT_CERTIFIED"
    base = classify_b2_threshold(
        lower_bound=lower_bound,
        relaxation_incumbent=relaxation_incumbent,
        target=target,
    )
    if base == "PASS_B2_GLOBAL_LB_AT_LEAST_TARGET":
        return "PASS_B2_NUMERICAL_ROBUSTNESS_AT_LEAST_TARGET"
    if base == "NO_GO_B2_GLOBAL_RELAXATION_BELOW_TARGET":
        return "NO_GO_B2_NUMERIC_REPEAT_RELAXATION_BELOW_TARGET"
    return "PARTIAL_B2_NUMERIC_REPEAT_THRESHOLD_INTERVAL_UNRESOLVED"


def _optional_finite(value: Any) -> float | None:
    if value is None:
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    return numeric if math.isfinite(numeric) else None


def _required_nonnegative_finite(value: Any, label: str) -> float:
    numeric = _optional_finite(value)
    if (
        isinstance(value, bool)
        or numeric is None
        or numeric < 0.0
    ):
        raise ValueError(f"B2 {label} must be nonnegative and finite")
    return numeric
