#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import run_case14_13tap_v4_order2_training_preflight as base
from pst_decomp.case14_congestion_protocol import ROOT


AMENDMENT = (
    ROOT
    / "experiments"
    / "case14_13tap_v4_order2_training_v2_preregistration.json"
)
base.OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_v4_order2_training_preflight_v2.json"
)
_ORIGINAL_BUILD = base.build_load_scenario_set_from_bus_factors


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_amendment() -> tuple[dict[str, object], str]:
    raw = AMENDMENT.read_bytes()
    record = json.loads(raw.decode("utf-8"))
    if record.get("status") != (
        "PREREGISTERED_AFTER_CONFIGURATION_SERIALIZATION_FAILURE_"
        "BEFORE_V2_PREFLIGHT"
    ):
        raise ValueError("case14 order-two V2 amendment is not frozen")
    if _sha256(base.REGISTRATION) != record["base_registration_sha256"]:
        raise ValueError("case14 order-two V2 base registration drift")
    if _sha256(Path(__file__)) != record["wrapper_sha256"]:
        raise ValueError("case14 order-two V2 wrapper drift")
    return record, hashlib.sha256(raw).hexdigest()


def _build_with_scalar_configuration(*args, generator_configuration, **kwargs):
    configuration = dict(generator_configuration)
    if configuration.get("formal_use") is not False:
        raise ValueError("case14 order-two V2 expected one boolean metadata field")
    configuration["formal_use"] = "false"
    return _ORIGINAL_BUILD(
        *args,
        generator_configuration=configuration,
        **kwargs,
    )


def main() -> int:
    _amendment, amendment_sha = _load_amendment()
    base.build_load_scenario_set_from_bus_factors = (
        _build_with_scalar_configuration
    )
    exit_code = base.main()
    record = json.loads(base.OUTPUT.read_text(encoding="utf-8"))
    record["configuration_interface_amendment_sha256"] = amendment_sha
    record["configuration_interface_change"] = (
        "generator metadata formal_use false serialized as string false"
    )
    base.OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
