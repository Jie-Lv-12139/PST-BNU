from __future__ import annotations

from pathlib import Path

from pst_decomp.kocuk_migration import (
    audit_kocuk_migration,
    render_kocuk_migration_report,
)


REFERENCE_ROOT = Path("../17 分支定界+移相变压器/src/kocuk_bim")
OUTPUT = Path("results/validation/kocuk_migration_audit.md")


def main() -> None:
    audit = audit_kocuk_migration(REFERENCE_ROOT)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_kocuk_migration_report(audit), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
