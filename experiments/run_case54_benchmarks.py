from __future__ import annotations

from pathlib import Path

from pst_decomp.benchmarks import (
    render_benchmark_report,
    run_case54_benchmark_suite,
)
from pst_decomp.case54 import load_case54


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/case54_benchmarks.md")


def main() -> None:
    case = load_case54(DATA_DIR)
    rows = run_case54_benchmark_suite(case, site_limits=(1, 3, 6))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_benchmark_report(rows), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
