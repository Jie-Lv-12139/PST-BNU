from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_lp_strengthening import (
    render_edge_soc_lp_strengthening_report,
    run_case54_edge_soc_lp_strengthening,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_lp_strengthening.md")


def main() -> None:
    result = run_case54_edge_soc_lp_strengthening(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_edge_soc_lp_strengthening_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
