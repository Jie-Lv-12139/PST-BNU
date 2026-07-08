from pathlib import Path

from pst_decomp.ring_benders_decomposition import build_active_ring_benders_demo
from pst_decomp.ring_benders_report import render_ring_benders_report


def main() -> None:
    result = build_active_ring_benders_demo()
    output = Path("results/validation/ring_benders_decomposition.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_ring_benders_report(result), encoding="utf-8")
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
