from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .matpower_case import MatpowerCase, load_pglib_case
from .matpower_luo_support import (
    normalise_load_multipliers,
    normalise_probabilities,
    normalise_total_variation_radius,
)
from .matpower_network import MatpowerPSTCase, PSTDevice
from .matpower_publication_study import (
    STRICT_OPTIMAL_PLACEMENT,
    build_publication_study,
    eligible_pst_branch_indices,
)
from .matpower_uncertainty import (
    ScenarioRole,
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_set,
)
from .pglib_case5_benchmark import build_case5_publication_study
from .pglib_publication_benchmark import (
    COMPARATOR_METHODS,
    PGLibPublicationBenchmarkResult,
    PrecomputedZeroTapAC,
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from .pglib_truth_reference import (
    PrecomputedPGLibTruthAudit,
    load_precomputed_pglib_truth_audit,
)


PGLIB_DIR = Path("data/pglib/v23.07")
_CASE_PATHS = {
    "case5": PGLIB_DIR / "pglib_opf_case5_pjm.m",
    "case14": PGLIB_DIR / "pglib_opf_case14_ieee.m",
    "case24": PGLIB_DIR / "pglib_opf_case24_ieee_rts.m",
    "case30": PGLIB_DIR / "pglib_opf_case30_ieee.m",
    "case39": PGLIB_DIR / "pglib_opf_case39_epri.m",
    "case57": PGLIB_DIR / "pglib_opf_case57_ieee.m",
    "case118": PGLIB_DIR / "pglib_opf_case118_ieee.m",
}
_ARTIFACT_SUFFIX_PATTERN = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_REFERENCE_BASELINE_STATUSES = frozenset({
    "OPTIMAL",
    "TIME_LIMIT_WITH_SOLUTION",
    "SUBOPTIMAL_WITH_SOLUTION",
})
_REFERENCE_PHYSICAL_TOLERANCE = 1e-6


@dataclass(frozen=True)
class NamedPublicationStudy:
    study: MatpowerPSTCase
    placement_evidence: object | None
    baseline_ac: PrecomputedZeroTapAC | None = None
    placement_reference_path: str | None = None
    placement_reference_sha256: str | None = None


@dataclass(frozen=True)
class _ReferencedPlacementScore:
    branch_index: int
    loading_ratio: float


@dataclass(frozen=True)
class _ReferencedPlacementEvidence:
    rule: str
    information_scope: str
    eligible_branch_indices: tuple[int, ...]
    selected_branch_indices: tuple[int, ...]
    scores: tuple[_ReferencedPlacementScore, ...]


def publication_case_path(case_name: str) -> Path:
    try:
        return _CASE_PATHS[str(case_name)]
    except KeyError as exc:
        raise ValueError(f"supported publication case required: {case_name}") from exc


def parse_integer_list(value: str) -> tuple[int, ...]:
    try:
        parts = tuple(part.strip() for part in value.split(","))
        if not parts or any(not part for part in parts):
            raise ValueError
        return tuple(int(part) for part in parts)
    except (AttributeError, ValueError) as exc:
        raise ValueError("a nonempty comma-separated integer list is required") from exc


def parse_float_list(value: str) -> tuple[float, ...]:
    try:
        parts = tuple(part.strip() for part in value.split(","))
        if not parts or any(not part for part in parts):
            raise ValueError
        values = tuple(float(part) for part in parts)
        if any(not math.isfinite(item) for item in values):
            raise ValueError
        return values
    except (AttributeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "a nonempty comma-separated finite number list is required"
        ) from exc


def publication_result_paths(
    case_name: str,
    *,
    pst_count: int = 1,
    artifact_suffix: str | None = None,
) -> tuple[Path, Path]:
    publication_case_path(case_name)
    if pst_count <= 0:
        raise ValueError("PST count must be positive")
    pst_suffix = "" if pst_count == 1 else f"_pst{pst_count}"
    artifact = ""
    if artifact_suffix is not None:
        if (
            not isinstance(artifact_suffix, str)
            or _ARTIFACT_SUFFIX_PATTERN.fullmatch(artifact_suffix) is None
        ):
            raise ValueError(
                "artifact suffix must be lowercase alphanumeric with optional "
                "internal underscore or hyphen"
            )
        artifact = f"_{artifact_suffix}"
    stem = f"pglib_{case_name}{pst_suffix}_comparators{artifact}"
    output_dir = Path("results/experiments")
    return output_dir / f"{stem}.json", output_dir / f"{stem}.md"


def build_named_publication_study(
    case_name: str,
    *,
    pst_count: int,
    tap_values: Sequence[int],
    placement_baseline_policy: str = STRICT_OPTIMAL_PLACEMENT,
    placement_time_limit_seconds: float = 300.0,
    placement_reference_artifact: str | Path | None = None,
) -> NamedPublicationStudy:
    case_path = publication_case_path(case_name)
    if placement_reference_artifact is not None:
        if placement_baseline_policy != STRICT_OPTIMAL_PLACEMENT:
            raise ValueError(
                "placement reference cannot be combined with a nondefault "
                "placement baseline policy"
            )
        if placement_time_limit_seconds != 300.0:
            raise ValueError(
                "placement reference cannot be combined with a nondefault "
                "placement time limit"
            )
        return _build_referenced_publication_study(
            case_path,
            pst_count=pst_count,
            tap_values=tap_values,
            reference_path=placement_reference_artifact,
        )
    if case_name == "case5" and pst_count == 1:
        return NamedPublicationStudy(
            study=build_case5_publication_study(tap_values),
            placement_evidence=None,
            baseline_ac=None,
        )
    publication = build_publication_study(
        case_path,
        pst_count=pst_count,
        tap_values=tap_values,
        baseline_time_limit_seconds=placement_time_limit_seconds,
        placement_baseline_policy=placement_baseline_policy,
    )
    return NamedPublicationStudy(
        study=publication.study,
        placement_evidence=publication.placement,
        baseline_ac=PrecomputedZeroTapAC(
            network_name=publication.study.network.name,
            dataset_version=publication.study.network.dataset_version,
            source_sha256=publication.study.network.source_sha256,
            ac_result=publication.baseline_ac,
        ),
    )


def _read_reference_artifact(path: Path) -> tuple[object, str]:
    if not path.is_file():
        raise ValueError(f"placement reference artifact does not exist: {path}")
    raw = path.read_bytes()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("placement reference artifact must be valid UTF-8 JSON") from exc
    return payload, hashlib.sha256(raw).hexdigest()


def _reference_error(message: str) -> ValueError:
    return ValueError(f"placement reference {message}")


def _build_referenced_publication_study(
    case_path: Path,
    *,
    pst_count: int,
    tap_values: Sequence[int],
    reference_path: str | Path,
) -> NamedPublicationStudy:
    path = Path(reference_path)
    network = load_pglib_case(case_path)
    payload, reference_sha256 = _read_reference_artifact(path)
    selected, scores, steps, original_rule, original_scope = (
        _validate_reference_payload(
            payload,
            network=network,
            pst_count=pst_count,
            tap_values=tap_values,
        )
    )
    taps = tuple(int(value) for value in tap_values)
    study = MatpowerPSTCase(
        network=network,
        pst_devices=tuple(
            PSTDevice(branch_index, taps, step)
            for branch_index, step in zip(selected, steps)
        ),
    )
    path_text = str(path)
    if original_rule == "zero_tap_ac_loading_feasible_incumbent_pilot":
        evidence_rule = "predeclared_from_audited_pilot_artifact"
        information_scope = ";".join((
            f"placement_reference_artifact={path_text}",
            f"placement_reference_sha256={reference_sha256}",
            f"original_pilot_placement_rule={original_rule}",
            f"original_pilot_provenance={original_scope}",
        ))
    else:
        evidence_rule = "predeclared_from_zero_tap_firewalled_artifact"
        information_scope = ";".join((
            f"placement_reference_artifact={path_text}",
            f"placement_reference_sha256={reference_sha256}",
            "reference_information_firewall=identity_placement_scores_and_b0_only",
            f"original_zero_tap_placement_rule={original_rule}",
            f"original_zero_tap_placement_scope={original_scope}",
        ))
    return NamedPublicationStudy(
        study=study,
        placement_evidence=_ReferencedPlacementEvidence(
            rule=evidence_rule,
            information_scope=information_scope,
            eligible_branch_indices=eligible_pst_branch_indices(network),
            selected_branch_indices=selected,
            scores=scores,
        ),
        baseline_ac=None,
        placement_reference_path=path_text,
        placement_reference_sha256=reference_sha256,
    )


def _validate_reference_payload(
    payload: object,
    *,
    network: MatpowerCase,
    pst_count: int,
    tap_values: Sequence[int],
) -> tuple[
    tuple[int, ...],
    tuple[_ReferencedPlacementScore, ...],
    tuple[float, ...],
    str,
    str,
]:
    if not isinstance(payload, dict):
        raise _reference_error("artifact root must be a JSON object")
    expected_identity = (
        network.name,
        network.dataset_version,
        network.source_sha256,
    )
    actual_identity = tuple(
        payload.get(key) for key in ("case", "dataset_version", "source_sha256")
    )
    if actual_identity != expected_identity:
        raise _reference_error("case, dataset version, or source SHA-256 mismatch")
    if isinstance(pst_count, bool) or not isinstance(pst_count, int) or pst_count <= 0:
        raise _reference_error("PST count must be a positive integer")
    artifact_pst_count = payload.get("pst_count")
    if (
        isinstance(artifact_pst_count, bool)
        or not isinstance(artifact_pst_count, int)
        or artifact_pst_count != pst_count
    ):
        raise _reference_error("PST count mismatch")
    taps = tuple(int(value) for value in tap_values)
    tap_domain_value = payload.get("tap_domains")
    if not isinstance(tap_domain_value, list) or any(
        not isinstance(domain, list)
        or any(isinstance(tap, bool) or not isinstance(tap, int) for tap in domain)
        for domain in tap_domain_value
    ):
        raise _reference_error("tap domain shape is invalid")
    tap_domains = tuple(tuple(domain) for domain in tap_domain_value)
    if tap_domains != tuple(taps for _ in range(pst_count)):
        raise _reference_error("tap domains do not match the requested study")
    direct_cost = payload.get("direct_tap_cost")
    if (
        isinstance(direct_cost, bool)
        or not isinstance(direct_cost, (int, float))
        or not math.isfinite(float(direct_cost))
        or float(direct_cost) != 0.0
    ):
        raise _reference_error("direct PST tap cost must be exactly zero")
    if payload.get("pst_on_cycle") is not True:
        raise _reference_error("cycle status must be true")
    selected = _reference_integer_tuple(payload.get("pst_branch_indices"), "branches")
    if len(selected) != pst_count or len(frozenset(selected)) != pst_count:
        raise _reference_error("selected branch count or uniqueness mismatch")
    eligible = eligible_pst_branch_indices(network)
    if any(index not in eligible for index in selected):
        raise _reference_error(
            "selected branches must be eligible rated nontransformer cycle edges"
        )
    endpoints = tuple(
        (network.branches[index].from_bus, network.branches[index].to_bus)
        for index in selected
    )
    endpoint_value = payload.get("pst_endpoints")
    if not isinstance(endpoint_value, list) or any(
        not isinstance(endpoint, list)
        or len(endpoint) != 2
        or any(isinstance(bus, bool) or not isinstance(bus, int) for bus in endpoint)
        for endpoint in endpoint_value
    ):
        raise _reference_error("PST endpoint shape is invalid")
    artifact_endpoints = tuple(tuple(endpoint) for endpoint in endpoint_value)
    if artifact_endpoints != endpoints:
        raise _reference_error("PST endpoints do not match selected branches")
    scores = _reference_scores(payload.get("placement_scores"), eligible)
    if selected != tuple(score.branch_index for score in scores[:pst_count]):
        raise _reference_error("selected branches must equal the first placement scores")
    steps = _reference_steps(payload.get("tap_steps_deg"), pst_count)
    rule = payload.get("placement_rule")
    scope = payload.get("placement_information_scope")
    rows = payload.get("rows")
    if rule == "zero_tap_ac_loading_feasible_incumbent_pilot":
        fields, flags = _reference_scope_fields(scope)
        if (
            payload.get("status") != "PARTIAL"
            or not isinstance(rows, list)
            or any(not isinstance(row, dict) for row in rows)
            or any(row.get("method") == "B1" for row in rows)
        ):
            raise _reference_error(
                "pilot artifact must remain PARTIAL and contain no B1 row"
            )
        _validate_reference_scope_and_b0(fields, flags, rows, pst_count)
        if (
            payload.get("truth_tap_vector") is not None
            or payload.get("truth_objective") is not None
        ):
            raise _reference_error("pilot artifact must not claim B1 truth")
    elif rule == "zero_tap_ac_loading" and scope == "zero_tap_ac_only":
        if (
            payload.get("status") != "PASS"
            or not isinstance(rows, list)
            or any(not isinstance(row, dict) for row in rows)
        ):
            raise _reference_error(
                "zero-tap placement reference must be a complete benchmark artifact"
            )
        _validate_complete_reference_b0(rows, pst_count)
    else:
        raise _reference_error("placement rule or information scope is invalid")
    return selected, scores, steps, rule, scope


def _reference_integer_tuple(value: object, label: str) -> tuple[int, ...]:
    if not isinstance(value, list) or any(
        isinstance(item, bool) or not isinstance(item, int) for item in value
    ):
        raise _reference_error(f"{label} must be a JSON integer array")
    return tuple(value)


def _reference_scope_fields(scope: object) -> tuple[dict[str, str], frozenset[str]]:
    if not isinstance(scope, str) or not scope:
        raise _reference_error("pilot placement scope must be nonempty text")
    tokens = tuple(scope.split(";"))
    if any(not token for token in tokens):
        raise _reference_error("pilot placement scope contains an empty token")
    field_pairs = tuple(
        tuple(token.split("=", 1)) for token in tokens if "=" in token
    )
    if any(len(pair) != 2 or not pair[0] or not pair[1] for pair in field_pairs):
        raise _reference_error("pilot placement scope fields are malformed")
    keys = tuple(pair[0] for pair in field_pairs)
    if len(frozenset(keys)) != len(keys):
        raise _reference_error("pilot placement scope fields must be unique")
    fields = {key: value for key, value in field_pairs}
    flags = frozenset(token for token in tokens if "=" not in token)
    return fields, flags


def _scope_float(fields: dict[str, str], key: str) -> float:
    try:
        value = float(fields[key])
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise _reference_error(f"pilot placement scope requires finite {key}") from exc
    if not math.isfinite(value):
        raise _reference_error(f"pilot placement scope requires finite {key}")
    return value


def _b0_audit_value(row: dict[str, object], key: str) -> float:
    value = row.get(key)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or float(value) < 0.0
    ):
        raise _reference_error(f"B0 {key} must be finite and nonnegative")
    return float(value)


def _validate_reference_scope_and_b0(
    fields: dict[str, str],
    flags: frozenset[str],
    rows: list[dict[str, object]],
    pst_count: int,
) -> None:
    if fields.get("physical_audit") != "PASS":
        raise _reference_error("pilot metadata must record physical_audit=PASS")
    if "zero_tap_ac_feasible_incumbent_not_global_truth" not in flags:
        raise _reference_error("pilot metadata must state non-global-truth scope")
    if fields.get("baseline_status") not in _REFERENCE_BASELINE_STATUSES:
        raise _reference_error("pilot placement scope requires an incumbent status")
    configured_budget = _scope_float(
        fields,
        "configured_placement_time_limit_seconds",
    )
    audit_tolerance = _scope_float(fields, "physical_audit_tolerance")
    scope_residual = _scope_float(fields, "max_power_balance_residual_mva")
    scope_violation = _scope_float(fields, "max_limit_violation")
    if configured_budget <= 0.0:
        raise _reference_error("configured placement budget must be positive")
    if audit_tolerance <= 0.0 or audit_tolerance > _REFERENCE_PHYSICAL_TOLERANCE:
        raise _reference_error("pilot physical audit tolerance exceeds 1e-6")
    b0_rows = tuple(row for row in rows if row.get("method") == "B0")
    if len(b0_rows) != 1:
        raise _reference_error("pilot artifact must contain exactly one B0 row")
    b0 = b0_rows[0]
    taps = _reference_integer_tuple(b0.get("tap_vector"), "B0 tap vector")
    tap_cost = b0.get("tap_cost")
    if (
        b0.get("status") != "PASS"
        or taps != tuple(0 for _ in range(pst_count))
        or isinstance(tap_cost, bool)
        or not isinstance(tap_cost, (int, float))
        or float(tap_cost) != 0.0
    ):
        raise _reference_error("B0 must be PASS with zero taps and zero tap cost")
    residual = _b0_audit_value(b0, "ac_balance_residual")
    violation = _b0_audit_value(b0, "max_limit_violation")
    if (
        residual > _REFERENCE_PHYSICAL_TOLERANCE
        or violation > _REFERENCE_PHYSICAL_TOLERANCE
        or residual > audit_tolerance
        or violation > audit_tolerance
        or scope_residual != residual
        or scope_violation != violation
    ):
        raise _reference_error("B0 and placement scope physical audits do not agree")


def _validate_complete_reference_b0(
    rows: list[dict[str, object]],
    pst_count: int,
) -> None:
    b0_rows = tuple(row for row in rows if row.get("method") == "B0")
    if len(b0_rows) != 1:
        raise _reference_error(
            "zero-tap placement reference must contain exactly one B0 row"
        )
    b0 = b0_rows[0]
    taps = _reference_integer_tuple(b0.get("tap_vector"), "B0 tap vector")
    tap_cost = b0.get("tap_cost")
    if (
        b0.get("status") != "PASS"
        or taps != tuple(0 for _ in range(pst_count))
        or isinstance(tap_cost, bool)
        or not isinstance(tap_cost, (int, float))
        or float(tap_cost) != 0.0
        or b0.get("active_path_uses_exhaustive_truth") is not False
    ):
        raise _reference_error(
            "complete-reference B0 must be PASS, zero-cost, and truth-independent"
        )
    residual = _b0_audit_value(b0, "ac_balance_residual")
    violation = _b0_audit_value(b0, "max_limit_violation")
    lower = _b0_finite_value(b0, "lower_bound")
    upper = _b0_finite_value(b0, "upper_bound")
    objective = _b0_finite_value(b0, "objective")
    gap_percent = _b0_audit_value(b0, "gap_percent")
    if (
        residual > _REFERENCE_PHYSICAL_TOLERANCE
        or violation > _REFERENCE_PHYSICAL_TOLERANCE
        or lower > upper + 1e-6
        or not math.isclose(objective, upper, rel_tol=1e-9, abs_tol=1e-6)
    ):
        raise _reference_error("complete-reference B0 physical or bound audit failed")
    reconstructed_gap = max(0.0, upper - lower) / max(abs(upper), 1.0)
    if (
        reconstructed_gap > 1e-6
        or not math.isclose(
            gap_percent,
            100.0 * reconstructed_gap,
            rel_tol=1e-7,
            abs_tol=1e-8,
        )
    ):
        raise _reference_error("complete-reference B0 global gap exceeds 1e-6")


def _b0_finite_value(row: dict[str, object], key: str) -> float:
    value = row.get(key)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ):
        raise _reference_error(f"B0 {key} must be finite")
    return float(value)


def _reference_scores(
    value: object,
    eligible: tuple[int, ...],
) -> tuple[_ReferencedPlacementScore, ...]:
    if not isinstance(value, list) or not value:
        raise _reference_error("placement scores must be a nonempty JSON array")
    if any(
        not isinstance(item, dict)
        or isinstance(item.get("branch_index"), bool)
        or not isinstance(item.get("branch_index"), int)
        or isinstance(item.get("loading_ratio"), bool)
        or not isinstance(item.get("loading_ratio"), (int, float))
        for item in value
    ):
        raise _reference_error("placement score shape is invalid")
    scores = tuple(
        _ReferencedPlacementScore(
            branch_index=item["branch_index"],
            loading_ratio=float(item["loading_ratio"]),
        )
        for item in value
    )
    indices = tuple(score.branch_index for score in scores)
    if (
        len(scores) != len(value)
        or any(isinstance(index, bool) or not isinstance(index, int) for index in indices)
        or any(
            not math.isfinite(score.loading_ratio) or score.loading_ratio < 0.0
            for score in scores
        )
        or len(frozenset(indices)) != len(indices)
        or frozenset(indices) != frozenset(eligible)
        or scores != tuple(
            sorted(scores, key=lambda score: (-score.loading_ratio, score.branch_index))
        )
    ):
        raise _reference_error("placement scores are incomplete, invalid, or unsorted")
    return scores


def _reference_steps(value: object, pst_count: int) -> tuple[float, ...]:
    if (
        not isinstance(value, list)
        or len(value) != pst_count
        or any(isinstance(step, bool) or not isinstance(step, (int, float)) for step in value)
    ):
        raise _reference_error("tap step shape is invalid")
    try:
        steps = tuple(float(step) for step in value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise _reference_error("tap steps must be finite positive numbers") from exc
    if any(not math.isfinite(step) or step != 1.0 for step in steps):
        raise _reference_error("tap steps must preserve the one-degree pilot setting")
    return steps


def run_named_publication_matrix(
    case_name: str,
    *,
    tap_values: Sequence[int],
    pst_count: int = 1,
    methods: Sequence[str] = COMPARATOR_METHODS,
    scenario_load_multipliers: Sequence[float] = (1.0,),
    nominal_probabilities: Sequence[float] | None = None,
    spatial_load_generator_config: SpatialLoadGeneratorConfig | None = None,
    spatial_scenario_role: ScenarioRole = "TRAIN",
    total_variation_radius: float = 0.0,
    max_spatial_nodes: int | None = 31,
    require_branching_certificate: bool = False,
    placement_baseline_policy: str = STRICT_OPTIMAL_PLACEMENT,
    placement_time_limit_seconds: float = 300.0,
    direct_time_limit_seconds: float = 300.0,
    direct_ac_time_limit_seconds: float = 60.0,
    direct_relative_gap_tolerance: float = 1e-6,
    direct_pobbt_time_limit_seconds: float | None = None,
    baseline_ac_time_limit_seconds: float = 300.0,
    truth_ac_time_limit_seconds: float = 300.0,
    truth_ac_parallel_workers: int = 1,
    truth_ac_parallel_backend: str = "auto",
    truth_ac_solver_threads_per_worker: int = 1,
    truth_global_gap_tolerance: float = 1e-6,
    record_truth_tap_audit: bool = False,
    comparison_core_budget: int | None = None,
    placement_reference_artifact: str | Path | None = None,
    truth_reference_artifact: str | Path | None = None,
    luo_max_wall_seconds: float | None = 1800.0,
    luo_max_iterations: int | None = None,
    luo_relative_gap_tolerance: float = 1e-6,
    oracle_ac_time_limit_seconds: float = 300.0,
    scenario_parallel_workers: int = 1,
    scenario_parallel_backend: str = "auto",
    scenario_worker_max_tasks_per_child: int | None = None,
    ac_solver_threads_per_worker: int = 1,
    obbt_solver_name: str = "CLARABEL",
    obbt_solver_threads: int = 1,
    perspective_obbt_wall_fraction: float = 0.5,
    perspective_anchor_interaction_order: int = 1,
    fractional_reanchor_interaction_order: int | None = None,
    fractional_reanchor_max_rounds: int = 1,
    spatial_continuation_wall_fraction: float | None = 0.25,
    branching_certificate_wall_fraction: float = 0.0,
    perspective_prepass_max_rounds: int = 0,
    perspective_prepass_wall_fraction: float = 0.25,
    partition_reference_max_rounds: int = 0,
    partition_transfer_mode: str = "full",
    use_leaf_parametric_cuts: bool = False,
    leaf_parametric_wall_fraction: float = 0.4,
    leaf_artificial_penalty: float = 1e6,
    leaf_local_parametric_obbt_max_targets: int = 0,
    leaf_local_parametric_obbt_wall_fraction: float = 0.4,
    luo_initial_tap_policy: str = "master_selected_only",
) -> PGLibPublicationBenchmarkResult:
    selected_methods = tuple(methods)
    if truth_reference_artifact is not None and "B1" not in selected_methods:
        raise ValueError("truth reference artifact requires the B1 comparator")
    if truth_reference_artifact is not None and (
        truth_ac_time_limit_seconds != 300.0
        or truth_ac_parallel_workers != 1
        or truth_ac_parallel_backend != "auto"
        or truth_ac_solver_threads_per_worker != 1
        or truth_global_gap_tolerance != 1e-6
    ):
        raise ValueError(
            "truth reference artifact cannot be combined with live truth-audit "
            "budget or tolerance overrides"
        )
    named = build_named_publication_study(
        case_name,
        pst_count=pst_count,
        tap_values=tap_values,
        placement_baseline_policy=placement_baseline_policy,
        placement_time_limit_seconds=placement_time_limit_seconds,
        placement_reference_artifact=placement_reference_artifact,
    )
    load_scenario_set = None
    if spatial_load_generator_config is not None:
        if spatial_scenario_role not in {"TRAIN", "INTEGRATION"}:
            raise ValueError(
                "optimization scenario role must be TRAIN or INTEGRATION"
            )
        if (
            normalise_load_multipliers(scenario_load_multipliers) != (1.0,)
            or nominal_probabilities is not None
        ):
            raise ValueError(
                "spatial scenarios cannot be combined with legacy scenario inputs"
            )
        load_scenario_set = build_spatial_load_scenario_set(
            named.study,
            role=spatial_scenario_role,
            config=spatial_load_generator_config,
        )
    truth_reference = (
        load_precomputed_pglib_truth_audit(truth_reference_artifact)
        if truth_reference_artifact is not None
        else None
    )
    variable_names = tuple(
        name
        for device in named.study.pst_devices
        for name in (f"cij_{device.branch_index}", f"sij_{device.branch_index}")
    )
    deterministic_scenarios = (
        load_scenario_set is None
        and _is_deterministic_default_scenario_request(
            scenario_load_multipliers,
            nominal_probabilities,
            total_variation_radius,
        )
    )
    run_configuration = _referenced_run_configuration(
        named,
        methods=selected_methods,
        max_spatial_nodes=max_spatial_nodes,
        require_branching_certificate=require_branching_certificate,
        direct_time_limit_seconds=direct_time_limit_seconds,
        direct_ac_time_limit_seconds=direct_ac_time_limit_seconds,
        direct_relative_gap_tolerance=direct_relative_gap_tolerance,
        direct_pobbt_time_limit_seconds=direct_pobbt_time_limit_seconds,
        truth_ac_time_limit_seconds=truth_ac_time_limit_seconds,
        truth_ac_parallel_workers=truth_ac_parallel_workers,
        truth_ac_parallel_backend=truth_ac_parallel_backend,
        truth_ac_solver_threads_per_worker=(
            truth_ac_solver_threads_per_worker
        ),
        truth_global_gap_tolerance=truth_global_gap_tolerance,
        record_truth_tap_audit=record_truth_tap_audit,
        comparison_core_budget=comparison_core_budget,
        luo_max_wall_seconds=luo_max_wall_seconds,
        luo_max_iterations=luo_max_iterations,
        luo_relative_gap_tolerance=luo_relative_gap_tolerance,
        oracle_ac_time_limit_seconds=oracle_ac_time_limit_seconds,
        scenario_parallel_workers=scenario_parallel_workers,
        scenario_parallel_backend=scenario_parallel_backend,
        scenario_worker_max_tasks_per_child=(
            scenario_worker_max_tasks_per_child
        ),
        ac_solver_threads_per_worker=ac_solver_threads_per_worker,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        perspective_obbt_wall_fraction=perspective_obbt_wall_fraction,
        perspective_anchor_interaction_order=(
            perspective_anchor_interaction_order
        ),
        fractional_reanchor_interaction_order=(
            fractional_reanchor_interaction_order
        ),
        fractional_reanchor_max_rounds=fractional_reanchor_max_rounds,
        spatial_continuation_wall_fraction=(
            spatial_continuation_wall_fraction
        ),
        branching_certificate_wall_fraction=(
            branching_certificate_wall_fraction
        ),
        truth_reference=truth_reference,
    )
    return run_pglib_publication_benchmark(
        named.study,
        methods=selected_methods,
        scenario_load_multipliers=scenario_load_multipliers,
        nominal_probabilities=nominal_probabilities,
        load_scenario_set=load_scenario_set,
        total_variation_radius=total_variation_radius,
        require_branching_certificate=require_branching_certificate,
        max_spatial_nodes=max_spatial_nodes,
        parametric_obbt_variable_names=variable_names,
        placement_evidence=named.placement_evidence,
        precomputed_zero_tap_ac=(
            named.baseline_ac if deterministic_scenarios else None
        ),
        precomputed_truth_audit=truth_reference,
        direct_time_limit_seconds=direct_time_limit_seconds,
        direct_ac_time_limit_seconds=direct_ac_time_limit_seconds,
        direct_relative_gap_tolerance=direct_relative_gap_tolerance,
        direct_pobbt_time_limit_seconds=direct_pobbt_time_limit_seconds,
        baseline_ac_time_limit_seconds=baseline_ac_time_limit_seconds,
        truth_ac_time_limit_seconds=truth_ac_time_limit_seconds,
        truth_ac_parallel_workers=truth_ac_parallel_workers,
        truth_ac_parallel_backend=truth_ac_parallel_backend,
        truth_ac_solver_threads_per_worker=(
            truth_ac_solver_threads_per_worker
        ),
        truth_global_gap_tolerance=truth_global_gap_tolerance,
        record_truth_tap_audit=record_truth_tap_audit,
        comparison_core_budget=comparison_core_budget,
        luo_max_wall_seconds=luo_max_wall_seconds,
        luo_max_iterations=luo_max_iterations,
        luo_relative_gap_tolerance=luo_relative_gap_tolerance,
        oracle_ac_time_limit_seconds=oracle_ac_time_limit_seconds,
        scenario_parallel_workers=scenario_parallel_workers,
        scenario_parallel_backend=scenario_parallel_backend,
        scenario_worker_max_tasks_per_child=(
            scenario_worker_max_tasks_per_child
        ),
        ac_solver_threads_per_worker=ac_solver_threads_per_worker,
        obbt_solver_name=obbt_solver_name,
        obbt_solver_threads=obbt_solver_threads,
        perspective_obbt_wall_fraction=perspective_obbt_wall_fraction,
        perspective_anchor_interaction_order=(
            perspective_anchor_interaction_order
        ),
        fractional_reanchor_interaction_order=(
            fractional_reanchor_interaction_order
        ),
        fractional_reanchor_max_rounds=fractional_reanchor_max_rounds,
        spatial_continuation_wall_fraction=(
            spatial_continuation_wall_fraction
        ),
        branching_certificate_wall_fraction=(
            branching_certificate_wall_fraction
        ),
        perspective_prepass_max_rounds=perspective_prepass_max_rounds,
        perspective_prepass_wall_fraction=perspective_prepass_wall_fraction,
        partition_reference_max_rounds=partition_reference_max_rounds,
        partition_transfer_mode=partition_transfer_mode,
        use_leaf_parametric_cuts=use_leaf_parametric_cuts,
        leaf_parametric_wall_fraction=leaf_parametric_wall_fraction,
        leaf_artificial_penalty=leaf_artificial_penalty,
        leaf_local_parametric_obbt_max_targets=(
            leaf_local_parametric_obbt_max_targets
        ),
        leaf_local_parametric_obbt_wall_fraction=(
            leaf_local_parametric_obbt_wall_fraction
        ),
        luo_initial_tap_policy=luo_initial_tap_policy,
        run_configuration=run_configuration,
    )


def _is_deterministic_default_scenario_request(
    scenario_load_multipliers: Sequence[float],
    nominal_probabilities: Sequence[float] | None,
    total_variation_radius: float,
) -> bool:
    multipliers = normalise_load_multipliers(scenario_load_multipliers)
    probabilities = normalise_probabilities(
        nominal_probabilities,
        len(multipliers),
    )
    radius = normalise_total_variation_radius(total_variation_radius)
    return (
        multipliers == (1.0,)
        and probabilities == (1.0,)
        and radius == 0.0
    )


def _referenced_run_configuration(
    named: NamedPublicationStudy,
    *,
    methods: Sequence[str],
    max_spatial_nodes: int | None,
    require_branching_certificate: bool,
    direct_time_limit_seconds: float,
    direct_ac_time_limit_seconds: float,
    direct_relative_gap_tolerance: float,
    direct_pobbt_time_limit_seconds: float | None,
    truth_ac_time_limit_seconds: float,
    truth_ac_parallel_workers: int,
    truth_ac_parallel_backend: str,
    truth_ac_solver_threads_per_worker: int,
    truth_global_gap_tolerance: float,
    record_truth_tap_audit: bool,
    comparison_core_budget: int | None,
    luo_max_wall_seconds: float | None,
    luo_max_iterations: int | None,
    luo_relative_gap_tolerance: float,
    oracle_ac_time_limit_seconds: float,
    scenario_parallel_workers: int,
    scenario_parallel_backend: str,
    scenario_worker_max_tasks_per_child: int | None,
    ac_solver_threads_per_worker: int,
    obbt_solver_name: str,
    obbt_solver_threads: int,
    perspective_obbt_wall_fraction: float,
    perspective_anchor_interaction_order: int,
    fractional_reanchor_interaction_order: int | None,
    fractional_reanchor_max_rounds: int,
    spatial_continuation_wall_fraction: float | None,
    branching_certificate_wall_fraction: float,
    truth_reference: PrecomputedPGLibTruthAudit | None = None,
) -> dict[str, object] | None:
    if named.placement_reference_path is None and truth_reference is None:
        return None
    main_loop_limits = {
        method: 1 if method in {"B3", "B5"} else max_spatial_nodes
        for method in methods
        if method in {"B3", "B4", "B5", "M"}
    }
    certificate_limits = (
        {
            method: max(3, max_spatial_nodes or 3)
            for method in methods
            if method in {"B4", "M"}
        }
        if require_branching_certificate
        else {}
    )
    configuration: dict[str, object] = {}
    if named.placement_reference_path is not None:
        configuration = {
            **configuration,
            "placement_reference_artifact": named.placement_reference_path,
            "placement_reference_sha256": named.placement_reference_sha256,
        }
    if truth_reference is not None:
        configuration = {
            **configuration,
            "truth_reference_artifact": truth_reference.artifact_path,
            "truth_reference_sha256": truth_reference.artifact_sha256,
            "truth_reference_claim_scope": truth_reference.claim_scope,
        }
        if record_truth_tap_audit:
            configuration = {
                **configuration,
                "record_truth_tap_audit": "true",
            }
    if "B2" in methods:
        configuration = {
            **configuration,
            "direct_time_limit_seconds": direct_time_limit_seconds,
            "direct_ac_time_limit_seconds": direct_ac_time_limit_seconds,
            "direct_relative_gap_tolerance": direct_relative_gap_tolerance,
        }
        if direct_pobbt_time_limit_seconds is not None:
            configuration = {
                **configuration,
                "direct_pobbt_time_limit_seconds": direct_pobbt_time_limit_seconds,
            }
    if truth_reference is None and "B1" in methods and (
        record_truth_tap_audit
        or truth_ac_time_limit_seconds != 300.0
        or truth_ac_parallel_workers != 1
        or truth_ac_parallel_backend != "auto"
        or truth_ac_solver_threads_per_worker != 1
        or truth_global_gap_tolerance != 1e-6
    ):
        configuration = {
            **configuration,
            "truth_ac_time_limit_seconds": truth_ac_time_limit_seconds,
            "truth_ac_parallel_workers": truth_ac_parallel_workers,
            "truth_ac_parallel_backend": truth_ac_parallel_backend,
            "truth_ac_solver_threads_per_worker": (
                truth_ac_solver_threads_per_worker
            ),
            "truth_global_gap_tolerance": truth_global_gap_tolerance,
            "record_truth_tap_audit": str(record_truth_tap_audit).lower(),
        }
    if comparison_core_budget is not None and any(
        method in {"B2", "B3", "B4", "B5", "M"}
        for method in methods
    ):
        configuration = {
            **configuration,
            "comparison_core_budget": comparison_core_budget,
            "comparison_resource_policy": (
                "stagewise_concurrency_not_above_declared_core_budget"
            ),
        }
    if main_loop_limits:
        configuration = {
            **configuration,
            "luo_max_wall_seconds": luo_max_wall_seconds,
            "oracle_ac_time_limit_seconds": oracle_ac_time_limit_seconds,
            "perspective_obbt_wall_fraction": perspective_obbt_wall_fraction,
            "obbt_solver_name": obbt_solver_name,
            "obbt_solver_threads": obbt_solver_threads,
            "perspective_anchor_interaction_order": (
                perspective_anchor_interaction_order
            ),
            "max_spatial_nodes_requested": max_spatial_nodes,
            "effective_main_loop_max_spatial_nodes_by_method": json.dumps(
                main_loop_limits,
                sort_keys=True,
                separators=(",", ":"),
            ),
        }
        if luo_relative_gap_tolerance != 1e-6:
            configuration = {
                **configuration,
                "luo_relative_gap_tolerance": luo_relative_gap_tolerance,
            }
        if luo_max_iterations is not None:
            configuration = {
                **configuration,
                "luo_max_iterations": luo_max_iterations,
            }
        if comparison_core_budget is None:
            configuration = {
                **configuration,
                "scenario_parallel_workers": scenario_parallel_workers,
                "scenario_parallel_backend": scenario_parallel_backend,
                "ac_solver_threads_per_worker": ac_solver_threads_per_worker,
            }
        if scenario_worker_max_tasks_per_child is not None:
            configuration["scenario_worker_max_tasks_per_child"] = (
                scenario_worker_max_tasks_per_child
            )
    if "M" in methods:
        configuration = {
            **configuration,
            "m_root_first_schedule": (
                "b5_equivalent_root_cut_then_same_tree_continuation"
            ),
            "spatial_continuation_wall_fraction": (
                spatial_continuation_wall_fraction
            ),
            "branching_certificate_wall_fraction": (
                branching_certificate_wall_fraction
            ),
            "fractional_reanchor_interaction_order": (
                fractional_reanchor_interaction_order
            ),
            "fractional_reanchor_max_rounds": (
                fractional_reanchor_max_rounds
            ),
        }
    if certificate_limits:
        configuration = {
            **configuration,
            "effective_certificate_max_spatial_nodes_by_method": json.dumps(
                certificate_limits,
                sort_keys=True,
                separators=(",", ":"),
            ),
        }
    return configuration


def write_named_publication_matrix(
    case_name: str,
    result: PGLibPublicationBenchmarkResult,
    *,
    artifact_suffix: str | None = None,
) -> tuple[Path, Path]:
    raw_path, report_path = publication_result_paths(
        case_name,
        pst_count=result.pst_count,
        artifact_suffix=artifact_suffix,
    )
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(result.to_json(), encoding="utf-8")
    report_path.write_text(
        render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )
    return raw_path, report_path
