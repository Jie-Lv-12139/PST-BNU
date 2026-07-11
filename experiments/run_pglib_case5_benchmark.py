from pathlib import Path

from pst_decomp.pglib_case5_benchmark import (
    render_pglib_case5_benchmark_report,
    run_pglib_case5_benchmark,
)


OUTPUT_DIR = Path("results/experiments")
RAW_OUTPUT = OUTPUT_DIR / "pglib_case5_comparators.json"
REPORT_OUTPUT = OUTPUT_DIR / "pglib_case5_comparators.md"


def main() -> None:
    result = run_pglib_case5_benchmark()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_OUTPUT.write_text(result.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_pglib_case5_benchmark_report(result),
        encoding="utf-8",
    )
    print(REPORT_OUTPUT)


if __name__ == "__main__":
    main()
