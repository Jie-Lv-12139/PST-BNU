from __future__ import annotations

from pathlib import Path

from pst_decomp.luo_mehrotra_decomposition import (
    build_luo_mehrotra_toy_validation,
    render_luo_mehrotra_report,
)


OUTPUT = Path("results/validation/luo_mehrotra_decomposition.md")


def main() -> None:
    result = build_luo_mehrotra_toy_validation()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_luo_mehrotra_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
