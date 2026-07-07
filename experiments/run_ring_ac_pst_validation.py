from __future__ import annotations

from pathlib import Path

from pst_decomp.ring_ac_pst import (
    RingACCase,
    optimize_ring_pst_tap,
    render_ring_ac_pst_report,
)


OUTPUT = Path("results/validation/ring_ac_pst_validation.md")


def build_report() -> str:
    result = optimize_ring_pst_tap(RingACCase.sample())
    return render_ring_ac_pst_report(result)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
