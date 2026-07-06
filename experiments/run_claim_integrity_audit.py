from __future__ import annotations

from pathlib import Path

from pst_decomp.claim_integrity import (
    audit_default_claims,
    render_claim_integrity_report,
)


ROOT = Path(".")
OUTPUT = Path("results/validation/claim_integrity_audit.md")


def main() -> None:
    audit = audit_default_claims(ROOT)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render_claim_integrity_report(audit), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
