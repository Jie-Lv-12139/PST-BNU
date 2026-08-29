#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import run_case118_h2_pressure_v4_order2_formal as base
from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_h2_pressure_v4_order2_formal_retry_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_h2_pressure_v4_order2_formal_v2.json"
)
REPORT = OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_retry() -> None:
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_BLIND_FORMAL_M":
        raise ValueError("case118 H2 formal retry is not frozen")
    if registration["execution_revision"] != "NUMERICAL_RECOVERY_ONLY":
        raise ValueError("case118 H2 formal retry scope drifted")
    incident = registration["parent_execution_incident"]
    if _sha256(ROOT / incident["path"]) != incident["sha256"]:
        raise ValueError("case118 H2 formal incident drifted")
    if _sha256(Path(__file__)) != registration["wrapper"]["sha256"]:
        raise ValueError("case118 H2 formal retry wrapper drifted")


def main() -> int:
    _validate_retry()
    base.PREREGISTRATION = PREREGISTRATION
    base.OUTPUT = OUTPUT
    base.REPORT = REPORT
    return base.main()


if __name__ == "__main__":
    raise SystemExit(main())
