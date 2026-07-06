from __future__ import annotations

from pathlib import Path

from pst_decomp.leaf_envelopes import (
    build_case54_leaf_envelope_probe,
    render_leaf_envelope_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/leaf_envelope_validity.md")


def main() -> None:
    probe = build_case54_leaf_envelope_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_leaf_envelope_report(probe), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
