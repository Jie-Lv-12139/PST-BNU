from __future__ import annotations

from pathlib import Path

from pst_decomp.spatial_branching import (
    build_case54_spatial_branching_probe,
    render_spatial_branching_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/spatial_branching_probe.md")


def main() -> None:
    probe = build_case54_spatial_branching_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_spatial_branching_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
