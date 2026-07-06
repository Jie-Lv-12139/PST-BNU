from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_relaxation_bundle import (
    build_case54_leaf_relaxation_bundle,
    render_leaf_relaxation_bundle_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_relaxation_bundle.md")


def main() -> None:
    bundle = build_case54_leaf_relaxation_bundle(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_leaf_relaxation_bundle_report(bundle),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
