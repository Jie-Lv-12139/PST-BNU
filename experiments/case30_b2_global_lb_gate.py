from __future__ import annotations

import math
import re
from typing import Any


_FINAL_SUMMARY = re.compile(
    r"Best objective\s+([^,]+),\s+best bound\s+([^,]+),\s+gap\s+(\S+)"
)
_TERMINATION_MARKERS = (
    "Optimization achieved user objective limit",
    "BestBdStop stopping criterion reached",
    "Optimal solution found",
    "Time limit reached",
    "Interrupted",
    "Sub-optimal termination",
)


def parse_gurobi_progress(text: str) -> dict[str, Any]:
    latest_progress: dict[str, Any] | None = None
    final_summary: dict[str, Any] | None = None
    termination: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = _FINAL_SUMMARY.search(line)
        if match is not None:
            final_summary = {
                "incumbent": _number_or_none(match.group(1)),
                "best_bound": _number_or_none(match.group(2)),
                "gap_percent": _percent_or_none(match.group(3)),
            }
        for marker in _TERMINATION_MARKERS:
            if marker in line:
                termination = marker
        progress = _progress_line(line)
        if progress is not None:
            latest_progress = progress

    selected = final_summary or latest_progress or {
        "incumbent": None,
        "best_bound": None,
        "gap_percent": None,
    }
    return {
        "incumbent": selected["incumbent"],
        "best_bound": selected["best_bound"],
        "gap_percent": selected["gap_percent"],
        "nodes_explored": (
            latest_progress["nodes_explored"]
            if latest_progress is not None else None
        ),
        "nodes_unexplored": (
            latest_progress["nodes_unexplored"]
            if latest_progress is not None else None
        ),
        "solver_seconds": (
            latest_progress["solver_seconds"]
            if latest_progress is not None else None
        ),
        "final_summary_found": final_summary is not None,
        "termination_marker": termination,
    }


def classify_b2_threshold(
    *,
    lower_bound: float | None,
    relaxation_incumbent: float | None,
    target: float,
) -> str:
    threshold = _required_finite(target, "target")
    lower = _optional_finite(lower_bound, "lower bound")
    incumbent = _optional_finite(
        relaxation_incumbent,
        "relaxation incumbent",
    )
    if lower is not None and lower >= threshold:
        return "PASS_B2_GLOBAL_LB_AT_LEAST_TARGET"
    if incumbent is not None and incumbent < threshold:
        return "NO_GO_B2_GLOBAL_RELAXATION_BELOW_TARGET"
    return "PARTIAL_B2_THRESHOLD_INTERVAL_UNRESOLVED"


def _progress_line(line: str) -> dict[str, Any] | None:
    tokens = line.split()
    if len(tokens) < 8 or not tokens[-1].endswith("s"):
        return None
    offset = 1 if tokens[0] in {"H", "*"} else 0
    if len(tokens) <= offset + 1:
        return None
    if not tokens[offset].isdigit() or not tokens[offset + 1].isdigit():
        return None
    incumbent = _number_or_none(tokens[-5])
    best_bound = _number_or_none(tokens[-4])
    gap = _percent_or_none(tokens[-3])
    solver_seconds = _seconds_or_none(tokens[-1])
    if best_bound is None and incumbent is None:
        return None
    return {
        "nodes_explored": int(tokens[offset]),
        "nodes_unexplored": int(tokens[offset + 1]),
        "incumbent": incumbent,
        "best_bound": best_bound,
        "gap_percent": gap,
        "solver_seconds": solver_seconds,
    }


def _number_or_none(raw: str) -> float | None:
    token = raw.strip()
    if token in {"-", "inf", "+inf", "-inf"}:
        return None
    try:
        value = float(token)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _percent_or_none(raw: str) -> float | None:
    return _number_or_none(raw.strip().removesuffix("%"))


def _seconds_or_none(raw: str) -> float | None:
    return _number_or_none(raw.strip().removesuffix("s"))


def _required_finite(value: float, label: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ):
        raise ValueError(f"B2 {label} must be finite")
    return float(value)


def _optional_finite(
    value: float | None,
    label: str,
) -> float | None:
    if value is None:
        return None
    return _required_finite(value, label)
