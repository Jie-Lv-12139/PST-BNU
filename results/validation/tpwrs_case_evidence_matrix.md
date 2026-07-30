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
| Realistic-range deterministic value | case30, 2 PST x 13 positions, 2.5 degrees | `(4,0)` = `(10,0)` degrees, `>5%` original-AC value, strict/integrated/branching/AC/nonenumeration | Independent B2 is partial | 39 of 169 | COMPLETE CORE; B2 PARTIAL |
| Realistic-range robust core | case30, 2 PST x 13 positions, 4 scenarios, TV `0.1` | Interval `[6721.1956203,6721.1958160]`, strict Luo, integrated Kocuk-Luo, branching, AC, zero missing leaves | Fresh robust zero-benefit and B2 are not claimed | 38 of 169 | COMPLETE CORE |
| Four-PST realistic-range boundary | case14, 4 PST x 13 positions, zero infeasible in one enforced scenario | Original-AC restoration, far-tap physics, early-tap dominance, 1067-anchor factorized structure | Third strict root dual gap is `2.183e-4 > 1e-4` | 1067 anchors below 28561 combinations | PARTIAL / NO-GO |
| Large-network boundary | case118, 4 PST x 13 positions, 1 degree | B2 reaches `0.411%`; M reaches `3.842%` in 300 s | No strict/integrated/final certificate | 1 M tap in the fixed budget | PARTIAL |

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

1. **Primary risk: network scale.** The largest complete strict/integrated row
   has 57 buses. This is the most direct remaining reviewer objection.
2. **Secondary risk: four PST x 13 positions in one row.** The two factors are
   already separately closed by case14/case57 and case30. The failed case14
   strict root is a useful numerical boundary, not the best place for more
   compute.
3. **Secondary comparator risk: case30 B2.** B2 is independent corroboration,
   not part of the proposed strict closure. It should remain visibly partial
   rather than drive another engineering detour.

The next registered gate therefore isolates scale on official case118:
four cycle PSTs, three sparse levels `{-6,0,6}` at one degree per index, zero
direct tap cost, and 81 analytical combinations. The gate runs only 13
factorized order-one root anchors and six preregistered original-AC points.
A formal M row is released only if every root cut satisfies the existing
absolute-or-relative dual criterion, a nonzero AC point improves zero by at
least `0.2%`, and the global root-to-best-AC interval is at most `5%`.
Candidate taps and AC outcomes are training-only and may not enter the formal
master.

## Artifact authority

- `results/validation/theory_mainline_pst_closure.md`
- `results/experiments/pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-certificate-core4-native-current-3600s.json`
- `results/experiments/pglib_case14_pst4_comparators_transfer-multiscenario3-combined-certificate-core4.json`
- `results/experiments/pglib_case14_pst4_pure_transfer_ablation.json`
- `results/experiments/pglib_case14_pst4_physical_interpretation_v1.json`
- `results/experiments/pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json`
- `results/experiments/pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json`
- `results/experiments/case30_13tap_profile_a_final_v1.json`
- `results/experiments/case30_13tap_robust_v4_provenance_replication_m_v1.json`
- `results/experiments/case30_13tap_publication_evidence_final_v1.json`
- `results/experiments/case14_13tap_zero_infeasible_strict_bridge_root_v2.json`
- `results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-m-strict-budget25-rho25-300s.json`
- `results/experiments/pglib_case118_pst4_comparators_scale-pst4-tap13-b2-pobbt75-misocp165-ac60-budget300s.json`
