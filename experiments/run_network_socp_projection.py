from __future__ import annotations

from pathlib import Path

from pst_decomp.network_socp_projection import (
    build_case54_network_socp_projection,
    render_network_socp_projection_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/network_socp_projection.md")


def main() -> None:
    result = build_case54_network_socp_projection(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_network_socp_projection_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
