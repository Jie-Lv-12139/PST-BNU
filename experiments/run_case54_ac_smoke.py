from __future__ import annotations

from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.case54_ac import Case54ACConfig, optimize_case54_tap


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/case54_ac_smoke.md")


def build_report() -> str:
    case = load_case54(DATA_DIR)
    config = Case54ACConfig.smoke()
    result = optimize_case54_tap(case, config)
    converged = tuple(item for item in result.candidates if item.status == "converged")
    worst_residual = max((item.max_residual for item in converged), default=float("inf"))
    status = "PASS" if (
        result.status == "optimal"
        and result.best_tap is not None
        and len(result.candidates) == len(config.tap_values)
        and len(converged) == len(result.candidates)
        and worst_residual <= 1e-6
    ) else "FAIL"

    lines = [
        "# 54-Node AC-PF PST Smoke",
        "",
        f"Status: {status}",
        "",
        "## Configuration",
        "",
        f"- nodes: `{len(case.nodes)}`",
        f"- branches: `{len(case.branches)}`",
        f"- source_nodes: `{case.source_nodes}`",
        f"- pst_branch: `{config.pst_from_node} -> {config.pst_to_node}`",
        f"- tap_values: `{config.tap_values}`",
        f"- step_deg: `{config.step_deg:.6f}`",
        f"- load_scale: `{config.load_scale:.6f}`",
        f"- tolerance: `{config.tolerance:.1e}`",
        "",
        "## Selected Tap",
        "",
        f"- status: `{result.status}`",
        f"- best_tap: `{result.best_tap}`",
        f"- objective: `{result.objective:.10f}`",
        "",
        "## Candidate Table",
        "",
        "| tap | status | residual | v_min | v_max | loss | mean_abs_angle | objective | iter |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in result.candidates:
        lines.append(
            f"| {item.tap} | {item.status} | {item.max_residual:.3e} | "
            f"{item.v_min:.8f} | {item.v_max:.8f} | {item.real_loss:.10f} | "
            f"{item.mean_abs_angle:.10f} | {item.objective:.10f} | "
            f"{item.iterations} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This is a dependency-free 54-node AC power-flow smoke test. It keeps",
        "the PST tap discrete, solves each fixed tap as a nonlinear AC",
        "subproblem, and ranks converged candidates by the local objective.",
        "The result is a numerical bridge from the toy/PST decomposition checks",
        "toward larger near-AC PST tap optimization experiments.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
