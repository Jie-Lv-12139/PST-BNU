# IEEE 14-Bus Four-PST Publishable Evidence Synthesis

## Material Passport

- Origin Skill: academic-research-suite/experiment-agent
- Origin Mode: validate
- Origin Date: 2026-08-09
- Verification Status: ANALYZED
- Version Label: case14_publishable_evidence_synthesis_v2

## Verdict

- Overall status: **COMPLETE_CASE14_PUBLISHABLE_EVIDENCE**
- Deliverable completeness: **COMPLETE**
- Metric completeness: **PARTIAL** where listed below
- Scope: one preregistered meshed IEEE 14-bus stress instance; no population-level claim

Both primary comparison groups are real solver runs with consistent independent original-AC checks. The result is paper-usable if the claim remains AC consistency and certificate transparency; it is not evidence of speed or global-gap superiority.

## Frozen physical case

PGLib IEEE 14, PST branches `(0,2,5,9)` all on cycles, four independent 13-position taps `-6,...,6`, 2.5 degrees per position, range -15 to +15 degrees, and zero direct tap cost. The factorized master uses 52 selector binaries. `13^4 = 28,561` is metadata/post-run audit size only and was never supplied as truth to method M.

## Primary comparison table

| Group | Method | Tap | Original AC | AC objective | Lower bound | Gap/OAG | Visits/nodes | Time (s) |
|---|---|---:|---|---:|---:|---:|---|---:|
| A | Strict Kocuk-Luo M | `(2, -6, 5, 1)` | OPTIMAL | 3259.303307 | 2375.618105 | 27.1127% | 651 complete taps | 5424.209957 |
| A | Chowdhury cyclic-envelope MISOCP adaptation | `(3, -1, 0, 1)` | INFEASIBLE | NA | 3213.586038 | 0.000111493% | PARTIAL_NOT_EXPOSED | 23.30435429 |
| B | Strict Kocuk--Luo M (extended fresh run) | `(2, -6, 5, 1)` | OPTIMAL | 3259.303307 | 2377.625546 | 27.0511% | 871 complete taps | 10854.80786 |
| B | Jabr 2025 MISOCP--NLP OA PST structural adaptation | `NA` | NA_NO_OA_INCUMBENT | NA | NA | NA | 20 complete taps | 1509.359883 |
| B | Exact factorized discrete AC-MIQCP (3600 s) | `(2, 4, -5, 1)` | OPTIMAL | 3259.303307 | 2554.246679 | 21.6321% | 217232 nodes / 5 incumbents | 3600.062204 |

The Group A M row is the frozen run paired with the Chowdhury adaptation. The Group B M row is the separately preregistered fresh extended run. Runtime is factual only because formulations and budgets differ.

### Uniform original-AC error metrics

| Group | Method | V max / RMSE (p.u.) | P max / RMSE (MW) | Q max / RMSE (Mvar) | AC residual (MVA) |
|---|---|---:|---:|---:|---:|
| A | Strict Kocuk-Luo M | 2.22e-16 / 1.6e-16 | 1.99e-13 / 7.13e-14 | 7.53e-13 / 1.86e-13 | 2.984e-11 |
| A | Chowdhury cyclic-envelope MISOCP adaptation | NA | NA | NA | NA |
| B | Strict Kocuk--Luo M (extended fresh run) | 2.22e-16 / 1.6e-16 | 1.99e-13 / 7.13e-14 | 7.53e-13 / 1.86e-13 | 2.984e-11 |
| B | Jabr 2025 MISOCP--NLP OA PST structural adaptation | NA | NA | NA | NA |
| B | Exact factorized discrete AC-MIQCP (3600 s) | 4.44e-16 / 1.19e-16 | 2.13e-12 / 4.81e-13 | 5.01e-13 / 1.67e-13 | 2.96e-11 |

Voltage and branch-flow errors compare each stored model state with the independent original-AC state at the same tap. P/Q concatenate both directed branch ends before max/RMSE aggregation. `NA` is never imputed as zero: Chowdhury's selected tap is AC-infeasible and Jabr OA has no feasible incumbent.

## Group A conclusion

The strengthened Chowdhury cyclic-envelope MISOCP reported a 0.0001115% solver gap and 2.29e-9 maximum SOC slack, but its selected tap was infeasible in the independent original-AC problem and had a 4.17-degree recovered cycle residual. Method M returned an independently AC-feasible incumbent with cost 3259.3033072. This is evidence of an AC-consistency advantage on the frozen instance, not a speed or global-gap advantage.

## Group B conclusion

The disclosed Jabr OA PST structural adaptation completed 20 solver-backed master/AC iterations but obtained no AC-feasible subproblem, so its incumbent, OAG, and AC-state errors remain NA. Method M and the 3600-second exact AC-MIQCP both returned independently AC-feasible cost 3259.3033072 and cycle-space-equivalent taps. MIQCP retained the stronger lower bound and smaller open global interval. The defensible M advantage is reliable AC-feasible incumbent production plus its explicit certificate chain, not economy over extended MIQCP.

Hayward 2026 was not transplanted: its three-phase distribution SHT placement, converter physics, multi-period NPV, and investment decisions are not equivalent to zero-cost operational transmission PST taps. The exact factorized AC-MIQCP is the fair operational reference instead.

## Supplemental generalized root-conflict result

Two solver-backed cuts certified and excluded exactly 12 pure selector vectors; the post-run geometry audit checked 28561 vectors and passed. Relative to the matched 600-second no-conflict control, the objective delta was 0, lower-bound delta -0.00935773, gap delta 0.000270409 percentage points, master-iteration delta -1, and unique-tap delta -1.

The certified-subset conflict was solver-backed and its selector coverage was exact, but the matched 600-second comparison did not show a material simultaneous lower-bound and gap improvement. Treat the mechanism as valid feasibility compression, not as a performance advantage.

## Supported claims

- AC-consistency advantage over the two disclosed relaxation/OA transfers on this frozen instance
- independently AC-feasible incumbent production by M and exact AC-MIQCP
- explicit strict/integrated/branching certificate chain for M
- exact selector coverage of the generalized root conflict cuts
- factual objectives, bounds, gaps, residuals, visits/nodes, and runtimes

## Claims not supported

- speed superiority
- global discrete optimality
- global-gap superiority of M over MIQCP
- economic superiority of M over the extended MIQCP
- unique raw-tap optimality where cycle-space equivalence applies
- performance benefit from the root conflict cut
- population-level superiority beyond the frozen case14 stress instance

## Explicit PARTIAL items

- **PARTIAL_NONZERO_INTERVAL — method M global discrete optimality:** 27.0511112% reported interval in the fresh extended run
- **PARTIAL_NONZERO_INTERVAL — extended AC-MIQCP global discrete optimality:** 21.6321269% reported interval after 3600 seconds
- **PARTIAL_AC_INFEASIBLE — Chowdhury selected-tap AC state errors:** no feasible original-AC state exists at the selected tap
- **PARTIAL_NO_OA_INCUMBENT — Jabr OA incumbent, OAG, and AC state errors:** 0 of 20 fixed-tap original-AC subproblems were feasible
- **PARTIAL_STRUCTURAL_ADAPTATION — Jabr source reproduction fidelity:** device and multiplier/solver mappings are not verbatim
- **PARTIAL_NOT_EXPOSED_BY_SOLVER — exact MIQCP distinct complete tap visits:** 217232 nodes and 5 incumbents are reported without relabeling them as tap visits
- **PARTIAL_NO_MATERIAL_IMPROVEMENT — root conflict finite-budget performance advantage:** LB delta -0.0093577 and gap delta +0.0002704 percentage points against the matched 600-second no-conflict control
- **PARTIAL_SINGLE_FROZEN_INSTANCE — population-level generalization:** all primary claims are limited to one preregistered stress scenario

## Overall paper-usable conclusion

Across two preregistered, solver-backed comparison groups on the same meshed IEEE 14-bus four-PST instance, method M consistently produced an independently original-AC-feasible incumbent and retained its explicit certificate chain, whereas the strengthened Chowdhury adaptation selected an AC-infeasible tap and the disclosed Jabr OA transfer found no feasible AC subproblem in 20 iterations. The extended exact AC-MIQCP matched M's AC cost with a cycle-space-equivalent tap and supplied the stronger lower bound. Therefore the publishable advantage is narrow AC consistency and certificate transparency, not speed, economy over MIQCP, or closed global optimality.

## Provenance

- `results/experiments/case14_literature_comparison_v2.json` — SHA-256 `1e2d0747493236fd1c868950669f1fccd6230771fcb01f50ce56345fb93bb974`
- `results/experiments/case14_jabr_extended_comparison_v1.json` — SHA-256 `a4ead3601b87b09bd1064317205130725cebad41f4e8c8c4fa0f7e82a3dcbebc`
- `results/experiments/case14_extended_miqcp_v1.json` — SHA-256 `be808c12e87656e13e58bfffafdb876c2808081b4b67dd7dbb59f0f03c4e1356`
- `results/experiments/case14_root_conflict_10m_formal_v1.json` — SHA-256 `8d0f8a9833171eff56fb25aa20631a993b3e18e4f719fb5ffc217aca3f85a6c0`
- `experiments/case14_root_conflict_10m_formal_v1_preregistration.json` — SHA-256 `6680c7a3d2601de103387c6cbc217d9a8c684724e2d9796ebadfef661dc59825`
- `results/experiments/case14_root_conflict_10m_formal_v1_benchmark_checkpoint.json` — SHA-256 `ed5c96a3dddb5018597100c6f30408d58e53234d1329e816b908fe751dcfed76`
- `results/experiments/case14_root_feasibility_cut_10m_no_root_control_v1.json` — SHA-256 `809d24314b4f6bc3356eadc9b6e1f12b91fdcde987d93e26ef0a5b4c3d4279c1`
- `docs/reviews/2026-08-08-case14-literature-comparison-audit.md` — SHA-256 `8a848d1e6755c3be6c36c02e5c09cdb01e3415400f021dc05f28fcbb6696130c`
- `docs/reviews/2026-08-08-case14-jabr-extended-comparison-audit.md` — SHA-256 `b9824654deedd02454b77e092504231a82b2834bbc817bf875be02b155b9fd22`
- `data/pglib/v23.07/pglib_opf_case14_ieee.m` — SHA-256 `bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106`
- `experiments/case14_13tap_zero_infeasible_restoration_formal_scenario_v1.json` — SHA-256 `43abe411714dea357059443c4633e41baf9f328e6458fd9b09a86261e88c71fd`
- This JSON SHA-256: `6d5853ee77fbd5afa727edb622a71015407b4adac9436980fd329909e53ba836`
- This synthesis did not modify any paper/manuscript file.
