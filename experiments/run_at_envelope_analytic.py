from __future__ import annotations

from pathlib import Path

from pst_decomp.at_envelope_analytic import (
    build_case54_at_envelope_analytic_probe,
    render_at_envelope_analytic_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/at_envelope_analytic.md")


def main() -> None:
    probe = build_case54_at_envelope_analytic_probe(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_at_envelope_analytic_report(probe),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
