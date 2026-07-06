from __future__ import annotations

from pathlib import Path

from pst_decomp.case54 import load_case54


DATA_DIR = Path("data/54_nodes")
OUTPUT = Path("results/validation/case54_inventory.md")


def build_report() -> str:
    case = load_case54(DATA_DIR)
    total_load = sum(node.load_kva for node in case.nodes.values())
    status = "PASS" if (
        len(case.nodes) == 54
        and len(case.branches) == 61
        and case.source_nodes == (51, 52, 53, 54)
    ) else "FAIL"

    lines = [
        "# 54-Node Case Inventory",
        "",
        f"Status: {status}",
        "",
        "## Counts",
        "",
        f"- nodes: `{len(case.nodes)}`",
        f"- branches: `{len(case.branches)}`",
        f"- source_nodes: `{case.source_nodes}`",
        f"- total_load_kva: `{total_load:.4f}`",
        "",
        "## Base Parameters",
        "",
        f"- V_BASE: `{case.params.get('V_BASE')}`",
        f"- S_BASE: `{case.params.get('S_BASE')}`",
        f"- R_PER_KILO: `{case.params.get('R_PER_KILO')}`",
        f"- X_PER_KILO: `{case.params.get('X_PER_KILO')}`",
        f"- V_LOWER_BOUND: `{case.params.get('V_LOWER_BOUND')}`",
        f"- V_UPPER_BOUND: `{case.params.get('V_UPPER_BOUND')}`",
        "",
        "## Next Use",
        "",
        "This validates that the copied 54-node files can be parsed locally.",
        "The next large-case step can build an AC/PST smoke experiment on top",
        "of this loader without touching the upstream `10` folders.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_report(), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
