from __future__ import annotations

from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import (
    default_case54_candidate_sites,
    default_case54_size_options,
    optimize_siting_sizing,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/pst_siting_validation.md")


def build_report() -> str:
    case = load_case54(DATA_DIR)
    sites = default_case54_candidate_sites(case, limit=3)
    sizes = default_case54_size_options()
    result = optimize_siting_sizing(case, sites, sizes)
    converged = tuple(item for item in result.candidates if item.status == "converged")
    solved = tuple(
        item
        for item in result.candidates
        if item.status in {"converged", "capacity_violation"}
    )
    worst_residual = max((item.max_residual for item in solved), default=float("inf"))
    status = "PASS" if (
        result.status == "optimal"
        and result.best_site is not None
        and len(converged) > 0
        and len(solved) == len(result.candidates)
        and worst_residual <= 1e-6
    ) else "FAIL"

    lines = [
        "# PST Siting Sizing Validation",
        "",
        f"Status: {status}",
        "",
        "## Domain",
        "",
        f"- candidate_sites: `{sites}`",
        f"- candidate_count: `{len(result.candidates)}`",
        f"- size_options: `{tuple(size.name for size in sizes)}`",
        "",
        "## Selected Candidate",
        "",
        f"- status: `{result.status}`",
        f"- best_site: `{result.best_site}`",
        f"- best_size_name: `{result.best_size_name}`",
        f"- best_tap: `{result.best_tap}`",
        f"- objective: `{result.objective:.10f}`",
        "",
        "## Capacity Gate",
        "",
        "- status `converged` means AC residual and PST MVA rating both pass.",
        "- status `capacity_violation` means the AC solve converged but the",
        "  selected size rating is smaller than the computed PST branch MVA.",
        "",
        "## Size Options",
        "",
        "| name | rating_mva | tap_values | step_deg | install_cost |",
        "| --- | ---: | --- | ---: | ---: |",
    ]
    for size in sizes:
        lines.append(
            f"| {size.name} | {size.rating_mva:.3f} | `{size.tap_values}` | "
            f"{size.step_deg:.3f} | {size.install_cost:.6f} |"
        )
    lines.extend([
        "",
        "## Candidate Table",
        "",
        "| site | size | tap | status | pst_mva | margin | residual | objective |",
        "| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |",
    ])
    for item in sorted(result.candidates, key=lambda row: row.objective):
        lines.append(
            f"| {item.site} | {item.size.name} | {item.tap} | {item.status} | "
            f"{item.pst_flow_mva:.8f} | {item.capacity_margin_mva:.8f} | "
            f"{item.max_residual:.3e} | "
            f"{item.objective:.10f} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This is the first closed-loop numerical PST siting/sizing prototype.",
        "The master domain is finite: site, size option, and tap. Each fixed",
        "choice calls the 54-node AC power-flow subproblem. The present size",
        "model changes tap range, phase step, rating, and install cost. Thermal",
        "feasibility is now enforced on the selected PST branch apparent MVA.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
