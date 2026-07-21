# TPWRS Reproducibility Manifest

Status: **PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA**
Evidence freeze commit: `fe1c58d5b941d765f059eb45cf084d3987efc202`
Manifest JSON SHA-256: `319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df`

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
| E11b | ADDITIONAL_NETWORK_EPSILON_GLOBAL_PASS | PARTIAL | PASS | case57 four-PST complete requested-epsilon Kocuk-Luo certificate |
| E11c | ADDITIONAL_NETWORK_COMPARATOR_PASS | PASS_GLOBAL_DISCRETE_AC_COMPARATOR | PASS | case57 independent nonconvex discrete-AC comparator |
| E11d | ADDITIONAL_NETWORK_TRANSFER_ABLATION_PASS | PASS | PASS | case57 matched baseline, Pareto, fractional, and full ablation |
| E11e | SUPPORTING_MATCHED_ABLATION_ROW | PARTIAL | PASS | case57 matched no-transfer baseline row |
| E11f | SUPPORTING_MATCHED_ABLATION_ROW | PARTIAL | PASS | case57 matched native Pareto transfer row |
| E11g | SUPPORTING_MATCHED_ABLATION_ROW | PARTIAL | PASS | case57 matched exact fractional transfer row |
| E11h | ROBUST_THEORY_CLOSURE_PASS_PARTIAL_STRICT_COMPARATOR | PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__PARTIAL_STRICT_B2_AC_STATUS | PASS | case57 three-scenario one-degree M closure and B2 interval aggregate |
| E11i | ROBUST_M_EPSILON_GLOBAL_PASS | PARTIAL | PASS | case57 three-scenario requested-epsilon Kocuk-Luo M source row |
| E11j | ROBUST_B2_INTERVAL_PASS_STRICT_STATUS_PARTIAL | PARTIAL | PASS | case57 independent robust requested-epsilon B2 interval source row |
| E11k | SUPPORTING_PHYSICAL_PRESCREEN | PASS_PHYSICAL_PRESCREEN | PASS | firewalled zero-feasible physical compute-authorization screen |
| E11l | SUPPORTING_PARTIAL_SOLVER_BUDGET_BOUNDARY | PARTIAL | PASS | case57 first-run AC-recovery budget boundary |
| E12 | PHYSICAL_INTERPRETATION_PASS | PASS_PHYSICAL_INTERPRETATION | PASS | zero-versus-selected fixed-tap AC loss and loop-flow interpretation |
| E14a | REALISTIC_RANGE_M_PARTIAL_STRICT_CLOSURE | PARTIAL_FINAL_M_V4 | PASS | two-PST 13-position factorized V4 M evidence |
| E14b | REALISTIC_RANGE_B2_PARTIAL_INFEASIBLE_POLICY | PARTIAL_FINAL_B2_V4 | PASS | firewalled independent 13-position factorized B2 evidence |
| E14c | REALISTIC_RANGE_FINAL_PARTIAL | PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE | PASS | 13-position six-gate final aggregate with multi-tap AC audit |
| E14d | REALISTIC_RANGE_PHYSICAL_BENEFIT_PASS | PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE | PASS | post-M original-AC objective-ceiling benefit certificate |

## Claim Boundary

The technical package is frozen and hash verified. The public repository URL and author, affiliation, and funding metadata remain pending user inputs, so this record does not label the manuscript submission ready.
