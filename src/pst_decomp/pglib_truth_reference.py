from __future__ import annotations

import hashlib
import itertools
import json
import math
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult
from .matpower_network import MatpowerPSTCase
from .pglib_robust_ac_audit import (
    PGLibRobustACAudit,
    build_pglib_robust_ac_audit,
)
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
STRICT_ROBUST_TRUTH_CLAIM_SCOPE = "STRICT_ROBUST_B1_AC_TRUTH_CLOSURE"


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
    audit: PGLibACTruthAudit | PGLibRobustACAudit
    scenario_names: tuple[str, ...] = ()
    scenario_load_multipliers: tuple[float, ...] = ()
    nominal_probabilities: tuple[float, ...] = ()
    total_variation_radius: float = 0.0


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

    audit_record = payload.get("truth_tap_audit")
    if (
        isinstance(audit_record, dict)
        and audit_record.get("audit_kind") == "TRUTH"
    ):
        return _load_robust_publication_truth_reference(
            path,
            raw,
            payload,
            audit_record,
        )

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
    *,
    scenario_names: Sequence[str] | None = None,
    scenario_load_multipliers: Sequence[float] | None = None,
    nominal_probabilities: Sequence[float] | None = None,
    total_variation_radius: float | None = None,
) -> PGLibACTruthAudit | PGLibRobustACAudit:
    if not isinstance(reference, PrecomputedPGLibTruthAudit):
        raise ValueError(
            "precomputed B1 truth requires a PrecomputedPGLibTruthAudit "
            "provenance wrapper"
        )
    if reference.claim_scope not in {
        STRICT_TRUTH_CLAIM_SCOPE,
        STRICT_ROBUST_TRUTH_CLAIM_SCOPE,
    }:
        raise ValueError("precomputed B1 truth claim scope is not strict")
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
    if isinstance(audit, PGLibRobustACAudit):
        return _validate_precomputed_robust_truth_audit(
            reference,
            expected_domains,
            scenario_names=scenario_names,
            scenario_load_multipliers=scenario_load_multipliers,
            nominal_probabilities=nominal_probabilities,
            total_variation_radius=total_variation_radius,
        )
    if (
        scenario_load_multipliers is not None
        and tuple(float(value) for value in scenario_load_multipliers) != (1.0,)
    ) or (
        nominal_probabilities is not None
        and tuple(float(value) for value in nominal_probabilities) != (1.0,)
    ) or (
        total_variation_radius is not None
        and float(total_variation_radius) != 0.0
    ):
        raise ValueError(
            "deterministic precomputed B1 truth cannot certify a robust run"
        )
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


def _load_robust_publication_truth_reference(
    path: Path,
    raw: bytes,
    payload: dict[str, object],
    audit_record: dict[str, object],
) -> PrecomputedPGLibTruthAudit:
    if payload.get("status") not in {"PASS", "PARTIAL"}:
        raise _reference_error("robust benchmark status is invalid")
    branch_indices = _integer_tuple(
        payload.get("pst_branch_indices"),
        "PST branch indices",
    )
    if _nonnegative_int(payload, "pst_count") != len(branch_indices):
        raise _reference_error("PST count does not match branch indices")
    tap_domains = _tap_domains(payload.get("tap_domains"), len(branch_indices))
    tap_steps = _float_tuple(
        payload.get("tap_steps_deg"),
        "tap steps",
        expected_length=len(branch_indices),
        positive=True,
    )
    tap_cost = _finite_float(payload, "direct_tap_cost")
    if tap_cost != 0.0:
        raise _reference_error("tap cost must be exactly zero")

    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise _reference_error("robust benchmark rows are missing")
    b1_rows = tuple(
        row for row in rows
        if isinstance(row, dict) and row.get("method") == "B1"
    )
    if len(b1_rows) != 1 or b1_rows[0].get("status") != "PASS":
        raise _reference_error("robust truth requires one PASS B1 row")

    audit = _reconstruct_robust_audit(audit_record, tap_domains)
    _validate_robust_b1_row(b1_rows[0], audit, tap_domains)
    return PrecomputedPGLibTruthAudit(
        artifact_path=str(path),
        artifact_sha256=hashlib.sha256(raw).hexdigest(),
        claim_scope=STRICT_ROBUST_TRUTH_CLAIM_SCOPE,
        network_name=_nonempty_string(payload, "case"),
        dataset_version=_nonempty_string(payload, "dataset_version"),
        source_sha256=_sha256(payload, "source_sha256"),
        pst_branch_indices=branch_indices,
        tap_domains=tap_domains,
        tap_steps_deg=tap_steps,
        tap_cost=tap_cost,
        audit=audit,
        scenario_names=audit.scenario_names,
        scenario_load_multipliers=audit.scenario_load_multipliers,
        nominal_probabilities=audit.nominal_probabilities,
        total_variation_radius=audit.total_variation_radius,
    )


def _reconstruct_robust_audit(
    record: dict[str, object],
    tap_domains: tuple[tuple[int, ...], ...],
) -> PGLibRobustACAudit:
    _require_equal(record, "status", "PASS")
    _require_equal(record, "audit_kind", "TRUTH")
    _require_equal(record, "budget_policy", "PER_TAP_SCENARIO")
    scenario_names = _string_tuple(record.get("scenario_names"), "scenario names")
    multipliers = _float_tuple(
        record.get("scenario_load_multipliers"),
        "scenario load multipliers",
        expected_length=len(scenario_names),
        positive=True,
    )
    probabilities = _float_tuple(
        record.get("nominal_probabilities"),
        "nominal probabilities",
        expected_length=len(scenario_names),
        positive=False,
    )
    radius = _nonnegative_float(record, "total_variation_radius")
    raw_rows = record.get("tap_rows")
    if not isinstance(raw_rows, list) or not raw_rows:
        raise _reference_error("robust truth tap rows are missing")
    expected_taps = tuple(itertools.product(*tap_domains))
    groups = tuple(
        _robust_result_group(
            row,
            len(tap_domains),
            scenario_names,
            multipliers,
        )
        for row in raw_rows
    )
    actual_taps = tuple(group[0].tap_vector for group in groups)
    if (
        len(actual_taps) != len(expected_taps)
        or len(frozenset(actual_taps)) != len(actual_taps)
        or frozenset(actual_taps) != frozenset(expected_taps)
    ):
        raise _reference_error(
            "robust tap rows do not cover the exact Cartesian domain"
        )
    audit = build_pglib_robust_ac_audit(
        groups,
        scenario_names=scenario_names,
        scenario_load_multipliers=multipliers,
        nominal_probabilities=probabilities,
        total_variation_radius=radius,
        audit_kind="TRUTH",
        global_gap_tolerance=_nonnegative_float(
            record,
            "global_gap_tolerance",
        ),
        physical_tolerance=_nonnegative_float(record, "physical_tolerance"),
        tap_separation_tolerance=_nonnegative_float(
            record,
            "tap_separation_tolerance",
        ),
        budget_policy="PER_TAP_SCENARIO",
    )
    oracle_calls = _nonnegative_int(record, "ac_oracle_calls")
    if oracle_calls != len(expected_taps) * len(scenario_names):
        raise _reference_error("robust AC oracle count is inconsistent")
    requested_workers = _positive_int(
        record,
        "parallel_workers_requested",
    )
    effective_workers = _positive_int(
        record,
        "parallel_workers_effective",
    )
    if effective_workers > requested_workers or effective_workers > oracle_calls:
        raise _reference_error("robust parallel worker count is inconsistent")
    backend = _nonempty_string(record, "parallel_backend")
    if backend not in {"sequential", "spawn_process"}:
        raise _reference_error("robust parallel backend is invalid")
    if (effective_workers == 1) != (backend == "sequential"):
        raise _reference_error("robust parallel backend is inconsistent")
    work_seconds = _nonnegative_float(record, "work_seconds")
    expected_work = sum(
        result.runtime_seconds for group in groups for result in group
    )
    if not math.isclose(
        work_seconds,
        expected_work,
        rel_tol=0.0,
        abs_tol=1e-6,
    ):
        raise _reference_error("robust solver work is inconsistent")
    audit = replace(
        audit,
        wall_seconds=_nonnegative_float(record, "wall_seconds"),
        ac_oracle_calls=oracle_calls,
        parallel_workers_requested=requested_workers,
        parallel_workers_effective=effective_workers,
        parallel_backend=backend,
        solver_threads_per_worker=_positive_int(
            record,
            "solver_threads_per_worker",
        ),
        work_seconds=work_seconds,
    )
    _validate_claimed_robust_audit(record, audit)
    return audit


def _robust_result_group(
    value: object,
    pst_count: int,
    scenario_names: tuple[str, ...],
    multipliers: tuple[float, ...],
) -> tuple[MatpowerACOPFResult, ...]:
    if not isinstance(value, dict):
        raise _reference_error("robust truth tap row must be a JSON object")
    tap = _integer_tuple(value.get("tap_vector"), "robust truth tap vector")
    if len(tap) != pst_count:
        raise _reference_error("robust truth tap vector has the wrong dimension")
    scenario_rows = value.get("scenario_rows")
    if not isinstance(scenario_rows, list) or len(scenario_rows) != len(
        scenario_names
    ):
        raise _reference_error("robust truth scenario rows have the wrong shape")
    results: list[MatpowerACOPFResult] = []
    for index, row in enumerate(scenario_rows):
        if not isinstance(row, dict):
            raise _reference_error("robust truth scenario row must be an object")
        if _nonempty_string(row, "scenario_name") != scenario_names[index]:
            raise _reference_error("robust truth scenario order is inconsistent")
        if not math.isclose(
            _finite_float(row, "load_multiplier"),
            multipliers[index],
            rel_tol=0.0,
            abs_tol=1e-12,
        ):
            raise _reference_error("robust truth load multiplier is inconsistent")
        results.append(_result_from_robust_scenario_row(row, tap))
    return tuple(results)


def _result_from_robust_scenario_row(
    value: dict[str, object],
    tap_vector: tuple[int, ...],
) -> MatpowerACOPFResult:
    objective = _extended_float(value, "upper_bound", missing=math.inf)
    lower_bound = _extended_float(value, "lower_bound", missing=-math.inf)
    return MatpowerACOPFResult(
        status=_nonempty_string(value, "solver_status"),
        tap_vector=tap_vector,
        objective=objective,
        lower_bound=lower_bound,
        relative_gap=(
            max(0.0, objective - lower_bound) / max(abs(objective), 1.0)
            if math.isfinite(objective) and math.isfinite(lower_bound)
            else math.inf
        ),
        runtime_seconds=_nonnegative_float(value, "runtime_seconds"),
        pg_mw=(),
        qg_mvar=(),
        vm=(),
        va_deg=(),
        branch_from_mva=(),
        branch_to_mva=(),
        max_power_balance_residual_mva=_extended_float(
            value,
            "ac_balance_residual",
            missing=math.inf,
        ),
        max_limit_violation=_extended_float(
            value,
            "max_limit_violation",
            missing=math.inf,
        ),
        solver_status_code=-1,
    )


def _validate_claimed_robust_audit(
    record: dict[str, object],
    audit: PGLibRobustACAudit,
) -> None:
    if not _records_close(record, audit.to_record()):
        raise _reference_error("robust truth audit is internally inconsistent")
    if (
        audit.status != "PASS"
        or audit.coverage_status != "COMPLETE"
        or not audit.objective_gap_closed
        or not audit.tap_identity_certified
        or audit.certified_truth_tap_vector is None
        or audit.certified_truth_objective is None
    ):
        raise _reference_error("robust truth audit must be a strict PASS")
    if not any(tap != 0 for tap in audit.certified_truth_tap_vector):
        raise _reference_error("robust truth tap must be nonzero")


def _validate_robust_b1_row(
    row: dict[str, object],
    audit: PGLibRobustACAudit,
    tap_domains: tuple[tuple[int, ...], ...],
) -> None:
    expected_tap_count = math.prod(len(domain) for domain in tap_domains)
    exact_claims = {
        "tap_vector": list(audit.certified_truth_tap_vector or ()),
        "active_path_uses_exhaustive_truth": True,
        "active_path_materialized_tap_vectors": True,
        "selector_encoding": "EXHAUSTIVE_CARTESIAN_AUDIT",
        "cartesian_tap_vector_count": expected_tap_count,
        "unique_tap_vectors_evaluated": expected_tap_count,
        "scenario_oracle_calls": (
            expected_tap_count * len(audit.scenario_names)
        ),
    }
    for key, expected in exact_claims.items():
        if row.get(key) != expected:
            raise _reference_error(f"robust B1 row field {key} is inconsistent")
    numeric_claims = {
        "objective": audit.certified_truth_objective,
        "upper_bound": audit.upper_bound,
        "lower_bound": audit.lower_bound,
    }
    for key, expected in numeric_claims.items():
        if expected is None or not math.isclose(
            _finite_float(row, key),
            float(expected),
            rel_tol=0.0,
            abs_tol=1e-9,
        ):
            raise _reference_error(f"robust B1 row field {key} is inconsistent")
    if _finite_float(row, "tap_cost") != 0.0:
        raise _reference_error("robust B1 row tap cost must be zero")


def _validate_precomputed_robust_truth_audit(
    reference: PrecomputedPGLibTruthAudit,
    expected_domains: tuple[tuple[int, ...], ...],
    *,
    scenario_names: Sequence[str] | None,
    scenario_load_multipliers: Sequence[float] | None,
    nominal_probabilities: Sequence[float] | None,
    total_variation_radius: float | None,
) -> PGLibRobustACAudit:
    if (
        scenario_names is None
        or scenario_load_multipliers is None
        or nominal_probabilities is None
        or total_variation_radius is None
    ):
        raise ValueError(
            "robust precomputed B1 truth requires the active scenario definition"
        )
    if tuple(str(value) for value in scenario_names) != reference.scenario_names:
        raise ValueError("precomputed robust B1 scenario names do not match")
    if not _float_sequences_close(
        scenario_load_multipliers,
        reference.scenario_load_multipliers,
    ):
        raise ValueError("precomputed robust B1 load multipliers do not match")
    if not _float_sequences_close(
        nominal_probabilities,
        reference.nominal_probabilities,
    ):
        raise ValueError("precomputed robust B1 probabilities do not match")
    if not math.isclose(
        float(total_variation_radius),
        reference.total_variation_radius,
        rel_tol=0.0,
        abs_tol=1e-12,
    ):
        raise ValueError("precomputed robust B1 ambiguity radius does not match")
    audit = reference.audit
    if not isinstance(audit, PGLibRobustACAudit):
        raise ValueError("precomputed robust B1 truth audit type is invalid")
    expected_taps = tuple(itertools.product(*expected_domains))
    actual_taps = tuple(row.tap_vector for row in audit.tap_rows)
    if (
        len(actual_taps) != len(expected_taps)
        or frozenset(actual_taps) != frozenset(expected_taps)
        or audit.status != "PASS"
        or audit.certified_truth_tap_vector is None
        or audit.certified_truth_objective is None
    ):
        raise ValueError("precomputed robust B1 truth is not a strict closure")
    return audit


def _records_close(left: object, right: object) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isclose(
            float(left),
            float(right),
            rel_tol=0.0,
            abs_tol=1e-9,
        )
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            _records_close(left[key], right[key]) for key in left
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _records_close(a, b) for a, b in zip(left, right)
        )
    return left == right


def _float_sequences_close(
    left: Sequence[float],
    right: Sequence[float],
) -> bool:
    try:
        values = tuple(float(value) for value in left)
    except (TypeError, ValueError, OverflowError):
        return False
    return len(values) == len(right) and all(
        math.isclose(a, b, rel_tol=0.0, abs_tol=1e-12)
        for a, b in zip(values, right)
    )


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


def _string_tuple(value: object, label: str) -> tuple[str, ...]:
    if (
        not isinstance(value, list)
        or not value
        or any(not isinstance(item, str) or not item for item in value)
        or len(frozenset(value)) != len(value)
    ):
        raise _reference_error(f"{label} must be unique nonempty strings")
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


def _positive_int(payload: dict[str, object], key: str) -> int:
    value = _nonnegative_int(payload, key)
    if value == 0:
        raise _reference_error(f"field {key} must be positive")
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
