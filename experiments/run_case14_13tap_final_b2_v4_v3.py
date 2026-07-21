#!/usr/bin/env python3
from __future__ import annotations

import run_case14_13tap_final_b2_v4 as base
from pst_decomp.case14_13tap_final import ROOT
from pst_decomp.case14_13tap_final_v3 import build_case14_final_v3_bundle


base.build_case14_final_bundle = build_case14_final_v3_bundle
base.OUTPUT = ROOT / "results" / "experiments" / "case14_13tap_final_b2_v4_v3.json"


if __name__ == "__main__":
    raise SystemExit(base.main())
