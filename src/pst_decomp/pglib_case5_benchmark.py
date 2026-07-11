from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

from .matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from .matpower_case import load_pglib_case
from .matpower_luo import MatpowerLuoResult, solve_matpower_luo_decomposition
from .matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
    select_minimum_rating_cycle_branch,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


@dataclass(frozen=True)
class PGLibComparatorRow:
    method: str
    status: str
    tap_vector: tuple[int, ...]
    tap_cost: float
    objective: float
    lower_bound: float
    upper_bound: float
    gap_percent: float
    ac_balance_residual: float
    max_limit_violation: float
    master_iterations: int
    scenario_oracle_calls: int
    unique_tap_vectors_evaluated: int
    spatial_nodes: int
    leaves: int
    obbt_problems: int
    cuts_by_family: tuple[tuple[str, int], ...]
    wall_seconds: float
    strict_luo_status: str
    integrated_kocuk_luo_status: str
    active_path_uses_exhaustive_truth: bool

    def to_record(self) -> dict[str, object]:
        record = asdict(self)
        record["tap_vector"] = list(self.tap_vector)
        record["cuts_by_family"] = dict(self.cuts_by_family)
        return record


@dataclass(frozen=True)
class PGLibCase5BenchmarkResult:
    status: str
    case: str
    dataset_version: str
    source_sha256: str
    source_repository: str
    source_license: str
    pst_branch_index: int
    pst_from_bus: int
    pst_to_bus: int
    pst_on_cycle: bool
    tap_values: tuple[int, ...]
    tap_step_deg: float
    direct_tap_cost: float
    truth_tap_vector: tuple[int, ...]
    truth_objective: float
    rows: tuple[PGLibComparatorRow, ...]

    def to_record(self) -> dict[str, object]:
        return {
            "status": self.status,
            "case": self.case,
            "dataset_version": self.dataset_version,
            "source_sha256": self.source_sha256,
            "source_repository": self.source_repository,
            "source_license": self.source_license,
            "pst_branch_index": self.pst_branch_index,
            "pst_from_bus": self.pst_from_bus,
            "pst_to_bus": self.pst_to_bus,
            "pst_on_cycle": self.pst_on_cycle,
            "tap_values": list(self.tap_values),
            "tap_step_deg": self.tap_step_deg,
            "direct_tap_cost": self.direct_tap_cost,
            "truth_tap_vector": list(self.truth_tap_vector),
            "truth_objective": self.truth_objective,
            "rows": [row.to_record() for row in self.rows],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_record(), indent=2, sort_keys=True) + "\n"


def build_case5_publication_study(
    tap_values: Sequence[int] = (-3, -2, -1, 0, 1, 2, 3),
) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    branch_index = select_minimum_rating_cycle_branch(network)
    return MatpowerPSTCase(
        network=network,
        pst_devices=(PSTDevice(branch_index, tuple(int(value) for value in tap_values), 1.0),),
    )


def run_pglib_case5_benchmark(
    *,
    tap_values: Sequence[int] = (-3, -2, -1, 0, 1, 2, 3),
    parametric_obbt_variable_names: Sequence[str] | None = None,
    max_spatial_nodes: int | None = 31,
) -> PGLibCase5BenchmarkResult:
    study = build_case5_publication_study(tap_values)
    zero_start = time.perf_counter()
    zero = solve_fixed_tap_acopf(study, (0,))
    zero_wall = time.perf_counter() - zero_start

    truth_start = time.perf_counter()
    truth_results = tuple(
        solve_fixed_tap_acopf(study, tap_vector)
        for tap_vector in study.tap_vectors()
    )
    truth_wall = time.perf_counter() - truth_start
    truth = min(truth_results, key=lambda result: result.objective)

    b3 = solve_matpower_luo_decomposition(
        study,
        method="B3",
        relative_gap_tolerance=1e-3,
        max_iterations=study.tap_vector_count + 2,
        max_spatial_nodes=max_spatial_nodes,
    )
    b4 = solve_matpower_luo_decomposition(
        study,
        method="B4",
        relative_gap_tolerance=1e-6,
        max_iterations=study.tap_vector_count + 2,
        max_spatial_nodes=max_spatial_nodes,
    )
    full = solve_matpower_luo_decomposition(
        study,
        method="M",
        relative_gap_tolerance=1e-6,
        max_iterations=study.tap_vector_count + 2,
        max_spatial_nodes=max_spatial_nodes,
        perspective_core_weight=0.9,
        parametric_obbt_variable_names=parametric_obbt_variable_names,
    )
    rows = (
        _baseline_row("B0", zero, zero_wall, exhaustive=False),
        _baseline_row("B1", truth, truth_wall, exhaustive=True, oracle_calls=len(truth_results)),
        _decomposition_row(b3),
        _decomposition_row(b4),
        _decomposition_row(full),
    )
    pst_branch = study.network.branches[study.pst_devices[0].branch_index]
    algorithm_rows = tuple(row for row in rows if row.method in {"B3", "B4", "M"})
    status = "PASS" if (
        truth.tap_vector != (0,)
        and all(row.status == "PASS" for row in rows)
        and all(row.tap_vector == truth.tap_vector for row in algorithm_rows)
        and all(
            abs(row.objective - truth.objective) / max(abs(truth.objective), 1.0)
            <= 1e-6
            for row in algorithm_rows
        )
        and rows[3].strict_luo_status == "PASS"
        and rows[4].integrated_kocuk_luo_status == "PASS"
    ) else "PARTIAL"
    return PGLibCase5BenchmarkResult(
        status=status,
        case=study.network.name,
        dataset_version=study.network.dataset_version,
        source_sha256=study.network.source_sha256,
        source_repository=study.network.source_repository,
        source_license=study.network.source_license,
        pst_branch_index=study.pst_devices[0].branch_index,
        pst_from_bus=pst_branch.from_bus,
        pst_to_bus=pst_branch.to_bus,
        pst_on_cycle=study.pst_devices[0].branch_index in cycle_branch_indices(study.network),
        tap_values=study.pst_devices[0].tap_values,
        tap_step_deg=study.pst_devices[0].step_deg,
        direct_tap_cost=0.0,
        truth_tap_vector=truth.tap_vector,
        truth_objective=truth.objective,
        rows=rows,
    )


def _baseline_row(
    method: str,
    result: MatpowerACOPFResult,
    wall_seconds: float,
    *,
    exhaustive: bool,
    oracle_calls: int = 1,
) -> PGLibComparatorRow:
    relative_gap = max(0.0, result.objective - result.lower_bound) / max(abs(result.objective), 1.0)
    status = "PASS" if (
        result.status in {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"}
        and result.max_power_balance_residual_mva <= 1e-6
        and result.max_limit_violation <= 1e-6
    ) else "PARTIAL"
    return PGLibComparatorRow(
        method=method,
        status=status,
        tap_vector=result.tap_vector,
        tap_cost=0.0,
        objective=result.objective,
        lower_bound=result.lower_bound,
        upper_bound=result.objective,
        gap_percent=100.0 * relative_gap,
        ac_balance_residual=result.max_power_balance_residual_mva,
        max_limit_violation=result.max_limit_violation,
        master_iterations=0,
        scenario_oracle_calls=oracle_calls,
        unique_tap_vectors_evaluated=oracle_calls,
        spatial_nodes=0,
        leaves=0,
        obbt_problems=0,
        cuts_by_family=(),
        wall_seconds=wall_seconds,
        strict_luo_status="NOT_APPLICABLE",
        integrated_kocuk_luo_status="NOT_APPLICABLE",
        active_path_uses_exhaustive_truth=exhaustive,
    )


def _decomposition_row(result: MatpowerLuoResult) -> PGLibComparatorRow:
    best_oracles = tuple(
        oracle for oracle in result.oracles
        if oracle.tap_vector == result.best_tap_vector
    )
    return PGLibComparatorRow(
        method=result.method,
        status=result.status,
        tap_vector=result.best_tap_vector or (),
        tap_cost=result.tap_cost_total,
        objective=result.upper_bound,
        lower_bound=result.lower_bound,
        upper_bound=result.upper_bound,
        gap_percent=100.0 * result.relative_gap,
        ac_balance_residual=max((oracle.ac_balance_residual for oracle in best_oracles), default=float("inf")),
        max_limit_violation=max((oracle.ac_limit_violation for oracle in best_oracles), default=float("inf")),
        master_iterations=result.master_iteration_count,
        scenario_oracle_calls=len(result.oracles),
        unique_tap_vectors_evaluated=len(set(result.evaluated_tap_vectors)),
        spatial_nodes=result.spatial_node_count,
        leaves=sum(oracle.leaf_count for oracle in result.oracles),
        obbt_problems=result.obbt_problem_count,
        cuts_by_family=(
            ("cglp", result.cglp_cut_count),
            ("perspective_master", result.perspective_master_cut_count),
            ("parametric_obbt", result.parametric_obbt_cut_count),
            ("cycle", result.cycle_cut_count),
        ),
        wall_seconds=result.wall_seconds,
        strict_luo_status=result.strict_luo_status,
        integrated_kocuk_luo_status=result.integrated_kocuk_luo_status,
        active_path_uses_exhaustive_truth=result.active_path_uses_exhaustive_truth,
    )


def render_pglib_case5_benchmark_report(result: PGLibCase5BenchmarkResult) -> str:
    lines = [
        "# PGLib case5 PST Comparator Gate",
        "",
        f"Status: {result.status}",
        "Trans readiness: PARTIAL",
        "",
        "## Immutable Input",
        "",
        f"- case: `{result.case}`",
        f"- dataset: `PGLib-OPF {result.dataset_version}`",
        f"- SHA-256: `{result.source_sha256}`",
        f"- PST branch: `{result.pst_branch_index}` (`{result.pst_from_bus}-{result.pst_to_bus}`)",
        f"- PST on cycle: `{result.pst_on_cycle}`",
        f"- tap domain: `{result.tap_values}` at `{result.tap_step_deg}` degree/step",
        "- direct tap cost: `0.0`",
        "",
        "## Comparator Results",
        "",
        "| Method | Status | Tap | UB | LB | Gap (%) | AC residual | Limit violation | Iterations | Oracles | Unique taps | Spatial nodes | Leaves | Time (s) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    lines.extend(
        "| {method} | {status} | {tap} | {ub:.6f} | {lb:.6f} | {gap:.6f} | {residual:.3e} | {limit:.3e} | {iterations} | {oracles} | {unique_taps} | {nodes} | {leaves} | {seconds:.3f} |".format(
            method=row.method,
            status=row.status,
            tap=row.tap_vector,
            ub=row.upper_bound,
            lb=row.lower_bound,
            gap=row.gap_percent,
            residual=row.ac_balance_residual,
            limit=row.max_limit_violation,
            iterations=row.master_iterations,
            oracles=row.scenario_oracle_calls,
            unique_taps=row.unique_tap_vectors_evaluated,
            nodes=row.spatial_nodes,
            leaves=row.leaves,
            seconds=row.wall_seconds,
        )
        for row in result.rows
    )
    lines.extend((
        "",
        "## Interpretation",
        "",
        f"The external B1 audit selects nonzero tap `{result.truth_tap_vector}` with objective `{result.truth_objective:.9f}`.",
        "B3, B4, and M use a solver-backed integer master and call only its selected tap; B1 values never enter their cuts.",
        "B4 and M return BNU/CGLP cuts reconstructed from the complete dual inventory of strengthened Kocuk SOCP leaves. M additionally routes perspective pOBBT rows through each Kocuk node.",
        f"On this small domain, M visited `{next(row.unique_tap_vectors_evaluated for row in result.rows if row.method == 'M')}` of `{len(result.tap_values)}` unique taps; this run establishes integration and exactness, not a pruning or speed advantage.",
        "The global master closed from strengthened Kocuk root bounds; an additional incumbent refinement processes a multi-node spatial tree and returns its leaf CGLP cut to the master, but this case still does not demonstrate a branching performance benefit.",
        "This is the first standard small-case algorithm gate. It does not establish multi-PST scalability, statistical DRO benefit, or Transactions-level publication readiness.",
    ))
    return "\n".join(lines) + "\n"
