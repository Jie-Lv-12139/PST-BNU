from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_cut_pool_audit import (
    build_case54_leaf_cut_pool_audit,
    render_leaf_cut_pool_audit_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_cut_pool_audit.md")


def main() -> None:
    audit = build_case54_leaf_cut_pool_audit(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_leaf_cut_pool_audit_report(audit),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
