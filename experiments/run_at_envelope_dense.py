from __future__ import annotations

from pathlib import Path

from pst_decomp.at_envelope_dense import (
    build_case54_at_envelope_dense_probe,
    render_at_envelope_dense_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/at_envelope_dense.md")


def main() -> None:
    probe = build_case54_at_envelope_dense_probe(DATA_DIR, samples=41)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_at_envelope_dense_report(probe),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
