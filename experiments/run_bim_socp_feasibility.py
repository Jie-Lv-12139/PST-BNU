from __future__ import annotations

from pathlib import Path

from pst_decomp.bim_socp_feasibility import (
    render_bim_socp_feasibility_report,
    solve_case54_fixed_tap_bim_socp,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/bim_socp_feasibility.md")


def main() -> None:
    result = solve_case54_fixed_tap_bim_socp(DATA_DIR, tap=0)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_bim_socp_feasibility_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
