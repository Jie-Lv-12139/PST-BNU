from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_cut_pool import (
    build_case54_leaf_cut_pool,
    render_leaf_cut_pool_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_cut_pool.md")


def main() -> None:
    pool = build_case54_leaf_cut_pool(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_leaf_cut_pool_report(pool),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
