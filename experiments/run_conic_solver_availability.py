from __future__ import annotations

from pathlib import Path

from pst_decomp.conic_solver_availability import (
    build_current_conic_solver_availability,
    render_conic_solver_availability_report,
)


OUTPUT = Path("results/validation/conic_solver_availability.md")


def main() -> None:
    audit = build_current_conic_solver_availability()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_conic_solver_availability_report(audit),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
