from __future__ import annotations

from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.decomposition_benchmark import (
    render_decomposition_report,
    run_finite_decomposition_benchmark,
)
from pst_decomp.pst_siting import (
    default_case54_candidate_sites,
    default_case54_size_options,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/decomposition_benchmark.md")


def main() -> None:
    case = load_case54(DATA_DIR)
    sites = default_case54_candidate_sites(case, limit=3)
    sizes = default_case54_size_options()
    result = run_finite_decomposition_benchmark(case, sites, sizes)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_decomposition_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
