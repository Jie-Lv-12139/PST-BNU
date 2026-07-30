# TPWRS Case-Evidence Matrix

Status date: 2026-07-31. This matrix treats only immutable result artifacts as
evidence. A training screen, isolated root, optional comparator, or physical
oracle is never promoted to end-to-end closure.

## Authoritative case rows

| Row | Network and first stage | What is complete | Independent check | Access | Status |
| --- | --- | --- | --- | --- | --- |
| Theory demo | Meshed ring, one discrete zero-cost PST | DistFlow-to-AC bridge, Kocuk spatial tree, pOBBT, leaf duals, CGLP, strict Luo aggregation, AC audit | Direct ring truth | Small finite domain | COMPLETE |
| Deterministic core | case14, 4 PST selectors x 3 levels, cycle-space rank 3, 1 degree | M gap `1.414e-9`, strict Luo, integrated Kocuk-Luo, branching, AC | 81-vector B1 and nonconvex MIQCP agree on `(-1,-1,1,1)`; selected vector has no in-domain equivalent | 19 full oracles; 24 combined touches of raw 81-vector domain | COMPLETE |
| Robust core | case14, 4 PST selectors x 3 levels, cycle-space rank 3, 3 scenarios, TV `0.1` | M gap `6.968e-7%`, strict Luo, integrated Kocuk-Luo, 9-node certificate, AC | 81-vector B1 agrees on `(-1,-1,1,1)` and objective; rank deficiency disclosed | 25 combined touches of raw 81-vector domain | COMPLETE |
| Additional deterministic network | case57, 4 PST x 3 levels | M gap `0.5575%`, strict Luo, integrated Kocuk-Luo, 3-node certificate, AC | No exact B1 identity claim | 3 combined touches of 81 | REQUESTED-EPSILON COMPLETE |
| Additional robust network | case57, 4 PST x 3 levels, 3 scenarios, TV `0.1` | M gap `0.5893%`, strict Luo, integrated Kocuk-Luo, 9-node certificate, AC | B2 interval overlaps; strict B2 row remains partial | 1 combined touch of 81 | REQUESTED-EPSILON COMPLETE |
| Realistic-range deterministic value | case30, 2 PST x 13 positions, 2.5 degrees | `(4,0)` = `(10,0)` degrees, `>5%` original-AC value, strict/integrated/branching/AC/nonenumeration; two-point AC audit identifies loop-flow relief and lower-cost redispatch | Independent benefit ceiling passes; B2 is partial | 39 of 169 | COMPLETE CORE; B2 PARTIAL |
| Realistic-range robust core | case30, 2 PST x 13 positions, 4 scenarios, TV `0.1` | Interval `[6721.1956203,6721.1958160]`, strict Luo, integrated Kocuk-Luo, branching, AC, zero missing leaves | Fresh robust zero-benefit and B2 are not claimed | 38 of 169 | COMPLETE CORE |
| Four-selector realistic-range boundary | case14, 4 PST selectors x 13 positions, cycle-space rank 3 | On a fresh factor-only row, zero is exact infeasible and M selects nonzero `(2,-6,5,1)` with strict Luo, integrated Kocuk-Luo, final spatial certificate, complete leaf frontier, exact AC, and raw-domain nonenumeration | The raw `15°` vector is gauge-equivalent to canonical `(2,-1,0,1)` at `5°`; interval `[2375.62,3259.30]` (`27.11%`) and 613 no-goods reflect both weak transfer and selector symmetry. No B2/finalizer | 657/28561 raw-domain touches (`2.30%`) | PARTIAL / NO-GO |
| Large-network boundary | case118, 4 PST x 13 positions, 1 degree | In 1800 s, strict Luo and integrated Kocuk-Luo PASS with 74 CGLPs, 8 dual-backed leaves, zero missing leaves, and physical nonzero AC | Gap is `4.030%`; no final branching certificate or formal closure | 5 full oracles and 10 combined touches of 28561 | PARTIAL / NO-GO |
| Large-network sparse-domain gate | case118, 4 PST x 3 sparse levels at `-6/0/+6` degrees | All 13 factorized root cuts satisfy the existing absolute-or-relative dual rule | No preregistered nonzero AC point improves zero; root-to-best-nonzero AC interval is `5.1475%` | 13 root anchors below 81 combinations; no master call | PARTIAL / NO-GO |

## Claim coverage

| Scientific claim | Primary evidence | Remaining boundary |
| --- | --- | --- |
| Full Kocuk spatial branch-and-bound plus Luo two-stage closure | theory demo; case14 deterministic and robust | Exact-oracle assumptions and declared finite budgets remain explicit |
| Nonzero zero-cost PST decision enters second-stage AC physics | case14, case30, case57 | None for the stated single-period base-topology scope |
| Master is not a Cartesian enumeration oracle | case14, case30, case57 access accounting | Access is empirical, not an asymptotic theorem |
| Cross-tap cut transfer has causal value | matched case14 and case57 ablations | No universal speed-dominance claim |
| Multi-scenario ambiguity aggregation is strict | robust case14, case30, case57 | Scenarios are controlled stresses, not utility forecasts |
| Representative 13-position physical range | deterministic and robust case30 | Four PST x 13 positions in one row remains partial |
| Gauge-invariant PST range and independent-device count | cycle-space identifiability audit; full-rank case30 and case57 | case14 selector counts exceed cycle-space rank; its 13-position raw far coordinates canonicalize below 10 degrees |
| Network-scale breadth | complete rows through 57 buses; strict/integrated execution at 118 buses | No globally closed 118-bus row |

## Risk ranking and next experiment

1. **Primary risk: network scale.** The 118-bus trajectory now proves that the
   strict/integrated chain executes without Cartesian expansion, but the
   certified interval remains `4.030%` and has no final branching
   certificate. The largest complete row therefore remains 57 buses.
2. **Secondary risk: independent device count and 13-position dimension in
   one row.** The positive case57 four-PST rows are full rank and the case30
   `10°` tap is gauge invariant. The case14 restoration placement has four
   selector blocks but cycle-space rank three; its raw `15°` M vector
   canonicalizes to `5°`. Its `27.1127%` interval and 613 pointwise no-goods
   therefore diagnose a mixture of weak cross-tap migration and selector
   symmetry, not a clean full-rank four-PST barrier. A longer unchanged run
   would not separate those mechanisms.
3. **Secondary comparator risk: case30 B2.** B2 is independent corroboration,
   not part of the proposed strict closure. It should remain visibly partial
   rather than drive another engineering detour.

**Current compute decision.** No further rank-deficient case14 four-selector
retry, B2, or finalizer is authorized. The identifiability audit releases one
targeted bridge: full-rank placement `(0,2,9)` with three 13-position PSTs.
Its canonical nonzero tap `(2,-1,1)` is physically equivalent to the audited
restoration incumbent on the training factor. A separately frozen
factor-only gate may test this bridge without treating the screened vector as
a master input. This targets the missing conjunction while removing the
newly identified gauge symmetry.

The first scale-isolation gate on official case118 used four cycle PSTs and
three sparse levels `{-6,0,6}`. All 13 factorized root cuts passed the
existing absolute-or-relative dual rule, with maximum relative gap
`2.436e-7`. The physical gate did not pass: the best preregistered nonzero
AC point was `1.1965%` worse than zero, and the root-to-best-nonzero interval
was `5.1475%`, above the frozen `5%` threshold. The route is frozen without
M, B2, threshold relaxation, or candidate repair.

This negative gate localizes the failure to the sparse physical domain rather
than the 118-bus factorized conic root. Any further scale experiment must be a
separately preregistered route with its own scientific rationale; it may not
reinterpret this gate as a pass.

A separate full 13-position trajectory then exercised the actual V4 M path
for 1800 seconds. It selected the physical nonzero vector
`(-6,-6,6,-6)`, formed 74 CGLP cuts from complete dual frontiers, passed
strict Luo and integrated Kocuk-Luo, and touched only 10 of 28,561 vectors.
Its interval `[94660.6918,98635.6693]` is `4.030%`, below neither the
registered `2.5%` trajectory gate nor the `95000` lower-bound gate. No final
branching certificate was requested in this training run. The full case118
route is therefore frozen `PARTIAL / NO_GO`; a longer formal M is not
released.

## Artifact authority

- `results/validation/theory_mainline_pst_closure.md`
- `results/experiments/pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-certificate-core4-native-current-3600s.json`
- `results/experiments/pglib_case14_pst4_comparators_transfer-multiscenario3-combined-certificate-core4.json`
- `results/experiments/pglib_case14_pst4_pure_transfer_ablation.json`
- `results/experiments/pglib_case14_pst4_physical_interpretation_v1.json`
- `results/experiments/pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json`
- `results/experiments/pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json`
- `results/experiments/case30_13tap_profile_a_final_v1.json`
- `results/experiments/case30_13tap_profile_a_physical_mechanism_v1.json`
- `results/experiments/case30_13tap_robust_v4_provenance_replication_m_v1.json`
- `results/experiments/case30_13tap_publication_evidence_final_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_strict_bridge_root_v2.json`
- `results/experiments/case14_13tap_fresh_two_scenario_bridge_gate_v1.json`
- `results/experiments/case14_13tap_fresh_two_scenario_m_trajectory_gate_v2.json`
- `results/experiments/case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2.json`
- `results/experiments/case14_13tap_bus3_corridor_alignment_training_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_root_placement_training_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_restoration_formal_gate_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json`
- `results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-m-strict-budget25-rho25-300s.json`
- `results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-b2-pobbt75-misocp165-ac60-budget300s.json`
- `results/experiments/case118_three_level_scale_gate_v1.json`
- `results/experiments/case118_full13_m_trajectory_gate_v1.json`
- `results/experiments/case118_full13_m_trajectory_benchmark_v1.json`
- `results/validation/pst_cycle_identifiability_audit.json`
- `results/experiments/tpwrs_reproducibility_manifest_v1.json`
- `results/experiments/tpwrs_reproducibility_manifest_v2.json`
- `results/validation/trans_readiness_audit.md`
- `results/validation/claim_integrity_audit.md`
