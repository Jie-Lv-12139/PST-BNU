from __future__ import annotations

from pathlib import Path

from pst_decomp.descriptor_separation_step import (
    render_descriptor_separation_step_report,
    run_case54_descriptor_separation_step,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/descriptor_separation_step.md")


def main() -> None:
    result = run_case54_descriptor_separation_step(DATA_DIR)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_descriptor_separation_step_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
