from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc import (
    build_case54_edge_soc_cut_sanity_probe,
    render_edge_soc_cut_sanity_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_cut_sanity.md")


def main() -> None:
    probe = build_case54_edge_soc_cut_sanity_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_edge_soc_cut_sanity_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()

