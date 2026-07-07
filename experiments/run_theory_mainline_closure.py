from __future__ import annotations

from pathlib import Path

from pst_decomp.theory_mainline_closure import (
    build_theory_mainline_closure,
    render_theory_mainline_closure_report,
)


OUTPUT = Path("results/validation/theory_mainline_pst_closure.md")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result = build_theory_mainline_closure()
    OUTPUT.write_text(render_theory_mainline_closure_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
