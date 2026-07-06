from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_cut_pool_lp_attachment import (
    render_leaf_cut_pool_lp_attachment_report,
    run_case54_leaf_cut_pool_lp_attachment,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_cut_pool_lp_attachment.md")


def main() -> None:
    result = run_case54_leaf_cut_pool_lp_attachment(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_leaf_cut_pool_lp_attachment_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
