#!/usr/bin/env python3
from __future__ import annotations

import experiments.run_case14_root_feasibility_cut_30m as runner
from pst_decomp.case14_congestion_protocol import ROOT


runner.PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_root_feasibility_cut_pipeline_smoke_v1_preregistration.json"
)
runner.OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_root_feasibility_cut_pipeline_smoke_v1.json"
)


if __name__ == "__main__":
    raise SystemExit(runner.main())
