from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Sequence

from .matpower_luo import (
    PARTITION_TRANSFER_MODES,
    MatpowerLuoResult,
    solve_matpower_luo_decomposition,
)
from .matpower_network import MatpowerPSTCase


MINIMAL_ABLATION_CLAIM_SCOPE = (
    "MINIMAL_PARTITION_TRANSFER_ABLATION_NOT_PUBLICATION_SCALE_CLOSURE"
)
HYBRID_THEORY_PURITY_STATUS = "NOT_RUN_THEORY_PURITY"


@dataclass(frozen=True)
class MatpowerPartitionTransferTruthReference:
    artifact_path: str
    artifact_sha256: str
    truth_tap_vector: tuple[int, ...]
    truth_objective: float


@dataclass(frozen=True)
class MatpowerPartitionTransferAblationRow:
    mode: str
    status: str
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    best_tap_vector: tuple[int, ...] | None
    lower_bound: float
    upper_bound: float
    relative_gap: float
    termination_reason: str
    master_iteration_count: int
    scenario_oracle_call_count: int
    full_oracle_distinct_tap_count: int
    pure_reference_distinct_tap_count: int
    combined_pure_tap_count: int
    combined_pure_tap_fraction: float
    partition_reference_round_count: int
    partition_baseline_cut_count: int
    partition_pareto_cut_count: int
    partition_fractional_cut_count: int
    partition_reference_leaf_solve_count: int
    partition_reference_failure_count: int
    partition_reference_selection_failure_count: int
    partition_reference_selection_fallback_count: int
    active_path_materialized_tap_vectors: bool
    active_path_uses_exhaustive_truth: bool
    wall_seconds: float
    transfer_envelope: tuple[tuple[tuple[int, ...], float], ...]

    @property
    def transfer_envelope_dict(self) -> dict[tuple[int, ...], float]:
        return dict(self.transfer_envelope)

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["best_tap_vector"] = (
            list(self.best_tap_vector)
            if self.best_tap_vector is not None else None
        )
        record["transfer_envelope"] = [
            {
                "target_tap_vector": list(tap),
                "value": value,
            }
            for tap, value in self.transfer_envelope
        ]
        return record


@dataclass(frozen=True)
class MatpowerPartitionTransferTargetAblation:
    target_tap_vector: tuple[int, ...]
    baseline_value: float
    pareto_value: float
    fractional_value: float
    full_value: float
    pareto_lift: float
    fractional_lift: float
    full_lift: float
    touched_by_full_method: bool


@dataclass(frozen=True)
class MatpowerPartitionTransferAblationResult:
    status: str
    publication_scale_status: str
    claim_scope: str
    hybrid_status: str
    case: str
    dataset_version: str
    source_sha256: str
    pst_branch_indices: tuple[int, ...]
    tap_domains: tuple[tuple[int, ...], ...]
    tap_cost: float
    truth_reference: MatpowerPartitionTransferTruthReference
    rows: tuple[MatpowerPartitionTransferAblationRow, ...]
    targets: tuple[MatpowerPartitionTransferTargetAblation, ...]
    full_method_oracle_fraction_pass: bool
    full_method_oracle_reduction_pass: bool
    full_method_combined_pure_fraction_pass: bool
    all_modes_match_truth: bool
    all_modes_strict_luo_pass: bool
    all_modes_integrated_kocuk_luo_pass: bool
    family_isolation_status: str

    def to_record(self) -> dict[str, object]:
        return {
            "status": self.status,
            "publication_scale_status": self.publication_scale_status,
            "claim_scope": self.claim_scope,
            "hybrid_status": self.hybrid_status,
            "case": self.case,
            "dataset_version": self.dataset_version,
            "source_sha256": self.source_sha256,
            "pst_branch_indices": list(self.pst_branch_indices),
            "tap_domains": [list(domain) for domain in self.tap_domains],
            "tap_cost": self.tap_cost,
            "truth_reference": {
                **asdict(self.truth_reference),
                "truth_tap_vector": list(
                    self.truth_reference.truth_tap_vector
                ),
            },
            "rows": [row.to_record() for row in self.rows],
            "targets": [
                {
                    **asdict(target),
                    "target_tap_vector": list(target.target_tap_vector),
                }
                for target in self.targets
            ],
            "full_method_oracle_fraction_pass": (
                self.full_method_oracle_fraction_pass
            ),
            "full_method_oracle_reduction_pass": (
                self.full_method_oracle_reduction_pass
            ),
            "full_method_combined_pure_fraction_pass": (
                self.full_method_combined_pure_fraction_pass
            ),
            "all_modes_match_truth": self.all_modes_match_truth,
            "all_modes_strict_luo_pass": self.all_modes_strict_luo_pass,
            "all_modes_integrated_kocuk_luo_pass": (
                self.all_modes_integrated_kocuk_luo_pass
            ),
            "family_isolation_status": self.family_isolation_status,
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n"


def load_partition_transfer_truth_reference(
    study: MatpowerPSTCase,
    artifact_path: str | Path,
) -> MatpowerPartitionTransferTruthReference:
    path = Path(artifact_path)
    raw = path.read_bytes()
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("partition-transfer truth reference must be JSON") from exc
    if not isinstance(payload, dict):
        raise ValueError("partition-transfer truth reference must be an object")
    expected_identity = (
        study.network.name,
        study.network.dataset_version,
        study.network.source_sha256,
    )
    actual_identity = tuple(
        payload.get(key) for key in ("case", "dataset_version", "source_sha256")
    )
    if actual_identity != expected_identity:
        raise ValueError("partition-transfer truth reference identity mismatch")
    expected_domains = tuple(
        tuple(device.tap_values) for device in study.pst_devices
    )
    try:
        actual_domains = tuple(
            tuple(int(value) for value in domain)
            for domain in payload["tap_domains"]
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("partition-transfer tap domains are invalid") from exc
    if actual_domains != expected_domains:
        raise ValueError("partition-transfer tap domains mismatch")
    if payload.get("pst_on_cycle") is not True:
        raise ValueError("partition-transfer reference requires cycle PSTs")
    if float(payload.get("direct_tap_cost", math.inf)) != 0.0:
        raise ValueError("partition-transfer reference requires zero tap cost")
    try:
        truth_tap = study.validate_tap_vector(payload["truth_tap_vector"])
        truth_objective = float(payload["truth_objective"])
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError("partition-transfer truth point is invalid") from exc
    if not math.isfinite(truth_objective) or not any(truth_tap):
        raise ValueError("partition-transfer truth must be finite and nonzero")
    return MatpowerPartitionTransferTruthReference(
        artifact_path=str(path),
        artifact_sha256=hashlib.sha256(raw).hexdigest(),
        truth_tap_vector=truth_tap,
        truth_objective=truth_objective,
    )


def run_matpower_partition_transfer_ablation(
    study: MatpowerPSTCase,
    *,
    truth_reference: MatpowerPartitionTransferTruthReference,
    target_tap_vectors: Sequence[Sequence[int]],
    initial_tap_vector: Sequence[int],
    relative_gap_tolerance: float = 1e-8,
    objective_tolerance: float = 1e-4,
    partition_reference_max_rounds: int = 12,
    max_iterations: int | None = 12,
    max_wall_seconds: float | None = 420.0,
    oracle_ac_time_limit_seconds: float = 60.0,
    max_spatial_nodes: int | None = 255,
    perspective_obbt_wall_fraction: float = 0.5,
    spatial_continuation_wall_fraction: float | None = 0.25,
    leaf_parametric_wall_fraction: float = 0.4,
    leaf_artificial_penalty: float = 1e6,
    solve_luo: Callable[..., MatpowerLuoResult] = (
        solve_matpower_luo_decomposition
    ),
) -> MatpowerPartitionTransferAblationResult:
    truth_tap = study.validate_tap_vector(truth_reference.truth_tap_vector)
    initial_tap = study.validate_tap_vector(initial_tap_vector)
    if study.tap_cost(initial_tap) != 0.0 or study.tap_cost(truth_tap) != 0.0:
        raise ValueError("partition-transfer ablation requires zero tap cost")
    targets = tuple(
        study.validate_tap_vector(tap) for tap in target_tap_vectors
    )
    if not targets or len(frozenset(targets)) != len(targets):
        raise ValueError("partition-transfer targets must be nonempty and unique")
    if len(targets) != study.tap_vector_count:
        raise ValueError(
            "partition-transfer diagnostic targets must equal the full B1 domain"
        )
    if (
        isinstance(objective_tolerance, bool)
        or not math.isfinite(float(objective_tolerance))
        or float(objective_tolerance) < 0.0
    ):
        raise ValueError("partition-transfer objective tolerance must be nonnegative")

    variable_names = tuple(
        name
        for device in study.pst_devices
        for name in (
            f"cij_{device.branch_index}",
            f"sij_{device.branch_index}",
        )
    )
    results = tuple(
        solve_luo(
            study,
            method="M",
            relative_gap_tolerance=relative_gap_tolerance,
            max_iterations=max_iterations,
            max_wall_seconds=max_wall_seconds,
            oracle_ac_time_limit_seconds=oracle_ac_time_limit_seconds,
            max_spatial_nodes=max_spatial_nodes,
            perspective_obbt_wall_fraction=(
                perspective_obbt_wall_fraction
            ),
            spatial_continuation_wall_fraction=(
                spatial_continuation_wall_fraction
            ),
            parametric_obbt_variable_names=variable_names,
            require_branching_certificate=False,
            initial_tap_vector=initial_tap,
            partition_reference_max_rounds=(
                0 if mode == "baseline"
                else partition_reference_max_rounds
            ),
            partition_transfer_mode=mode,
            use_leaf_parametric_cuts=True,
            leaf_parametric_wall_fraction=leaf_parametric_wall_fraction,
            leaf_artificial_penalty=leaf_artificial_penalty,
        )
        for mode in PARTITION_TRANSFER_MODES
    )
    rows = tuple(
        _ablation_row(study, mode, result, targets)
        for mode, result in zip(PARTITION_TRANSFER_MODES, results)
    )
    row_map = {row.mode: row for row in rows}
    full_result = results[-1]
    full_touched = frozenset(full_result.evaluated_tap_vectors) | frozenset(
        full_result.partition_reference_tap_vectors
    )
    target_rows = tuple(
        _target_ablation(target, row_map, full_touched)
        for target in targets
    )
    tolerance = float(objective_tolerance)
    all_match = all(
        row.best_tap_vector == truth_tap
        and abs(row.upper_bound - truth_reference.truth_objective) <= tolerance
        for row in rows
    )
    strict_pass = all(row.strict_luo_status == "PASS" for row in rows)
    integrated_pass = all(
        row.integrated_kocuk_luo_status == "PASS" for row in rows
    )
    family_status = _family_isolation_status(row_map)
    all_solver_pass = all(row.status == "PASS" for row in rows)
    no_enumeration = all(
        not row.active_path_materialized_tap_vectors
        and not row.active_path_uses_exhaustive_truth
        for row in rows
    )
    no_reference_failures = all(
        row.partition_reference_failure_count == 0
        and row.partition_reference_selection_failure_count == 0
        and row.partition_reference_selection_fallback_count == 0
        for row in rows
    )
    full_row = row_map["full"]
    oracle_fraction_pass = (
        full_row.full_oracle_distinct_tap_count / study.tap_vector_count
        <= 0.30 + 1e-12
    )
    oracle_reduction_pass = (
        full_row.scenario_oracle_call_count
        < row_map["baseline"].scenario_oracle_call_count
    )
    combined_fraction_pass = full_row.combined_pure_tap_fraction <= 0.30 + 1e-12
    status = (
        "PASS"
        if all_solver_pass
        and all_match
        and strict_pass
        and integrated_pass
        and family_status == "PASS"
        and no_enumeration
        and no_reference_failures
        and oracle_fraction_pass
        and oracle_reduction_pass
        and combined_fraction_pass
        else "PARTIAL"
    )
    return MatpowerPartitionTransferAblationResult(
        status=status,
        publication_scale_status="PARTIAL_NOT_RUN_4X3_OR_3X5_GATE",
        claim_scope=MINIMAL_ABLATION_CLAIM_SCOPE,
        hybrid_status=HYBRID_THEORY_PURITY_STATUS,
        case=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        pst_branch_indices=tuple(
            device.branch_index for device in study.pst_devices
        ),
        tap_domains=tuple(
            tuple(device.tap_values) for device in study.pst_devices
        ),
        tap_cost=study.tap_cost(initial_tap),
        truth_reference=truth_reference,
        rows=rows,
        targets=target_rows,
        full_method_oracle_fraction_pass=oracle_fraction_pass,
        full_method_oracle_reduction_pass=oracle_reduction_pass,
        full_method_combined_pure_fraction_pass=combined_fraction_pass,
        all_modes_match_truth=all_match,
        all_modes_strict_luo_pass=strict_pass,
        all_modes_integrated_kocuk_luo_pass=integrated_pass,
        family_isolation_status=family_status,
    )


def render_matpower_partition_transfer_ablation(
    result: MatpowerPartitionTransferAblationResult,
) -> str:
    lines = [
        "# PST Partition-Transfer Ablation",
        "",
        f"Status: {result.status}",
        f"Publication scale: {result.publication_scale_status}",
        f"Claim scope: {result.claim_scope}",
        f"Hybrid: {result.hybrid_status}",
        "",
        f"- Case: `{result.case}`",
        f"- PST branches: `{result.pst_branch_indices}`",
        f"- Tap domains: `{result.tap_domains}`",
        f"- B1 truth: `{result.truth_reference.truth_tap_vector}` / "
        f"`{result.truth_reference.truth_objective:.12f}`",
        "",
        "| Mode | Status | Tap | LB | UB | Gap | Oracle calls | Full oracle | Pure ref | "
        "Combined | Baseline | Pareto | Fractional | Sel fail/fallback | "
        "Leaf solves | Wall s |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
        "---:|---:|---:|",
    ]
    for row in result.rows:
        lines.append(
            f"| {row.mode} | {row.status} | `{row.best_tap_vector}` | "
            f"{row.lower_bound:.6f} | {row.upper_bound:.6f} | "
            f"{row.relative_gap:.3e} | "
            f"{row.scenario_oracle_call_count} | "
            f"{row.full_oracle_distinct_tap_count} | "
            f"{row.pure_reference_distinct_tap_count} | "
            f"{row.combined_pure_tap_count} "
            f"({100.0 * row.combined_pure_tap_fraction:.1f}%) | "
            f"{row.partition_baseline_cut_count} | "
            f"{row.partition_pareto_cut_count} | "
            f"{row.partition_fractional_cut_count} | "
            f"{row.partition_reference_selection_failure_count}/"
            f"{row.partition_reference_selection_fallback_count} | "
            f"{row.partition_reference_leaf_solve_count} | "
            f"{row.wall_seconds:.3f} |"
        )
    lines.extend((
        "",
        "## Final Master Cut-Pool Envelope",
        "",
        "The modes terminate with different oracle and reference sets. These "
        "values audit each terminal master pool; they are not a matched-round "
        "cut-dominance claim.",
        "",
        "| Target | Baseline | Pareto | Fractional | Full | Pareto lift | "
        "Fractional lift | Full lift | Full touched |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ))
    for target in result.targets:
        lines.append(
            f"| `{target.target_tap_vector}` | {target.baseline_value:.6f} | "
            f"{target.pareto_value:.6f} | {target.fractional_value:.6f} | "
            f"{target.full_value:.6f} | {target.pareto_lift:.6f} | "
            f"{target.fractional_lift:.6f} | {target.full_lift:.6f} | "
            f"{target.touched_by_full_method} |"
        )
    lines.extend((
        "",
        "This artifact is a minimal-ring ablation. It is not evidence that the "
        "4 PST x 3 tap or 3 PST x 5 tap publication-scale gate has passed.",
        "",
    ))
    return "\n".join(lines)


def _ablation_row(study, mode, result, targets):
    transfer_cuts = tuple(result.cuts)
    envelope = tuple(
        (
            target,
            max(
                cut.value(study.selector_layout.encode(target))
                for cut in transfer_cuts
            ),
        )
        for target in targets
    )
    return MatpowerPartitionTransferAblationRow(
        mode=mode,
        status=result.status,
        strict_luo_status=result.strict_luo_status,
        integrated_kocuk_luo_status=result.integrated_kocuk_luo_status,
        best_tap_vector=result.best_tap_vector,
        lower_bound=result.lower_bound,
        upper_bound=result.upper_bound,
        relative_gap=result.relative_gap,
        termination_reason=result.termination_reason,
        master_iteration_count=result.master_iteration_count,
        scenario_oracle_call_count=len(result.oracles),
        full_oracle_distinct_tap_count=len(
            frozenset(result.evaluated_tap_vectors)
        ),
        pure_reference_distinct_tap_count=(
            result.partition_reference_distinct_tap_count
        ),
        combined_pure_tap_count=(
            result.full_oracle_and_reference_distinct_tap_count
        ),
        combined_pure_tap_fraction=(
            result.full_oracle_and_reference_tap_fraction
        ),
        partition_reference_round_count=(
            result.partition_reference_round_count
        ),
        partition_baseline_cut_count=(
            result.partition_baseline_master_cut_count
        ),
        partition_pareto_cut_count=result.partition_pareto_master_cut_count,
        partition_fractional_cut_count=(
            result.partition_fractional_reanchor_master_cut_count
        ),
        partition_reference_leaf_solve_count=(
            result.partition_reference_leaf_solve_count
        ),
        partition_reference_failure_count=(
            result.partition_reference_failure_count
        ),
        partition_reference_selection_failure_count=(
            result.partition_reference_selection_failure_count
        ),
        partition_reference_selection_fallback_count=int(getattr(
            result,
            "partition_reference_selection_fallback_count",
            0,
        )),
        active_path_materialized_tap_vectors=(
            result.active_path_materialized_tap_vectors
        ),
        active_path_uses_exhaustive_truth=(
            result.active_path_uses_exhaustive_truth
        ),
        wall_seconds=result.wall_seconds,
        transfer_envelope=envelope,
    )


def _target_ablation(target, rows, full_touched):
    values = {
        mode: rows[mode].transfer_envelope_dict[target]
        for mode in PARTITION_TRANSFER_MODES
    }
    baseline = values["baseline"]
    return MatpowerPartitionTransferTargetAblation(
        target_tap_vector=target,
        baseline_value=baseline,
        pareto_value=values["pareto"],
        fractional_value=values["fractional"],
        full_value=values["full"],
        pareto_lift=values["pareto"] - baseline,
        fractional_lift=values["fractional"] - baseline,
        full_lift=values["full"] - baseline,
        touched_by_full_method=target in full_touched,
    )


def _family_isolation_status(rows):
    expected = {
        "baseline": (False, False, False),
        "pareto": (True, True, False),
        "fractional": (True, False, True),
        "full": (True, True, True),
    }
    return (
        "PASS"
        if all(
            (
                row.partition_baseline_cut_count > 0,
                row.partition_pareto_cut_count > 0,
                row.partition_fractional_cut_count > 0,
            )
            == expected[mode]
            for mode, row in rows.items()
        )
        else "PARTIAL"
    )
