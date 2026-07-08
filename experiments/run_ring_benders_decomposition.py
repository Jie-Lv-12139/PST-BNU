from dataclasses import replace
from pathlib import Path

from pst_decomp.ring_ac_pst import RingACCase
from pst_decomp.ring_benders_decomposition import solve_ring_benders_pst
from pst_decomp.ring_benders_report import render_ring_benders_report


def main() -> None:
    result = solve_ring_benders_pst(
        case=replace(RingACCase.sample(), tap_values=(-1, 0, 1)),
        max_iterations=2,
        max_nodes_per_tap=4,
        gap_tolerance=1e-3,
        parametric_all_tap_rows=True,
        use_finite_domain_selector_cut_bundle=True,
        use_kocuk_callback_policy=True,
        scenario_count=2,
        scenario_load_multipliers=(0.95, 1.05),
        total_variation_radius=0.4,
        include_finite_domain_bnu_audit=True,
    )
    output = Path("results/validation/ring_benders_decomposition.md")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_ring_benders_report(result), encoding="utf-8")
    print(f"wrote {output}")


if __name__ == "__main__":
    main()
