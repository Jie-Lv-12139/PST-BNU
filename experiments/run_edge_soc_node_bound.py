from __future__ import annotations

from pathlib import Path

from pst_decomp.edge_soc_node_bound import (
    render_edge_soc_node_bound_report,
    run_case54_edge_soc_node_bound_audit,
)


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/edge_soc_node_bound.md")


def main() -> None:
    result = run_case54_edge_soc_node_bound_audit(
        DATA_DIR,
        max_batch_iterations=4,
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        render_edge_soc_node_bound_report(result),
        encoding="utf-8",
    )
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
