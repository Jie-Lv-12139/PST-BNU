from __future__ import annotations

from pathlib import Path

from pst_decomp.parametric_obbt import (
    build_sample_parametric_obbt_validation,
    render_parametric_obbt_report,
)
from pst_decomp.parametric_obbt_global_audit import (
    build_parametric_obbt_global_validity_audit,
    render_parametric_obbt_global_validity_section,
)


OUTPUT = Path("results/validation/parametric_obbt_validation.md")


def build_report() -> str:
    result = build_sample_parametric_obbt_validation()
    global_audit = build_parametric_obbt_global_validity_audit()
    return (
        render_parametric_obbt_report(result)
        + "\n"
        + render_parametric_obbt_global_validity_section(global_audit)
    )


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
