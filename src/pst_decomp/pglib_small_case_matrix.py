from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .matpower_network import MatpowerPSTCase
from .matpower_publication_study import build_publication_study
from .pglib_case5_benchmark import build_case5_publication_study
from .pglib_publication_benchmark import (
    COMPARATOR_METHODS,
    PGLibPublicationBenchmarkResult,
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


PGLIB_DIR = Path("data/pglib/v23.07")
_CASE_PATHS = {
    "case5": PGLIB_DIR / "pglib_opf_case5_pjm.m",
    "case14": PGLIB_DIR / "pglib_opf_case14_ieee.m",
    "case30": PGLIB_DIR / "pglib_opf_case30_ieee.m",
}


@dataclass(frozen=True)
class NamedPublicationStudy:
    study: MatpowerPSTCase
    placement_evidence: object | None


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


def publication_result_paths(
    case_name: str,
    *,
    pst_count: int = 1,
) -> tuple[Path, Path]:
    publication_case_path(case_name)
    if pst_count <= 0:
        raise ValueError("PST count must be positive")
    suffix = "" if pst_count == 1 else f"_pst{pst_count}"
    stem = f"pglib_{case_name}{suffix}_comparators"
    output_dir = Path("results/experiments")
    return output_dir / f"{stem}.json", output_dir / f"{stem}.md"


def build_named_publication_study(
    case_name: str,
    *,
    pst_count: int,
    tap_values: Sequence[int],
) -> NamedPublicationStudy:
    case_path = publication_case_path(case_name)
    if case_name == "case5" and pst_count == 1:
        return NamedPublicationStudy(
            study=build_case5_publication_study(tap_values),
            placement_evidence=None,
        )
    publication = build_publication_study(
        case_path,
        pst_count=pst_count,
        tap_values=tap_values,
    )
    return NamedPublicationStudy(publication.study, publication.placement)


def run_named_publication_matrix(
    case_name: str,
    *,
    tap_values: Sequence[int],
    pst_count: int = 1,
    methods: Sequence[str] = COMPARATOR_METHODS,
    max_spatial_nodes: int | None = 31,
    require_branching_certificate: bool = False,
) -> PGLibPublicationBenchmarkResult:
    named = build_named_publication_study(
        case_name,
        pst_count=pst_count,
        tap_values=tap_values,
    )
    variable_names = tuple(
        name
        for device in named.study.pst_devices
        for name in (f"cij_{device.branch_index}", f"sij_{device.branch_index}")
    )
    return run_pglib_publication_benchmark(
        named.study,
        methods=methods,
        require_branching_certificate=require_branching_certificate,
        max_spatial_nodes=max_spatial_nodes,
        parametric_obbt_variable_names=variable_names,
        placement_evidence=named.placement_evidence,
    )


def write_named_publication_matrix(
    case_name: str,
    result: PGLibPublicationBenchmarkResult,
) -> tuple[Path, Path]:
    raw_path, report_path = publication_result_paths(
        case_name,
        pst_count=result.pst_count,
    )
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(result.to_json(), encoding="utf-8")
    report_path.write_text(
        render_pglib_publication_benchmark_report(result),
        encoding="utf-8",
    )
    return raw_path, report_path
