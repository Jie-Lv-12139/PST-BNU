from pathlib import Path

from pst_decomp.meshed_topology_gate import (
    render_meshed_topology_gate_report,
    run_meshed_topology_gate,
)


OUTPUT_DIR = Path("results/experiments")
RAW_OUTPUT = OUTPUT_DIR / "meshed_topology_gate.json"
REPORT_OUTPUT = OUTPUT_DIR / "meshed_topology_gate.md"


def main() -> None:
    result = run_meshed_topology_gate()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    RAW_OUTPUT.write_text(result.to_json(), encoding="utf-8")
    REPORT_OUTPUT.write_text(
        render_meshed_topology_gate_report(result),
        encoding="utf-8",
    )
    print(REPORT_OUTPUT)


if __name__ == "__main__":
    main()
