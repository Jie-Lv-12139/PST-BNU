from __future__ import annotations

from pathlib import Path

from pst_decomp.benchmark_repeats import (
    render_repeated_benchmark_report,
    run_repeated_case54_benchmarks,
)
from pst_decomp.case54 import load_case54


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/case54_repeat_timing.md")


def main() -> None:
    case = load_case54(DATA_DIR)
    report = run_repeated_case54_benchmarks(case, repeat_count=3, site_limits=(1, 3))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_repeated_benchmark_report(report), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()

