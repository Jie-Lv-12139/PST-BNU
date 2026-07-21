#!/usr/bin/env python3
from __future__ import annotations

import run_case14_13tap_formal_ac_gate as base
from pst_decomp.case14_13tap_final import ROOT
from pst_decomp.case14_13tap_final_v2 import (
    DEFAULT_V2_GO_GATE,
    build_case14_final_v2_bundle,
)


base.build_case14_final_bundle = build_case14_final_v2_bundle
base.VALIDATION_REGISTRATION = (
    ROOT / "experiments" / "case14_13tap_formal_ac_gate_v2_preregistration.json"
)
base.OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_formal_ac_gate_v2.json"
base.DEFAULT_GO_GATE = DEFAULT_V2_GO_GATE


if __name__ == "__main__":
    raise SystemExit(base.main())
