#!/usr/bin/env python3
from __future__ import annotations

try:
    from experiments import run_case14_hamming_one_root_conflict_diagnostic_v1 as runner
except ImportError:
    import run_case14_hamming_one_root_conflict_diagnostic_v1 as runner


runner.PREREGISTRATION = (
    runner.ROOT
    / "experiments"
    / "case14_hamming_one_root_conflict_subset_v2_preregistration.json"
)
runner.OUTPUT = (
    runner.ROOT
    / "results"
    / "experiments"
    / "case14_hamming_one_root_conflict_subset_v2.json"
)


if __name__ == "__main__":
    raise SystemExit(runner.main())
