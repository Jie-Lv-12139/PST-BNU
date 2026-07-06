from __future__ import annotations

from pathlib import Path

from pst_decomp.spatial_tree import (
    build_case54_spatial_tree_coverage_probe,
    render_spatial_tree_coverage_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/spatial_tree_coverage.md")


def main() -> None:
    probe = build_case54_spatial_tree_coverage_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_spatial_tree_coverage_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
