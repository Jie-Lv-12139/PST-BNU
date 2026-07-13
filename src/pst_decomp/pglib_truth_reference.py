from __future__ import annotations

import hashlib
import itertools
import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

from .matpower_acopf import MatpowerACOPFResult
from .matpower_network import MatpowerPSTCase
from .pglib_truth_audit import (
    PGLibACTruthAudit,
    PGLibTapLowerBoundCertificate,
    build_pglib_ac_truth_audit,
)


STRICT_TRUTH_CLAIM_SCOPE = "STRICT_B1_AC_KOCUK_TRUTH_CLOSURE"
STRICT_TRUTH_ACCEPTANCE_RULE = (
    "native_gurobi_objbound_plus_psd_sep_s_plus_normalized_coverage"
)
STRICT_TRUTH_DIAGNOSTICS = (
    "dual_gap",
    "max_constraint_violation",
)


@dataclass(frozen=True)
class PrecomputedPGLibTruthAudit:
    artifact_path: str
    artifact_sha256: str
    claim_scope: str
    network_name: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    tap_domains: tuple[tuple[int, ...], ...]
    tap_steps_deg: tuple[float, ...]
    tap_cost: float
    audit: PGLibACTruthAudit


def load_precomputed_pglib_truth_audit(
    artifact_path: str | Path,
) -> PrecomputedPGLibTruthAudit:
    path = Path(artifact_path)
    if not path.is_file():
        raise ValueError(f"truth reference artifact does not exist: {path}")
    raw = path.read_bytes()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("truth reference artifact must be valid UTF-8 JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("truth reference artifact must contain a JSON object")

    _require_equal(payload, "status", "PASS")
    _require_equal(payload, "claim_scope", STRICT_TRUTH_CLAIM_SCOPE)
    _require_equal(
        payload,
        "certificate_acceptance_rule",
        STRICT_TRUTH_ACCEPTANCE_RULE,
    )
    diagnostics = payload.get("certificate_diagnostics_not_used_as_bounds")
    if diagnostics != list(STRICT_TRUTH_DIAGNOSTICS):
        raise _reference_error("certificate diagnostic declaration is invalid")

    branch_indices = _integer_tuple(
        payload.get("pst_branch_indices"),
        "PST branch indices",
    )
    tap_domains = _tap_domains(payload.get("tap_domains"), len(branch_indices))
    tap_steps = _float_tuple(
        payload.get("tap_steps_deg"),
        "tap steps",
        expected_length=len(branch_indices),
        positive=True,
    )
    tap_cost = _finite_float(payload, "tap_cost")
    if tap_cost != 0.0:
        raise _reference_error("tap cost must be exactly zero")

    audit_record = payload.get("truth_tap_audit")
    if not isinstance(audit_record, dict):
        raise _reference_error("strict truth audit is missing")
    audit = _reconstruct_strict_audit(audit_record, tap_domains)
    _validate_kocuk_provenance(payload, audit)

    return PrecomputedPGLibTruthAudit(
        artifact_path=str(path),
        artifact_sha256=hashlib.sha256(raw).hexdigest(),
        claim_scope=STRICT_TRUTH_CLAIM_SCOPE,
        network_name=_nonempty_string(payload, "case"),
        dataset_version=_nonempty_string(payload, "dataset_version"),
        source_sha256=_sha256(payload, "source_sha256"),
        pst_branch_indices=branch_indices,
        tap_domains=tap_domains,
        tap_steps_deg=tap_steps,
        tap_cost=tap_cost,
        audit=audit,
    )


def validate_precomputed_pglib_truth_audit(
    study: MatpowerPSTCase,
    reference: PrecomputedPGLibTruthAudit,
) -> PGLibACTruthAudit:
    if not isinstance(reference, PrecomputedPGLibTruthAudit):
        raise ValueError(
            "precomputed B1 truth requires a PrecomputedPGLibTruthAudit "
            "provenance wrapper"
        )
    if reference.claim_scope != STRICT_TRUTH_CLAIM_SCOPE:
        raise ValueError("precomputed B1 truth claim scope is not strict Scheme-A")
    if not _is_sha256(reference.artifact_sha256):
        raise ValueError("precomputed B1 truth artifact SHA-256 is invalid")

    network = study.network
    if (
        reference.network_name,
        reference.dataset_version,
        reference.source_sha256,
    ) != (
        network.name,
        network.dataset_version,
        network.source_sha256,
    ):
        raise ValueError("precomputed B1 truth network provenance does not match")

    expected_branches = tuple(
        device.branch_index for device in study.pst_devices
    )
    expected_domains = tuple(device.tap_values for device in study.pst_devices)
    expected_steps = tuple(float(device.step_deg) for device in study.pst_devices)
    if reference.pst_branch_indices != expected_branches:
        raise ValueError("precomputed B1 truth PST branches do not match")
    if reference.tap_domains != expected_domains:
        raise ValueError("precomputed B1 truth tap domains do not match")
    if reference.tap_steps_deg != expected_steps:
        raise ValueError("precomputed B1 truth tap steps do not match")
    if reference.tap_cost != 0.0:
        raise ValueError("precomputed B1 truth tap cost must be exactly zero")

    audit = reference.audit
    if (
        not isinstance(audit, PGLibACTruthAudit)
        or audit.status != "PASS"
        or audit.coverage_status != "COMPLETE"
        or not audit.objective_gap_closed
        or not audit.tap_identity_certified
        or audit.certified_truth_tap_vector is None
        or audit.certified_truth_objective is None
    ):
        raise ValueError("precomputed B1 truth requires a strict PASS audit")

    expected_taps = tuple(itertools.product(*expected_domains))
    result_taps = tuple(tuple(result.tap_vector) for result in audit.results)
    row_taps = tuple(row.tap_vector for row in audit.tap_rows)
    if (
        len(result_taps) != len(expected_taps)
        or frozenset(result_taps) != frozenset(expected_taps)
        or len(row_taps) != len(expected_taps)
        or frozenset(row_taps) != frozenset(expected_taps)
    ):
        raise ValueError("precomputed B1 truth does not cover the exact tap domains")
    try:
        recomputed = build_pglib_ac_truth_audit(
            audit.results,
            global_gap_tolerance=audit.global_gap_tolerance,
            physical_tolerance=audit.physical_tolerance,
            tap_separation_tolerance=audit.tap_separation_tolerance,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "precomputed B1 truth audit is internally inconsistent"
        ) from exc
    recomputed_record = {
        key: value
        for key, value in recomputed.to_record().items()
        if key != "wall_seconds"
    }
    audit_record = {
        key: value
        for key, value in audit.to_record().items()
        if key != "wall_seconds"
    }
    if (
        recomputed_record != audit_record
        or not math.isclose(
            recomputed.wall_seconds,
            audit.wall_seconds,
            rel_tol=0.0,
            abs_tol=1e-6,
        )
    ):
        raise ValueError("precomputed B1 truth audit is internally inconsistent")
    winner = next(
        (
            result
            for result in audit.results
            if tuple(result.tap_vector) == audit.certified_truth_tap_vector
        ),
        None,
    )
    if (
        winner is None
        or not math.isfinite(winner.objective)
        or not math.isclose(
            winner.objective,
            audit.certified_truth_objective,
            rel_tol=0.0,
            abs_tol=1e-9,
        )
    ):
        raise ValueError("precomputed B1 truth winner objective is inconsistent")
    return audit


def _reconstruct_strict_audit(
    record: dict[str, object],
    tap_domains: tuple[tuple[int, ...], ...],
) -> PGLibACTruthAudit:
    raw_rows = record.get("tap_rows")
    if not isinstance(raw_rows, list) or not raw_rows:
        raise _reference_error("strict truth tap rows are missing")
    results = tuple(_result_from_row(row, len(tap_domains)) for row in raw_rows)
    expected_taps = tuple(itertools.product(*tap_domains))
    actual_taps = tuple(result.tap_vector for result in results)
    if (
        len(actual_taps) != len(expected_taps)
        or len(frozenset(actual_taps)) != len(actual_taps)
        or frozenset(actual_taps) != frozenset(expected_taps)
    ):
        raise _reference_error("tap rows do not cover the exact Cartesian domain")

    audit = build_pglib_ac_truth_audit(
        results,
        global_gap_tolerance=_nonnegative_float(
            record,
            "global_gap_tolerance",
        ),
        physical_tolerance=_nonnegative_float(record, "physical_tolerance"),
        tap_separation_tolerance=_nonnegative_float(
            record,
            "tap_separation_tolerance",
        ),
    )
    claimed_wall = _nonnegative_float(record, "wall_seconds")
    if not math.isclose(
        audit.wall_seconds,
        claimed_wall,
        rel_tol=0.0,
        abs_tol=1e-6,
    ):
        raise _reference_error("truth wall time is inconsistent with tap rows")
    audit = replace(audit, wall_seconds=claimed_wall)
    _validate_claimed_audit(record, audit)
    return audit


def _result_from_row(value: object, pst_count: int) -> MatpowerACOPFResult:
    if not isinstance(value, dict):
        raise _reference_error("truth tap row must be a JSON object")
    tap_vector = _integer_tuple(value.get("tap_vector"), "truth tap vector")
    if len(tap_vector) != pst_count:
        raise _reference_error("truth tap vector has the wrong dimension")
    status = _nonempty_string(value, "solver_status")
    objective = _extended_float(value, "upper_bound", missing=math.inf)
    lower_bound = _extended_float(value, "lower_bound", missing=-math.inf)
    balance = _extended_float(value, "ac_balance_residual", missing=math.inf)
    violation = _extended_float(value, "max_limit_violation", missing=math.inf)
    runtime = _nonnegative_float(value, "runtime_seconds")
    relative_gap = (
        max(0.0, objective - lower_bound) / max(abs(objective), 1.0)
        if math.isfinite(objective) and math.isfinite(lower_bound)
        else math.inf
    )
    return MatpowerACOPFResult(
        status=status,
        tap_vector=tap_vector,
        objective=objective,
        lower_bound=lower_bound,
        relative_gap=relative_gap,
        runtime_seconds=runtime,
        pg_mw=(),
        qg_mvar=(),
        vm=(),
        va_deg=(),
        branch_from_mva=(),
        branch_to_mva=(),
        max_power_balance_residual_mva=balance,
        max_limit_violation=violation,
        solver_status_code=-1,
    )


def _validate_claimed_audit(
    record: dict[str, object],
    audit: PGLibACTruthAudit,
) -> None:
    exact_claims = {
        "status": audit.status,
        "coverage_status": audit.coverage_status,
        "objective_gap_closed": audit.objective_gap_closed,
        "tap_identity_certified": audit.tap_identity_certified,
        "termination_reason": audit.termination_reason,
        "best_feasible_tap_vector": list(audit.best_feasible_tap_vector or ()),
        "certified_truth_tap_vector": list(
            audit.certified_truth_tap_vector or ()
        ),
    }
    for key, expected in exact_claims.items():
        if record.get(key) != expected:
            raise _reference_error(f"truth audit field {key} is inconsistent")
    if audit.status != "PASS" or audit.certified_truth_tap_vector is None:
        raise _reference_error("truth audit must be a strict PASS")
    if not any(tap != 0 for tap in audit.certified_truth_tap_vector):
        raise _reference_error("strict truth tap must be nonzero")
    numeric_claims = {
        "certified_truth_objective": audit.certified_truth_objective,
        "upper_bound": audit.upper_bound,
        "lower_bound": audit.lower_bound,
        "relative_gap": audit.relative_gap,
        "gap_percent": audit.gap_percent,
    }
    for key, expected in numeric_claims.items():
        actual = _finite_float(record, key)
        if expected is None or not math.isclose(
            actual,
            float(expected),
            rel_tol=0.0,
            abs_tol=1e-9,
        ):
            raise _reference_error(f"truth audit field {key} is inconsistent")
    claimed_rows = {
        tuple(_integer_tuple(row.get("tap_vector"), "truth tap vector")): row
        for row in record["tap_rows"]
        if isinstance(row, dict)
    }
    for row in audit.tap_rows:
        claimed = claimed_rows[row.tap_vector]
        if claimed.get("physical_status") != row.physical_status:
            raise _reference_error("truth row physical audit is inconsistent")


def _validate_kocuk_provenance(
    payload: dict[str, object],
    audit: PGLibACTruthAudit,
) -> None:
    _sha256(payload, "parent_ac_audit_sha256")
    native_safety_margin = _nonnegative_float(
        payload,
        "native_bound_safety_margin",
    )
    parent_survivors = _tap_vector_list(
        payload.get("parent_surviving_tap_vectors"),
        len(audit.certified_truth_tap_vector or ()),
        "parent surviving taps",
    )
    raw_certificates = payload.get("kocuk_bound_certificates")
    if not isinstance(raw_certificates, list) or not raw_certificates:
        raise _reference_error("Kocuk bound certificates are missing")
    certificate_taps: tuple[tuple[int, ...], ...] = ()
    rows = {row.tap_vector: row for row in audit.tap_rows}
    for value in raw_certificates:
        if not isinstance(value, dict):
            raise _reference_error("Kocuk certificate must be a JSON object")
        tap = _integer_tuple(value.get("tap_vector"), "Kocuk certificate tap")
        if tap not in rows:
            raise _reference_error("Kocuk certificate tap is outside the audit")
        source = value.get("source")
        if source not in {
            "KOCUK_ROOT_CUT_LOOP_GUROBI_OBJBOUND",
            "KOCUK_SPATIAL_BNB_GUROBI_OBJBOUND",
        }:
            raise _reference_error("Kocuk certificate source is unsupported")
        if (
            value.get("cycle_mccormick_cut_count") != 0
            or value.get("cycle_discretized_mccormick_cut_count") != 0
        ):
            raise _reference_error("Kocuk certificate contains uncertified cuts")
        try:
            certificate = PGLibTapLowerBoundCertificate(
                tap_vector=tap,
                source=str(source),
                solver_status=_nonempty_string(value, "solver_status"),
                raw_lower_bound=_finite_float(value, "raw_lower_bound"),
                safety_margin=_nonnegative_float(value, "safety_margin"),
                certified_lower_bound=_finite_float(
                    value,
                    "certified_lower_bound",
                ),
                runtime_seconds=_nonnegative_float(value, "runtime_seconds"),
                dual_gap=_nonnegative_float(value, "dual_gap"),
                max_constraint_violation=_nonnegative_float(
                    value,
                    "max_constraint_violation",
                ),
                solve_count=_nonnegative_int(value, "solve_count"),
                cycle_mccormick_cut_count=_nonnegative_int(
                    value,
                    "cycle_mccormick_cut_count",
                ),
                cycle_discretized_mccormick_cut_count=_nonnegative_int(
                    value,
                    "cycle_discretized_mccormick_cut_count",
                ),
                cycle_sdp_cut_count=_nonnegative_int(
                    value,
                    "cycle_sdp_cut_count",
                ),
                min_cycle_sdp_eigenvalue=_nonnegative_float(
                    value,
                    "min_cycle_sdp_eigenvalue",
                ),
            )
        except ValueError as exc:
            raise _reference_error(
                "Kocuk bound certificate arithmetic is invalid"
            ) from exc
        if not math.isclose(
            certificate.safety_margin,
            native_safety_margin,
            rel_tol=0.0,
            abs_tol=1e-12,
        ):
            raise _reference_error(
                "Kocuk certificate safety margin is inconsistent"
            )
        certified_bound = certificate.certified_lower_bound
        if rows[tap].lower_bound + 1e-9 < certified_bound:
            raise _reference_error("Kocuk bound is absent from the final audit")
        certificate_taps += (tap,)
    if (
        len(frozenset(certificate_taps)) != len(certificate_taps)
        or frozenset(certificate_taps) != frozenset(parent_survivors)
    ):
        raise _reference_error("Kocuk certificates do not cover parent survivors")


def _tap_domains(value: object, pst_count: int) -> tuple[tuple[int, ...], ...]:
    if not isinstance(value, list) or len(value) != pst_count:
        raise _reference_error("tap domains have the wrong shape")
    domains = tuple(_integer_tuple(domain, "tap domain") for domain in value)
    if any(0 not in domain or len(frozenset(domain)) != len(domain) for domain in domains):
        raise _reference_error("tap domains must be unique and include zero")
    return domains


def _tap_vector_list(
    value: object,
    pst_count: int,
    label: str,
) -> tuple[tuple[int, ...], ...]:
    if not isinstance(value, list) or not value:
        raise _reference_error(f"{label} must be a nonempty array")
    taps = tuple(_integer_tuple(item, label) for item in value)
    if any(len(tap) != pst_count for tap in taps):
        raise _reference_error(f"{label} have the wrong dimension")
    return taps


def _integer_tuple(value: object, label: str) -> tuple[int, ...]:
    if (
        not isinstance(value, list)
        or not value
        or any(not isinstance(item, int) or isinstance(item, bool) for item in value)
    ):
        raise _reference_error(f"{label} must be a nonempty integer array")
    return tuple(value)


def _float_tuple(
    value: object,
    label: str,
    *,
    expected_length: int,
    positive: bool,
) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != expected_length:
        raise _reference_error(f"{label} have the wrong shape")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) for item in value):
        raise _reference_error(f"{label} must be numeric")
    result = tuple(float(item) for item in value)
    if any(not math.isfinite(item) or positive and item <= 0.0 for item in result):
        raise _reference_error(f"{label} must be finite and positive")
    return result


def _require_equal(payload: dict[str, object], key: str, expected: object) -> None:
    if payload.get(key) != expected:
        raise _reference_error(f"field {key} must equal {expected}")


def _nonempty_string(payload: dict[str, object], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise _reference_error(f"field {key} must be a nonempty string")
    return value


def _finite_float(payload: dict[str, object], key: str) -> float:
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise _reference_error(f"field {key} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise _reference_error(f"field {key} must be finite")
    return result


def _nonnegative_float(payload: dict[str, object], key: str) -> float:
    value = _finite_float(payload, key)
    if value < 0.0:
        raise _reference_error(f"field {key} must be nonnegative")
    return value


def _nonnegative_int(payload: dict[str, object], key: str) -> int:
    value = payload.get(key)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise _reference_error(f"field {key} must be a nonnegative integer")
    return value


def _extended_float(
    payload: dict[str, object],
    key: str,
    *,
    missing: float,
) -> float:
    return missing if payload.get(key) is None else _finite_float(payload, key)


def _sha256(payload: dict[str, object], key: str) -> str:
    value = _nonempty_string(payload, key)
    if not _is_sha256(value):
        raise _reference_error(f"field {key} must be a SHA-256 digest")
    return value


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _reference_error(message: str) -> ValueError:
    return ValueError(f"truth reference artifact: {message}")
