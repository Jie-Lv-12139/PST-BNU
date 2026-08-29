from __future__ import annotations

import json
import math
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


DEFAULT_MAXIMUM_GAP_PERCENT = 2.0
DEFAULT_MINIMUM_ECONOMIC_IMPROVEMENT_FRACTION = 0.05
DEFAULT_MINIMUM_BENEFIT_MINUS_GAP_FRACTION = 0.02


class FormalResultAuditError(ValueError):
    """Raised when a formal-result payload cannot be audited safely."""


def incumbent_relative_improvement(
    reference_upper_bound: float,
    candidate_upper_bound: float,
) -> float:
    """Diagnostic drop relative to a feasible reference incumbent.

    This quantity is not, by itself, a certified improvement over the optimum
    of the reference problem.  It is retained only so reports can distinguish
    incumbent-to-incumbent progress from a mathematically certified benefit.
    """
    reference = _finite_float(reference_upper_bound, "reference upper bound")
    candidate = _finite_float(candidate_upper_bound, "candidate upper bound")
    return (reference - candidate) / max(abs(reference), 1e-12)


def certified_relative_improvement(
    reference_lower_bound: float,
    candidate_upper_bound: float,
) -> float:
    """Conservative improvement certificate for a minimization problem.

    Let z0 be the unknown optimal zero-tap objective and z1 the unknown optimal
    candidate objective.  If L0 <= z0 and U1 >= z1, then

        (L0 - U1) / |L0|

    is a conservative lower bound on the relative improvement whenever the
    positive-cost reference convention used by the case118 experiment holds.
    A loose zero-tap incumbent must therefore never replace L0 in this gate.
    """
    reference = _finite_float(reference_lower_bound, "reference lower bound")
    candidate = _finite_float(candidate_upper_bound, "candidate upper bound")
    if reference <= 0.0:
        raise FormalResultAuditError(
            "case118 certified improvement requires a positive reference "
            "lower bound"
        )
    return (reference - candidate) / reference


def persistent_master_is_certified(model_build_count: object) -> bool:
    """A persistent master must be built exactly once, not at most once."""
    return (
        isinstance(model_build_count, int)
        and not isinstance(model_build_count, bool)
        and model_build_count == 1
    )


def explicit_zero_oracle_is_certified(row: Mapping[str, Any]) -> bool:
    """Require zero-specific execution evidence rather than a total call count.

    Existing formal-v2 rows do not yet serialize this evidence.  Missing data
    intentionally fail closed; ``scenario_oracle_calls > 0`` is insufficient
    because it does not identify which tap vector received a full oracle.
    """
    count = row.get("zero_tap_full_oracle_count")
    tap = row.get("initial_full_oracle_tap_vector")
    if (
        not isinstance(count, int)
        or isinstance(count, bool)
        or count <= 0
        or not isinstance(tap, Sequence)
        or isinstance(tap, (str, bytes))
    ):
        return False
    try:
        normalized_tap = tuple(int(value) for value in tap)
    except (TypeError, ValueError, OverflowError):
        return False
    return normalized_tap == (0, 0, 0, 0)


def audit_case118_formal_record(
    record: Mapping[str, Any],
    *,
    maximum_gap_percent: float = DEFAULT_MAXIMUM_GAP_PERCENT,
    minimum_economic_improvement_fraction: float = (
        DEFAULT_MINIMUM_ECONOMIC_IMPROVEMENT_FRACTION
    ),
    minimum_benefit_minus_gap_fraction: float = (
        DEFAULT_MINIMUM_BENEFIT_MINUS_GAP_FRACTION
    ),
) -> dict[str, Any]:
    """Re-audit a case118 formal payload without trusting its PASS label.

    The auditor preserves the original non-economic gates but replaces the
    three confirmed weak gates: economic benefit, persistent-master evidence,
    and zero-oracle evidence.  It also requires the serialized M row itself to
    be PASS.  Any missing required field raises an error or fails closed.
    """
    if not isinstance(record, Mapping):
        raise FormalResultAuditError("formal result must be a mapping")
    zero = _required_mapping(record, "zero_incumbent")
    benchmark = _required_mapping(record, "benchmark")
    rows = benchmark.get("rows")
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
        raise FormalResultAuditError("benchmark rows are missing")
    rows_by_method: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise FormalResultAuditError("benchmark row is not a mapping")
        method = row.get("method")
        if not isinstance(method, str) or method in rows_by_method:
            raise FormalResultAuditError("benchmark methods are missing or duplicated")
        rows_by_method[method] = row
    if "M" not in rows_by_method:
        raise FormalResultAuditError("formal result has no M row")
    m_row = rows_by_method["M"]

    zero_upper = _finite_mapping_float(zero, "objective")
    zero_lower = _finite_mapping_float(zero, "lower_bound")
    candidate_upper = _finite_mapping_float(m_row, "upper_bound")
    candidate_lower = _finite_mapping_float(m_row, "lower_bound")
    reported_gap_percent = _finite_mapping_float(m_row, "gap_percent")
    if reported_gap_percent < 0.0:
        raise FormalResultAuditError("candidate gap percent is negative")

    diagnostic_improvement = incumbent_relative_improvement(
        zero_upper,
        candidate_upper,
    )
    certified_improvement = certified_relative_improvement(
        zero_lower,
        candidate_upper,
    )
    certified_gap_fraction = reported_gap_percent / 100.0

    original_checks_value = record.get("checks", {})
    if not isinstance(original_checks_value, Mapping):
        raise FormalResultAuditError("formal checks are not a mapping")
    original_checks = {
        str(name): bool(value)
        for name, value in original_checks_value.items()
    }
    superseded = {
        "material_economic_improvement",
        "benefit_exceeds_certified_gap",
        "persistent_master",
        "full_zero_luo_oracle_still_solved",
    }
    checks = {
        name: value
        for name, value in original_checks.items()
        if name not in superseded
    }
    checks.update({
        "zero_reference_interval_ordered": zero_lower <= zero_upper + 1e-6,
        "candidate_interval_ordered": (
            candidate_lower <= candidate_upper + 1e-6
        ),
        "gap_at_most_two_percent_recomputed": (
            reported_gap_percent <= float(maximum_gap_percent)
        ),
        "material_economic_improvement_certified": (
            certified_improvement
            >= float(minimum_economic_improvement_fraction)
        ),
        "benefit_exceeds_certified_gap_recomputed": (
            certified_improvement - certified_gap_fraction
            >= float(minimum_benefit_minus_gap_fraction)
        ),
        "m_row_status_pass": m_row.get("status") == "PASS",
        "persistent_master_exactly_once": persistent_master_is_certified(
            m_row.get("master_model_build_count")
        ),
        "full_zero_luo_oracle_explicitly_proven": (
            explicit_zero_oracle_is_certified(m_row)
        ),
    })

    return {
        "schema_version": "case118_h2_formal_independent_audit_v1",
        "status": "PASS" if all(checks.values()) else "FAIL_CLOSED",
        "diagnostics": {
            "zero_upper_bound": zero_upper,
            "zero_lower_bound": zero_lower,
            "zero_relative_gap": (
                max(0.0, zero_upper - zero_lower)
                / max(abs(zero_upper), 1e-12)
            ),
            "candidate_upper_bound": candidate_upper,
            "candidate_lower_bound": candidate_lower,
            "candidate_gap_percent": reported_gap_percent,
            "incumbent_relative_improvement_fraction": (
                diagnostic_improvement
            ),
            "certified_relative_improvement_fraction": (
                certified_improvement
            ),
            "certified_benefit_minus_candidate_gap_fraction": (
                certified_improvement - certified_gap_fraction
            ),
        },
        "checks": checks,
        "failed_checks": [
            name for name, passed in checks.items() if not passed
        ],
    }


def _required_mapping(
    mapping: Mapping[str, Any],
    key: str,
) -> Mapping[str, Any]:
    value = mapping.get(key)
    if not isinstance(value, Mapping):
        raise FormalResultAuditError(f"formal result is missing {key}")
    return value


def _finite_mapping_float(mapping: Mapping[str, Any], key: str) -> float:
    if key not in mapping:
        raise FormalResultAuditError(f"formal result is missing {key}")
    return _finite_float(mapping[key], key)


def _finite_float(value: object, label: str) -> float:
    if isinstance(value, bool):
        raise FormalResultAuditError(f"{label} must be finite")
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise FormalResultAuditError(f"{label} must be finite") from exc
    if not math.isfinite(numeric):
        raise FormalResultAuditError(f"{label} must be finite")
    return numeric


def main(argv: Sequence[str] | None = None) -> int:
    arguments = tuple(sys.argv[1:] if argv is None else argv)
    if len(arguments) != 1:
        print(
            "usage: python -m pst_decomp.formal_result_audit RESULT.json",
            file=sys.stderr,
        )
        return 2
    path = Path(arguments[0])
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        audit = audit_case118_formal_record(record)
    except (OSError, json.JSONDecodeError, FormalResultAuditError) as exc:
        print(f"formal result audit failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(audit, indent=2, sort_keys=True, allow_nan=False))
    return 0 if audit["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
