# TPWRS Case-Evidence Matrix

Status date: 2026-07-30. This matrix treats only immutable result artifacts as
evidence. A training screen, isolated root, optional comparator, or physical
oracle is never promoted to end-to-end closure.

## Authoritative case rows

| Row | Network and first stage | What is complete | Independent check | Access | Status |
| --- | --- | --- | --- | --- | --- |
| Theory demo | Meshed ring, one discrete zero-cost PST | DistFlow-to-AC bridge, Kocuk spatial tree, pOBBT, leaf duals, CGLP, strict Luo aggregation, AC audit | Direct ring truth | Small finite domain | COMPLETE |
| Deterministic core | case14, 4 PST x 3 levels, 1 degree | M gap `1.414e-9`, strict Luo, integrated Kocuk-Luo, branching, AC | 81-vector B1 and nonconvex MIQCP agree on `(-1,-1,1,1)` | 19 full oracles; 24 combined touches of 81 | COMPLETE |
| Robust core | case14, 4 PST x 3 levels, 3 scenarios, TV `0.1` | M gap `6.968e-7%`, strict Luo, integrated Kocuk-Luo, 9-node certificate, AC | 81-vector B1 agrees on `(-1,-1,1,1)` and objective | 25 combined touches of 81 | COMPLETE |
| Additional deterministic network | case57, 4 PST x 3 levels | M gap `0.5575%`, strict Luo, integrated Kocuk-Luo, 3-node certificate, AC | No exact B1 identity claim | 3 combined touches of 81 | REQUESTED-EPSILON COMPLETE |
| Additional robust network | case57, 4 PST x 3 levels, 3 scenarios, TV `0.1` | M gap `0.5893%`, strict Luo, integrated Kocuk-Luo, 9-node certificate, AC | B2 interval overlaps; strict B2 row remains partial | 1 combined touch of 81 | REQUESTED-EPSILON COMPLETE |
| Realistic-range deterministic value | case30, 2 PST x 13 positions, 2.5 degrees | `(4,0)` = `(10,0)` degrees, `>5%` original-AC value, strict/integrated/branching/AC/nonenumeration; two-point AC audit identifies loop-flow relief and lower-cost redispatch | Independent benefit ceiling passes; B2 is partial | 39 of 169 | COMPLETE CORE; B2 PARTIAL |
| Realistic-range robust core | case30, 2 PST x 13 positions, 4 scenarios, TV `0.1` | Interval `[6721.1956203,6721.1958160]`, strict Luo, integrated Kocuk-Luo, branching, AC, zero missing leaves | Fresh robust zero-benefit and B2 are not claimed | 38 of 169 | COMPLETE CORE |
| Four-PST realistic-range boundary | case14, 4 PST x 13 positions | Two-scenario AC restoration and strict roots pass; removing the zero-infeasible anchor restores deterministic strict/integrated M, 58 CGLPs, complete leaf duals, and physical AC. A new alternative placement gives a strict 53-cut root, exact zero infeasibility, a physical far tap by rank 4, and 6 physical far taps among 24 AC-blind ranks | Two-scenario M has no incumbent; deterministic M stays at zero with interval `[2407.15,3481.62]` (`30.86%`). The new placement screen is still NO-GO because no physical near comparator exists for its preregistered two-percent value gate. No formal M/B2/finalizer | Two-scenario 236/28561 touches; deterministic 6/28561 touches; new placement screen 24 ranks per placement and at most 26 fixed-tap AC calls per strict root | PARTIAL / NO-GO |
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
| Network-scale breadth | complete rows through 57 buses | No complete 118-bus strict/integrated row |

## Risk ranking and next experiment

1. **Primary risk: network scale.** The 118-bus trajectory now proves that the
   strict/integrated chain executes without Cartesian expansion, but the
   certified interval remains `4.030%` and has no final branching
   certificate. The largest complete row therefore remains 57 buses.
2. **Secondary risk: four PST x 13 positions in one row.** The two factors are
   already separately closed by case14/case57 and case30. The final case14
   causal pair shows that zero infeasibility explains loss of the incumbent,
   while the remaining `30.861%` deterministic interval comes from weak
   cross-tap lower-bound migration. A longer run would not address that
   identified mechanism.
3. **Secondary comparator risk: case30 B2.** B2 is independent corroboration,
   not part of the proposed strict closure. It should remain visibly partial
   rather than drive another engineering detour.

**Current compute decision.** No further heavy case has a positive
solver-backed prior. The remaining candidates fail before the expensive
stage for different reasons: case57 lacks confirmed far-tap AC value,
RTS-24 fails the unchanged strict root, case39 fails original-AC admission,
case14 fails four-PST cross-tap migration, and case118 fails the complete
interaction root or the declared final-gap gate. A new heavy M run is
admissible only after one independently defined case passes both a
firewalled original-AC far-value gate and the unchanged factorized conic-root
gate. No current frozen candidate satisfies that conjunction. The
acceptance-oriented next step is therefore claim/integrity review, not a
longer trajectory or another load interpolation.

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
- `results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-m-strict-budget25-rho25-300s.json`
- `results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-b2-pobbt75-misocp165-ac60-budget300s.json`
- `results/experiments/case118_three_level_scale_gate_v1.json`
- `results/experiments/case118_full13_m_trajectory_gate_v1.json`
- `results/experiments/case118_full13_m_trajectory_benchmark_v1.json`
- `results/experiments/tpwrs_reproducibility_manifest_v1.json`
- `results/experiments/tpwrs_reproducibility_manifest_v2.json`
