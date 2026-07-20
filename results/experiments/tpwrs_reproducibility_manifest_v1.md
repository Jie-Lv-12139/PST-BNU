# TPWRS Reproducibility Manifest

Status: **PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA**
Evidence freeze commit: `c12486b09de1fe12216d9aa892bc751eb506cdbd`
Manifest JSON SHA-256: `edc08f69a206a454dec64ac5b671085f52adb5842873ae2befc44667e8beddfb`

## Environment

- Hardware: MacBook Air (Mac16,12), Apple M4, 10 cores, 24 GiB; experiments use at most 4 cores.
- OS/Python: macOS 26.5.2 / 3.12.7.
- Gurobi/CVXPY/Clarabel/SciPy: 13.0.2 / 1.9.2 / 0.11.1 / 1.18.0.

## Frozen Evidence

| ID | Tier | Status | SHA-256 verified | Role |
|---|---|---|---|---|
| E1 | CORE_EPSILON_GLOBAL_PASS | PASS | PASS | primary deterministic four-PST Kocuk-Luo certificate |
| E2 | CORE_COMPARATOR_PASS | PASS_GLOBAL_DISCRETE_AC_COMPARATOR | PASS | zero-start independent global discrete-AC comparator |
| E3 | MECHANISM_PASS | PASS | PASS | baseline, Pareto, fractional, and full transfer ablation |
| E4a | CORE_EPSILON_GLOBAL_PASS | PASS | PASS | three-scenario nonzero-radius Kocuk-Luo certificate |
| E4b | REPRODUCIBILITY_PASS_N3 | PASS_REPRODUCIBILITY_N3 | PASS | three-run deterministic repeatability aggregate |
| E5 | CORRECTNESS_PASS_ENUMERATIVE | PASS | PASS | case30 two-PST exactness but enumerative boundary |
| E8a | PHYSICAL_POLICY_PASS_LIMITED_SCOPE | PASS | PASS | formal disjoint calibration and held-out policy result |
| E8b | SUPPORTING_RAW_ROWS | PASS | PASS | held-out row-level AC audit checkpoint |
| E8c | SUPPORTING_SPLIT_FIREWALL | HASHED_SUPPORT | PASS | held-out scenario-factor manifest |
| E9 | PARTIAL_BOUNDARY_EVIDENCE | PARTIAL_WIDER_DOMAIN_SCALING | PASS | five-level wider-domain boundary aggregate |
| E10 | BENCHMARK_PASS_PARTIAL_EPSILON_GLOBAL | PASS_PUBLICATION_BENCHMARK_AT_1PCT__PARTIAL_EPSILON_GLOBAL_M_CLOSURE | PASS | five-PST one-percent publication benchmark |
| E11 | PARTIAL_BROADER_CASE_CLOSURE | PARTIAL_BROADER_CASE_CLOSURE | PASS | case14, case30, and case57 positive/negative boundary matrix |
| E12 | PHYSICAL_INTERPRETATION_PASS | PASS_PHYSICAL_INTERPRETATION | PASS | zero-versus-selected fixed-tap AC loss and loop-flow interpretation |

## Claim Boundary

The technical package is frozen and hash verified. The public repository URL and author, affiliation, and funding metadata remain pending user inputs, so this record does not label the manuscript submission ready.
