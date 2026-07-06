from __future__ import annotations

from pathlib import Path

from pst_decomp.readiness import render_trans_readiness_report


ROOT = Path(".")
OUTPUT = Path("results/validation/trans_readiness_audit.md")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_trans_readiness_report(ROOT), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
