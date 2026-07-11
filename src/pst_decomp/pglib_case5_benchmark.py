from __future__ import annotations

from pathlib import Path
from typing import Sequence

from .matpower_case import load_pglib_case
from .matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    select_minimum_rating_cycle_branch,
)
from .pglib_publication_benchmark import (
    PGLibPublicationBenchmarkResult,
    PGLibPublicationComparatorRow,
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")
PGLibComparatorRow = PGLibPublicationComparatorRow
PGLibCase5BenchmarkResult = PGLibPublicationBenchmarkResult


def build_case5_publication_study(
    tap_values: Sequence[int] = (-3, -2, -1, 0, 1, 2, 3),
) -> MatpowerPSTCase:
    network = load_pglib_case(CASE_PATH)
    branch_index = select_minimum_rating_cycle_branch(network)
    return MatpowerPSTCase(
        network=network,
        pst_devices=(
            PSTDevice(branch_index, tuple(int(value) for value in tap_values), 1.0),
        ),
    )


def run_pglib_case5_benchmark(
    *,
    tap_values: Sequence[int] = (-3, -2, -1, 0, 1, 2, 3),
    parametric_obbt_variable_names: Sequence[str] | None = None,
    max_spatial_nodes: int | None = 31,
    require_branching_certificate: bool = False,
) -> PGLibCase5BenchmarkResult:
    return run_pglib_publication_benchmark(
        build_case5_publication_study(tap_values),
        require_branching_certificate=require_branching_certificate,
        max_spatial_nodes=max_spatial_nodes,
        parametric_obbt_variable_names=parametric_obbt_variable_names,
    )


def render_pglib_case5_benchmark_report(
    result: PGLibCase5BenchmarkResult,
) -> str:
    return render_pglib_publication_benchmark_report(result)
