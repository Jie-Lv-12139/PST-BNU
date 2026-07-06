from __future__ import annotations

from pathlib import Path

from pst_decomp.ac_pf import TwoBusCase, optimize_ac_taps


OUTPUT = Path("results/validation/ac_pf_tap_validation.md")


def build_report() -> str:
    case = TwoBusCase.sample()
    result = optimize_ac_taps(case)
    status = "PASS" if (
        result.status == "optimal"
        and result.best_tap is not None
        and result.best_tap != 0
        and result.max_residual <= 1e-7
    ) else "FAIL"

    lines = [
        "# AC-PF Tap Optimization Validation",
        "",
        f"Status: {status}",
        "",
        "## Case",
        "",
        f"- r: `{case.r:.6f}`",
        f"- x: `{case.x:.6f}`",
        f"- p_load: `{case.p_load:.6f}`",
        f"- q_load: `{case.q_load:.6f}`",
        f"- tap_values: `{case.tap_values}`",
        f"- step_deg: `{case.step_deg:.6f}`",
        "",
        "## Selected Tap",
        "",
        f"- status: `{result.status}`",
        f"- best_tap: `{result.best_tap}`",
        f"- objective: `{result.objective:.10f}`",
        f"- theta_pq_rad: `{result.theta_pq:.10f}`",
        f"- vm_pq: `{result.vm_pq:.10f}`",
        f"- real_loss: `{result.real_loss:.10f}`",
        f"- max_residual: `{result.max_residual:.3e}`",
        "",
        "## Candidate Table",
        "",
        "| tap | status | theta | vm | loss | residual | objective | iter |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in result.candidates:
        lines.append(
            f"| {item.tap} | {item.status} | {item.theta_pq:.10f} | "
            f"{item.vm_pq:.10f} | {item.real_loss:.10f} | "
            f"{item.max_residual:.3e} | {item.objective:.10f} | "
            f"{item.iterations} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This milestone uses actual two-bus AC power-flow equations for each",
        "fixed PST tap. The discrete tap remains in the master enumeration,",
        "and the fixed-tap subproblem returns voltage, angle, loss, and",
        "equation residual diagnostics.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
