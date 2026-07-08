from __future__ import annotations

from pathlib import Path

from pst_decomp.ring_ac_pst import RingACCase
from pst_decomp.ring_two_stage_decomposition import (
    render_ring_two_stage_pst_report,
    solve_ring_two_stage_pst,
)


OUTPUT = Path("results/validation/ring_solver_backed_spatial_bnb.md")


def main() -> None:
    result = solve_ring_two_stage_pst(
        case=RingACCase.sample(),
        max_nodes_per_tap=4,
        use_kocuk_callback_policy=True,
        include_branching_certificate=True,
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_ring_two_stage_pst_report(result), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
