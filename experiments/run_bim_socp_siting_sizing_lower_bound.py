from __future__ import annotations

from pathlib import Path

from pst_decomp.bim_socp_siting_sizing_lower_bound import (
    render_bim_socp_siting_sizing_lower_bound_report,
    run_case54_bim_socp_siting_sizing_lower_bound,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/bim_socp_siting_sizing_lower_bound.md")


def main() -> None:
    result = run_case54_bim_socp_siting_sizing_lower_bound(DATA_DIR, site_limit=2)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_bim_socp_siting_sizing_lower_bound_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
