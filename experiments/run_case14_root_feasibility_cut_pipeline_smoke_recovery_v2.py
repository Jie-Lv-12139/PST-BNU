#!/usr/bin/env python3
from __future__ import annotations

try:
    from experiments import run_case14_root_feasibility_cut_30m as runner
except ModuleNotFoundError as exc:
    if exc.name != "experiments":
        raise
    import run_case14_root_feasibility_cut_30m as runner

from pst_decomp.case14_congestion_protocol import ROOT


runner.PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_root_feasibility_cut_pipeline_smoke_recovery_v2_preregistration.json"
)
runner.OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_root_feasibility_cut_pipeline_smoke_recovery_v2.json"
)


if __name__ == "__main__":
    raise SystemExit(runner.main())
