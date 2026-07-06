from __future__ import annotations

from pathlib import Path

from pst_decomp.pst_toy import PSTTapProblem, optimize_taps, tap_table_rows


OUTPUT = Path("results/validation/pst_bridge_validation.md")


def build_report() -> str:
    problem = PSTTapProblem.sample()
    result = optimize_taps(problem)
    status = "PASS" if (
        result.status == "optimal"
        and result.best_tap == -6
        and abs(result.power_flow - problem.p_target) <= 1e-9
        and result.residual <= 1e-9
    ) else "FAIL"

    lines = [
        "# PST Tap Bridge Validation",
        "",
        f"Status: {status}",
        "",
        "## Problem",
        "",
        f"- tap_values: `{problem.tap_values}`",
        f"- step_deg: `{problem.step_deg}`",
        f"- p_target: `{problem.p_target:.10f}`",
        f"- transfer_scale: `{problem.transfer_scale:.10f}`",
        "",
        "## Selected Tap",
        "",
        f"- status: `{result.status}`",
        f"- best_tap: `{result.best_tap}`",
        f"- objective: `{result.objective:.10f}`",
        f"- angle_delta_rad: `{result.angle_delta:.10f}`",
        f"- power_flow: `{result.power_flow:.10f}`",
        f"- residual: `{result.residual:.10e}`",
        "",
        "## Candidate Table",
        "",
        "| tap | status | angle_delta | power_flow | residual | objective |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for tap, item_status, angle, flow, residual, objective in tap_table_rows(result.candidates):
        lines.append(
            f"| {tap} | {item_status} | {angle:.10f} | "
            f"{flow:.10f} | {residual:.3e} | {objective:.10f} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This is an AC-like scalar bridge, not a full AC OPF claim. It proves",
        "the current code can keep the discrete PST tap in the master layer",
        "while evaluating fixed-tap power-flow recourse separately.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
