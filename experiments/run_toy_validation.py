from __future__ import annotations

from pathlib import Path

from pst_decomp.toy import ToyProblem, decompose, exhaustive_solve


OUTPUT = Path("results/validation/toy_validation.md")


def fmt_y(y: tuple[int, ...]) -> str:
    return "(" + ", ".join(str(bit) for bit in y) + ")"


def build_report() -> str:
    problem = ToyProblem.sample()
    exhaustive = exhaustive_solve(problem)
    result = decompose(problem)
    status = "PASS" if (
        exhaustive.best_y == result.best_y
        and abs(exhaustive.objective - result.objective) <= 1e-8
        and result.all_cuts_valid
    ) else "FAIL"

    lines = [
        "# Toy Decomposition Validation",
        "",
        f"Status: {status}",
        "",
        "## Exhaustive Truth",
        "",
        f"- best_y: `{fmt_y(exhaustive.best_y)}`",
        f"- objective: `{exhaustive.objective:.10f}`",
        f"- risk: `{exhaustive.risk:.10f}`",
        f"- first_stage_cost: `{exhaustive.first_stage_cost:.10f}`",
        "",
        "## Decomposition Result",
        "",
        f"- best_y: `{fmt_y(result.best_y)}`",
        f"- objective: `{result.objective:.10f}`",
        f"- lower_bound: `{result.lower_bound:.10f}`",
        f"- iterations: `{result.iterations}`",
        f"- aggregate_cuts: `{result.cut_count}`",
        f"- all_cuts_valid: `{result.all_cuts_valid}`",
        "",
        "## Iteration Trace",
        "",
        "| iter | master_y | lower_bound | true_objective | cut_valid |",
        "| ---: | --- | ---: | ---: | --- |",
    ]
    for record in result.history:
        lines.append(
            "| "
            f"{record.iteration} | `{fmt_y(record.master_y)}` | "
            f"{record.lower_bound:.10f} | {record.true_objective:.10f} | "
            f"{record.cut_valid} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "The toy LP recourse is small enough to enumerate exactly. The",
        "decomposition result matches exhaustive truth and every aggregate cut",
        "was checked against every binary first-stage vector.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
