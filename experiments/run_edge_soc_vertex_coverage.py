from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_vertex import (
    build_case54_edge_soc_vertex_coverage_probe,
    render_edge_soc_vertex_coverage_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_vertex_coverage.md")


def main() -> None:
    probe = build_case54_edge_soc_vertex_coverage_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_edge_soc_vertex_coverage_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()

