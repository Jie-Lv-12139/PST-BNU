from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass


class ValueCertificateError(ValueError):
    """Raised when a value-certificate preflight input is invalid."""


@dataclass(frozen=True)
class MinimizationValuePreflight:
    """Certificate-first decision record for a positive-cost minimization model."""

    reference_lower_bound: float
    reference_upper_bound: float
    candidate_upper_bound: float
    target_relative_improvement: float
    incumbent_relative_improvement: float
    certified_relative_improvement: float
    required_reference_lower_bound: float
    reference_lower_bound_shortfall: float
    relative_reference_lower_bound_shortfall: float
    certificate_margin: float
    reference_relative_gap: float
    decision: str

    def to_record(self) -> dict[str, float | str]:
        return asdict(self)


def evaluate_minimization_value_preflight(
    *,
    reference_lower_bound: float,
    reference_upper_bound: float,
    candidate_upper_bound: float,
    target_relative_improvement: float,
    absolute_tolerance: float = 1e-9,
) -> MinimizationValuePreflight:
    """Evaluate whether a candidate benefit is already globally certified.

    For a positive-cost minimization problem, let ``z0`` be the unknown optimum
    of a reference policy and ``z1`` the unknown optimum of a candidate policy.
    Given valid bounds ``L0 <= z0 <= U0`` and a feasible candidate objective
    ``U1 >= z1``, the relative benefit obeys

        (z0 - z1) / z0 >= (L0 - U1) / L0.

    A target benefit ``delta`` is therefore certified whenever

        U1 <= (1 - delta) L0.

    Equivalently, one may prove that the reference problem has no feasible point
    below the objective ceiling ``U1 / (1 - delta)``.  The returned record makes
    that threshold and the current lower-bound shortfall explicit so an expensive
    full discrete run can be blocked until the reference certificate is strong
    enough.
    """
    lower = _finite_float(reference_lower_bound, "reference lower bound")
    upper = _finite_float(reference_upper_bound, "reference upper bound")
    candidate = _finite_float(candidate_upper_bound, "candidate upper bound")
    target = _finite_float(
        target_relative_improvement,
        "target relative improvement",
    )
    tolerance = _finite_float(absolute_tolerance, "absolute tolerance")

    if tolerance < 0.0:
        raise ValueCertificateError("absolute tolerance must be nonnegative")
    if lower <= 0.0 or upper <= 0.0 or candidate <= 0.0:
        raise ValueCertificateError(
            "value preflight requires positive objective bounds"
        )
    if lower > upper + tolerance:
        raise ValueCertificateError(
            "reference lower bound exceeds reference upper bound"
        )
    if not 0.0 <= target < 1.0:
        raise ValueCertificateError(
            "target relative improvement must lie in [0, 1)"
        )

    incumbent_improvement = (upper - candidate) / upper
    certified_improvement = (lower - candidate) / lower
    required_lower = candidate / (1.0 - target)
    shortfall = max(0.0, required_lower - lower)
    relative_shortfall = shortfall / required_lower
    margin = (1.0 - target) * lower - candidate
    reference_gap = max(0.0, upper - lower) / upper

    if incumbent_improvement + tolerance < target:
        decision = "CANDIDATE_CANNOT_CERTIFY_TARGET"
    elif margin >= -tolerance:
        decision = "GO_VALUE_CERTIFIED"
    else:
        decision = "TIGHTEN_REFERENCE_BOUND_BEFORE_FULL_M"

    return MinimizationValuePreflight(
        reference_lower_bound=lower,
        reference_upper_bound=upper,
        candidate_upper_bound=candidate,
        target_relative_improvement=target,
        incumbent_relative_improvement=incumbent_improvement,
        certified_relative_improvement=certified_improvement,
        required_reference_lower_bound=required_lower,
        reference_lower_bound_shortfall=shortfall,
        relative_reference_lower_bound_shortfall=relative_shortfall,
        certificate_margin=margin,
        reference_relative_gap=reference_gap,
        decision=decision,
    )


def _finite_float(value: object, label: str) -> float:
    if isinstance(value, bool):
        raise ValueCertificateError(f"{label} must be finite")
    try:
        numeric = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueCertificateError(f"{label} must be finite") from exc
    if not math.isfinite(numeric):
        raise ValueCertificateError(f"{label} must be finite")
    return numeric


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate a certificate-first stop/go gate for a candidate policy "
            "in a positive-cost minimization problem."
        )
    )
    parser.add_argument("--reference-lower-bound", type=float, required=True)
    parser.add_argument("--reference-upper-bound", type=float, required=True)
    parser.add_argument("--candidate-upper-bound", type=float, required=True)
    parser.add_argument(
        "--target-relative-improvement",
        type=float,
        default=0.05,
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(tuple(sys.argv[1:] if argv is None else argv))
    try:
        preflight = evaluate_minimization_value_preflight(
            reference_lower_bound=args.reference_lower_bound,
            reference_upper_bound=args.reference_upper_bound,
            candidate_upper_bound=args.candidate_upper_bound,
            target_relative_improvement=args.target_relative_improvement,
        )
    except ValueCertificateError as exc:
        print(f"value-certificate preflight failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(preflight.to_record(), indent=2, sort_keys=True))
    return 0 if preflight.decision == "GO_VALUE_CERTIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
