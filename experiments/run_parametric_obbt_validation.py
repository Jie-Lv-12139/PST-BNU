from __future__ import annotations

from pathlib import Path

from pst_decomp.parametric_obbt import (
    build_sample_parametric_obbt_validation,
    render_parametric_obbt_report,
)


OUTPUT = Path("results/validation/parametric_obbt_validation.md")


def build_report() -> str:
    result = build_sample_parametric_obbt_validation()
    return render_parametric_obbt_report(result)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
