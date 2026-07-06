from __future__ import annotations

from pathlib import Path

from pst_decomp.socp_diagnostics import (
    build_case54_socp_diagnostics,
    render_socp_diagnostics_report,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/socp_diagnostics.md")


def main() -> None:
    diagnostics = build_case54_socp_diagnostics(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_socp_diagnostics_report(diagnostics), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
