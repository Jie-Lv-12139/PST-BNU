from __future__ import annotations

from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.decomposition_stress import (
    render_decomposition_stress_report,
    run_decomposition_load_stress_sweep,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/decomposition_stress.md")


def main() -> None:
    case = load_case54(DATA_DIR)
    report = run_decomposition_load_stress_sweep(case)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_decomposition_stress_report(report), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
