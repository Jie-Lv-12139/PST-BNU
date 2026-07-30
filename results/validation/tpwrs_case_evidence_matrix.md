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
| Three-PST realistic-range bridge boundary | case30, 3 independent PSTs x 13 positions, 2.5 degrees | Strict 40-cut root; `10/20` AC-blind ranks are physical multi-active far taps; first rank physical; zero and the `10°` sentinel are physical | Best multi-active far point `(6,-6,0)` has only `3.7095%` conservative value and is `6.0809%` worse than the sentinel, failing the frozen `5%` value/degradation conjunction | 20 factorized ranks and 22 fixed-tap AC calls; no Cartesian product or M | PARTIAL / NO-GO |
| Four-selector realistic-range boundary | case14, 4 PST selectors x 13 positions, cycle-space rank 3 | On a fresh factor-only row, zero is exact infeasible and M selects nonzero `(2,-6,5,1)` with strict Luo, integrated Kocuk-Luo, final spatial certificate, complete leaf frontier, exact AC, and raw-domain nonenumeration | The raw `15°` vector is gauge-equivalent to canonical `(2,-1,0,1)` at `5°`; interval `[2375.62,3259.30]` (`27.11%`) and 613 no-goods reflect both weak transfer and selector symmetry. No B2/finalizer | 657/28561 raw-domain touches (`2.30%`) | PARTIAL / NO-GO |
| Full-rank realistic-range bridge boundary | case14, 3 independent PSTs x 13 positions, 2.5 degrees | Both restoration bases have strict order-one roots and the canonical sentinel is AC physical; a new placement `(0,8,12)` has `8/8` physical base-load root ranks | Both restoration bases have `0/20` physical stressed root ranks. Across five strict roots on the new placement, all 60 stressed AC-blind ranks are exact AC infeasible. All-cycle continuous DC has zero value on 120 registered profiles | No Cartesian product, M, B2, or finalizer opened | PARTIAL / NO-GO |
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
| Representative 13-position physical range | deterministic and robust case30 | Four independent PSTs x 13 positions in one row remains partial |
| Gauge-invariant PST range and independent-device count | cycle-space identifiability audit; full-rank case30 and case57 | case14 three-PST bridge is root/AC disjoint; case30 three-PST bridge has root/AC overlap but misses the frozen material-value conjunction |
| Network-scale breadth | complete rows through 57 buses; strict/integrated execution at 118 buses | No globally closed 118-bus row |

## Risk ranking and compute decision

1. **Primary risk: network scale.** The 118-bus trajectory proves that the
   strict/integrated chain executes without Cartesian expansion, but its
   `4.030%` interval has no final branching certificate. The largest complete
   row remains 57 buses.
2. **Secondary risk: independent device count and realistic tap range in one
   row.** Case57 supplies four full-rank directions at three levels; case30
   supplies complete two-PST 13-position evidence with a gauge-invariant
   `10°` choice. The full-rank case14 three-PST bridge removes selector
   symmetry but fails the preregistered physical/root conjunction. The
   separately frozen case30 three-PST bridge repairs that overlap with
   `10/20` physical multi-active far ranks, but its best such point certifies
   only `3.7095%` value and degrades `6.0809%` from the sentinel. Neither row
   fills this cell.
3. **Secondary comparator risk: case30 B2.** B2 remains an independent
   corroboration attempt with a numeric failure, not part of the proposed
   strict closure.

**Current compute decision.** No further case14 pressure interpolation,
placement sampling, bridge M, B2, or finalizer is authorized. The bridge
campaign has answered the two questions released by the identifiability
audit: gauge removal does not repair the restoration root/AC mismatch, while
a geometrically compatible new placement loses that compatibility under the
known AC-value pressure. Independently, ideal all-cycle DC phase control has
zero economic effect throughout the registered active-congestion family.

No new heavy run has both required priors at present: a material
multi-active far-tap mechanism and a strict factorized root pointing into a
physical basin. The case30 three-PST audit is the closest registered bridge,
but it fails exactly the two predeclared value gates and therefore does not
authorize a formal scenario or M. The publication-positive evidence remains
the complete case30 realistic-range pair and the complete full-rank case57
requested-epsilon rows. The case14, case30 bridge, and case118 failures are
retained as mechanistic boundaries rather than repaired post hoc.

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
- `results/experiments/case30_pst3_13tap_bridge_screen_training_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_strict_bridge_root_v2.json`
- `results/experiments/case14_13tap_fresh_two_scenario_bridge_gate_v1.json`
- `results/experiments/case14_13tap_fresh_two_scenario_m_trajectory_gate_v2.json`
- `results/experiments/case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2.json`
- `results/experiments/case14_13tap_bus3_corridor_alignment_training_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_root_placement_training_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_restoration_formal_gate_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json`
- `results/validation/pst_cycle_identifiability_audit.json`
- `results/experiments/case14_pst3_13tap_bridge_compatibility_training_v1.json`
- `results/experiments/case14_pst3_13tap_bridge_compatibility_training_v2.json`
- `results/experiments/case14_pst3_13tap_base_root_placement_training_v1.json`
- `results/experiments/case14_pst3_13tap_greedy_congestion_dc_training_v1.json`
- `results/experiments/case14_pst3_13tap_root_aligned_ac_training_v1.json`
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
