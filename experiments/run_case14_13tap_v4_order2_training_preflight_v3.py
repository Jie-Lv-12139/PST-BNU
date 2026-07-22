#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import run_case14_13tap_v4_order2_training_preflight as base
import run_case14_13tap_v4_order2_training_preflight_v2 as v2
from pst_decomp.case14_congestion_protocol import ROOT


AMENDMENT = (
    ROOT
    / "experiments"
    / "case14_13tap_v4_order2_training_v3_performance_preregistration.json"
)
base.OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_v4_order2_training_preflight_v3.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_amendment() -> tuple[dict[str, object], str, dict[str, object]]:
    raw = AMENDMENT.read_bytes()
    amendment = json.loads(raw.decode("utf-8"))
    if amendment.get("status") != (
        "PREREGISTERED_AFTER_INTERRUPTED_V2_PERFORMANCE_DIAGNOSIS_"
        "BEFORE_V3_PREFLIGHT"
    ):
        raise ValueError("case14 order-two V3 performance amendment is not frozen")
    if _sha256(base.REGISTRATION) != amendment["base_registration_sha256"]:
        raise ValueError("case14 order-two V3 base registration drift")
    if _sha256(v2.AMENDMENT) != amendment["v2_amendment_sha256"]:
        raise ValueError("case14 order-two V3 metadata amendment drift")
    if _sha256(Path(__file__)) != amendment["wrapper_sha256"]:
        raise ValueError("case14 order-two V3 wrapper drift")
    for source in amendment["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"case14 order-two V3 source drift: {source['path']}")
    registration = json.loads(base.REGISTRATION.read_text(encoding="utf-8"))
    return amendment, hashlib.sha256(raw).hexdigest(), registration


def main() -> int:
    amendment, amendment_sha, registration = _load_amendment()
    base._load_registration = lambda: (registration, amendment_sha)
    base.build_load_scenario_set_from_bus_factors = (
        v2._build_with_scalar_configuration
    )
    exit_code = base.main()
    record = json.loads(base.OUTPUT.read_text(encoding="utf-8"))
    record.update({
        "base_registration_sha256": amendment["base_registration_sha256"],
        "configuration_interface_amendment_sha256": (
            amendment["v2_amendment_sha256"]
        ),
        "performance_implementation_amendment_sha256": amendment_sha,
        "performance_implementation_change": amendment["implementation_change"],
        "interrupted_v2_artifact_written": False,
    })
    base.OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
