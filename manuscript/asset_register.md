# Manuscript Asset Register

## Draft identity

- Working title: **Globally Certified Two-Stage Discrete Phase-Shifting Transformer Optimization with Nonconvex AC Recourse**
- Intended venue: **IEEE Transactions on Power Systems**
- Manuscript status: **REVISION 2 -- 13-POSITION PHYSICAL BENEFIT CERTIFIED; STRICT METHOD CLOSURE PARTIAL; FINAL INTEGRITY AND RELEASE WORK PENDING**
- Language and format: English, IEEE journal LaTeX, numbered IEEE references
- Physical convention: every PST tap has exactly zero first-stage cost
- Only physical specialization relative to the mathematical mainline: the PST tap is a first-stage one-hot decision and its exact tap-dependent admittance enters every second-stage AC recourse model
- Author names, affiliations, funding, and public artifact URL remain placeholders; solver versions, processor model, tolerances, seeds, and evidence hashes are frozen

## Defensible central claim

To the best of our present literature review, this work is the first solver-backed two-stage decomposition that constructs globally valid first-stage cuts for discrete PST controls from spatial SOCP partitions of the original nonconvex AC recourse, while preserving a valid anytime lower bound for a covering partial tree and an epsilon-global certificate after exact refinement.

This is deliberately narrower than the following claims, which the manuscript must **not** make:

- first globally optimal ACOPF with discrete decisions;
- first global algorithm for nonconvex two-stage optimization;
- first PST optimization model;
- first use of OBBT, SOCP, spatial branching, or Benders decomposition in power systems;
- large-scale computational superiority over enumeration.

The nearest prior art that must be confronted directly is Aigner et al. and
Jabr (globally solved discrete ACOPF), McNamara et al. (homotopy for discrete
ACOPF controls including adjustable transformers), Kocuk et al. (spatial SOCP
branch-and-cut for ACOPF), Luo and Mehrotra (finite two-stage conic disjunctive
decomposition), Tu et al. (two-stage ACOPF network decomposition), MUSE-BB
(global nonconvex two-stage branch-and-bound), and Yin--Charitopoulos (global
robust ACOPF by robust spatial branch-and-bound).

## Theory-to-code map

| Theoretical asset | Mathematical role | Primary implementation | Verification surface |
|---|---|---|---|
| PST DistFlow note | Correct phase-shift sign convention and zero-shift specialization | `src/pst_decomp/matpower_network.py`, `src/pst_decomp/matpower_perspective.py` | `tests/test_pst_tap_bridge.py`, `tests/test_matpower_conventions.py`, `tests/test_ac_pf_tap.py` |
| Kocuk edge minor | `c_ij^2+s_ij^2=w_i w_j` and SOCP outer approximation | `src/pst_decomp/matpower_kocuk.py`, `src/pst_decomp/edge_soc.py` | `tests/test_matpower_kocuk_node.py`, `tests/test_edge_soc_cut_validity.py` |
| Kocuk cycle consistency | Type-2/3 minors, angle envelopes, McCormick and SDP cycle cuts | `src/pst_decomp/matpower_cycle.py`, `src/pst_decomp/matpower_kocuk.py` | `tests/test_ring_cycle_topology.py`, `tests/test_at_envelope_analytic.py` |
| Kocuk spatial B&B | Solver-backed node lower bounds, AC feasible upper bounds, `c/s` branching | `src/pst_decomp/matpower_spatial_bnb.py` | `tests/test_ring_solver_backed_spatial_bnb.py`, `tests/test_matpower_luo_decomposition.py` |
| Covering leaf certificate | Terminal and bound-pruned leaves cover the original root box | `src/pst_decomp/spatial_tree.py`, `src/pst_decomp/matpower_spatial_bnb.py` | `tests/test_spatial_tree.py`, certificate artifacts |
| Selector-parametric OBBT | Affine-in-selector variable bounds from conic duals | `src/pst_decomp/parametric_obbt.py`, `src/pst_decomp/matpower_obbt.py` | `tests/test_parametric_obbt_global_validity.py` |
| Exact PST selector bridge | Product of one-hot blocks without Cartesian tap materialization | `src/pst_decomp/matpower_network.py`, `src/pst_decomp/matpower_perspective.py` | `tests/test_matpower_factorized_selector.py`, `tests/test_matpower_factorized_perspective.py` |
| Independent direct discrete-AC comparator | Exact binary-voltage disaggregation with solver-backed nonconvex MIQCP lower bound | `src/pst_decomp/matpower_discrete_acopf.py`, `experiments/run_discrete_acopf_comparator.py` | `tests/test_matpower_discrete_acopf.py`, comparator artifacts |
| Leaf dual rows | Affine recourse lower bounds valid over the selector product simplex | `src/pst_decomp/matpower_leaf_parametric.py` | `tests/test_matpower_leaf_parametric.py` |
| Luo scenario CGLP | Convexification of the covering leaf epigraph disjunction | `src/pst_decomp/matpower_cglp.py`, `src/pst_decomp/matpower_leaf_parametric.py` | `tests/test_matpower_factorized_cglp.py` |
| Worst-distribution aggregation | Scenario cuts aggregated using the exact ambiguity oracle | `src/pst_decomp/total_variation.py`, `src/pst_decomp/matpower_luo.py` | `tests/test_luo_mehrotra_decomposition.py`, `tests/test_matpower_multiscenario_direct.py` |
| Strict outer loop | Master, scenario AC/SOCP recourse, cuts, lower/upper bounds, termination | `src/pst_decomp/matpower_luo_master.py`, `src/pst_decomp/matpower_luo.py` | `tests/test_matpower_luo_decomposition.py`, formal certificates |
| Inherited partition transfer | Re-solve the same selector-affine leaf SOCPs at current/core/fractional references | `src/pst_decomp/matpower_luo.py`, `src/pst_decomp/matpower_cut_transfer.py` | `tests/test_matpower_cut_transfer.py`, `tests/test_case14_pure_transfer_ablation.py` |
| Fixed-tap physical interpretation | Reconstruct branch flows, active losses, loading, and generation balance from original-AC solutions | `src/pst_decomp/matpower_physical_interpretation.py`, `experiments/run_case14_physical_interpretation.py` | `tests/test_matpower_physical_interpretation.py`, `tests/test_case14_physical_interpretation_artifact.py` |
| Reproducibility freeze | Hash-check environment, solver boundary, inputs, configurations, and paper evidence | `experiments/build_tpwrs_reproducibility_manifest.py` | `tests/test_tpwrs_reproducibility_manifest.py` |
| Evidence integrity | PASS/PARTIAL semantics and prevention of claim inflation | `src/pst_decomp/claim_integrity.py`, `src/pst_decomp/readiness_registry.py` | `tests/test_claim_integrity.py`, `tests/test_readiness.py` |

## Evidence hierarchy

### E1 -- Primary formal certificate: PASS

Artifact:

`results/experiments/pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-certificate-core4-native-current-3600s.json`

- PGLib v23.07 `pglib_opf_case14_ieee`, meshed network.
- Four PSTs on cycle branches; each domain is `{-1,0,1}` with one-degree steps and zero tap cost.
- Independent B1 comparator: all 81 tap vectors.
- Proposed active path: no Cartesian tap materialization and no access to exhaustive truth.
- Selected and comparator tap: `(-1,-1,1,1)`; therefore the optimum is nonzero.
- Lower bound: 2176.1394268999375.
- AC feasible upper bound: 2176.1394299767303.
- Independent comparator objective: 2176.139429978297.
- Relative certified gap: 1.4138767002362127e-9.
- Full nonconvex recourse oracles: 19/81 = 23.4568%.
- Full-oracle plus reference touches: 24/81 = 29.6296%.
- Final spatial certificate: PASS, three nodes.
- Strict Luo status: PASS; integrated Kocuk--Luo status: PASS.
- Selected-tap AC status: PASS; maximum balance residual `6.762629915e-11`; maximum limit violation zero.
- Parameterized OBBT cuts: 1072; reported failures zero.
- Fractional reanchors: order 3, 175 references.
- Wall time: 230.672 s with native reused ordinary OBBT.
- Independent B1 wall time: 1579.806 s. This is a positive within-instance time result, not a broad scaling claim.
- Artifact SHA-256: `65f3d0ddce308278b3d4c3fafe2202f0d2b3a01601b1ecfe41c1751aa41d1663`.

### E2 -- Zero-start direct global discrete-AC comparison: PASS

Primary artifact:

`results/experiments/pglib_case14_pst4_direct_discrete_acopf_comparator_zero_start_v1.json`

- The comparator uses exactly the primary deterministic case14 AC equations,
  four PST branches, three levels, and zero tap cost.
- It has 12 local selector binaries and does not materialize the 81 complete
  tap vectors.
- Its only primal initialization is the zero tap `(0,0,0,0)`, objective
  `2178.080428260`; the M/B1 optimum is not supplied as a warm start.
- Gurobi 13.0.2 terminates `OPTIMAL` at `(-1,-1,1,1)`, objective
  `2176.139429978306`, lower bound `2176.137467688724`, and relative gap
  `9.0173e-7` after 470,182 nodes.
- Direct runtime is `275.748 s`; total process wall including the zero-tap
  initialization is `283.746 s` on four Apple M4 cores.
- The objective agrees with M/B1 within `1e-11`; maximum AC balance residual is
  `7.0225e-13` MVA and maximum limit violation is zero.
- The tracked worktree is clean at commit `5179a5c`; all declared global,
  physical, nonzero-tap, zero-cost, and no-Cartesian-materialization checks pass.
- Artifact SHA-256:
  `f76fb3738433991b0853609c1bb28244241007dc5edce639c6ba226f58c0d7cb`.

This is a direct global MINLP/MIQCP solver comparison, not an implementation of
the Aigner algorithm and not a source of cuts for the proposed method. Its
scope is the mutually supported deterministic model, not the robust extensive
form.

### E3 -- Transfer ablation: PASS

Artifact:

`results/experiments/pglib_case14_pst4_pure_transfer_ablation.md`

| Variant | Full oracles | Combined touches | Relative gap | Status |
|---|---:|---:|---:|---|
| Baseline | 24 | 24 | 1.0267e-2 | PARTIAL / iteration limit |
| Pareto | 24 | 30 | 7.0384e-3 | PARTIAL / iteration limit |
| Fractional reanchor | 19 | 24 | 1.4139e-9 | PASS |
| Full | 19 | 24 | 1.4139e-9 | PASS |

The order-three fractional family lifts 57/57 unvisited tap vectors, with median lift 12.413935. The native current/core Pareto family lifts 3/57 standalone points and has no measurable marginal effect after fractional reanchoring. Therefore the paper credits inherited-partition fractional reanchoring, not Pareto selection, for closure.

### E4 -- Nonzero-radius three-scenario certificate and repeatability: PASS

Artifacts:

- `results/experiments/pglib_case14_pst4_comparators_transfer-multiscenario3-combined-certificate-core4.json`
- `results/experiments/frozen_case14_multiscenario3_repeatability_v1.json`

- Three load multipliers `(0.98,1.00,1.02)`, nominal probabilities `(0.25,0.50,0.25)`, and full-L1 total-variation radius `0.1`.
- B1 and M both select the nonzero zero-cost tap `(-1,-1,1,1)`.
- M LB/UB: 2180.813739151421 / 2180.8137543469065; relative gap 6.967805238977469e-9.
- Full nonconvex recourse taps: 19/81; full-oracle plus pure-reference taps: 25/81 = 30.86%.
- Strict Luo, integrated Kocuk--Luo, nine-node final spatial certificate, and all-scenario AC physics: PASS.
- Three M repetitions produce identical tap, bounds, iteration/oracle counts, and certificate statuses. Wall times are 385.587, 362.283, and 344.299 s; CV is 5.69%.
- Combined artifact SHA-256: `b352e178f64c080decfcfa2ef5984d53a966a5232ce205948bcb5c8cdb15a8f9`.

The historical 30% value is a descriptive scale target, not a mathematical correctness condition. The one-tap excess is reported rather than used to relabel this complete certificate as a failure.

### E5 -- Deterministic correctness transfer: PASS, but enumerative behavior

Artifact:

`results/experiments/pglib_case30_pst2_comparators_complete-recourse-2f0d43b-b1-m-core2-1200s.json`

- PGLib case30, two cycle PSTs, three levels each, zero tap cost.
- Both B1 and the proposed method select `(1,-1)` with objective 8013.7066670914.
- Proposed LB/UB: 8013.7056989570 / 8013.7066670914; relative gap 1.2081e-7.
- Strict Luo and integrated Kocuk--Luo: PASS.
- The method visits 9/9 tap vectors. This supports correctness, not scalability or nonenumerative behavior.

### E6 -- Four-scenario diagnostic: not publication evidence

Artifact:

`results/experiments/pglib_case5_pst2_dro_saa_leaf_diagnostic-complete-recourse-693db10-s1701.json`

- Explicit scope: `DIAGNOSTIC_REPRODUCTION_NOT_PUBLICATION_EVIDENCE`.
- Four scenarios, two PSTs, selected tap `(-1,1)`.
- LB/UB: 13643.0993220912 / 13643.0993658861; relative gap 3.2100e-9.
- Strict Luo and integrated Kocuk--Luo: PASS.
- Total-variation radius is zero, so this verifies finite-scenario aggregation but is not substantive DRO evidence.

### E7 -- Twelve-scenario TV stress pilot: PARTIAL

Artifact:

`results/experiments/pglib_case30_pst2_congestion_stress_distribution_m_training-n12-s2026080111-rho0p2-main7400-certreserve800-solver-recovery.json`

- Twelve scenarios and full-L1 total-variation radius 0.2.
- Best incumbent `(1,0)`; LB/UB 7879.6659261441 / 7879.6725695903; relative gap 8.4311e-7.
- Strict Luo: PASS; integrated Kocuk--Luo: PARTIAL; final branching certificate: PARTIAL.
- Publication status is explicitly `PARTIAL_NOT_FORMAL_G4`.
- It may be mentioned only as a preliminary stress pilot and cannot support a global or scalability claim.

### E8 -- Held-out physical policy value: PASS in limited scope

Artifact:

`results/experiments/pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111.json`

- Solver-backed eight-scenario training closes at `(1,-1)` for `rho=0` and `(1,0)` for `rho=0.2`.
- Formal CALIBRATION uses 20 independent batches by 20 scenarios; held-out TEST uses 36 disjoint batches by 20 scenarios.
- On held-out TEST, the `rho=0.2` policy reduces paired conditional CVaR95 by 0.0850167 on average relative to SAA; the two-sided 95% interval is `[-0.0884271,-0.0816062]`.
- Mean cost increases by 0.0277852, or 3.5275e-6 of the baseline mean.
- All physical AC incumbent rows pass balance and limit checks; split disjointness and the preregistered decision rule pass.
- Exact scope: `FORMAL_DISJOINT_CALIBRATION_AND_HELD_OUT_TEST_PHYSICAL_AC_INCUMBENTS_NOT_GLOBAL_NONCONVEX_AC_COST_CERTIFICATES`.

This supports a narrowly stated operating-policy value claim. It does not certify globally optimal out-of-sample AC costs and is kept separate from the Kocuk--Luo training certificate.

### E9 -- Wider-domain boundary validation: PARTIAL

Artifact:

`results/experiments/frozen_case14_wider_tap_validation_v1.json`

- `3 PST x 5 taps`: internal M closure PASS at `(-2,-2,1)`, but 80/125 full taps and 85/125 combined taps are near-enumerative; B1 is not run.
- `4 PST x 5 taps`: nonzero incumbent `(-2,-2,1,1)` with only 52/625 full taps and 58/625 combined taps, but LB/UB 2154.637642261 / 2175.994869326 leave a 0.9815% gap; integrated and final certificates remain PARTIAL/not run.
- Neither row supports a completed wider-domain scale claim. No exhaustive B1 audit or unchanged long retry is authorized.

### E10 -- Five-PST one-percent extension benchmark: PASS in declared scope

Artifacts:

- `results/experiments/frozen_case14_pst5_one_percent_validation_v1.json`
- `results/experiments/pglib_case14_pst5_comparators_validation-case14-pst5-tap3-unit-m-preflight900s-core4.json`
- `results/experiments/pglib_case14_pst5_direct_discrete_acopf_comparator_zero_start_v1.json`

- Five zero-cost PSTs occupy case14 cycle branches `(1,2,0,3,4)`, with
  `{-1,0,1}^5` and 243 complete tap vectors.
- M selects `(-1,-1,1,1,1)` with LB/AC-feasible UB
  `2166.589282701 / 2175.825164252`, gap `0.424477%`, maximum AC balance
  residual `6.7626e-11` MVA, and zero limit violation.
- M evaluates 84/243 full taps (`34.57%`) and reaches 90/243 (`37.04%`) after
  six references. The historical 30% target is exceeded transparently rather
  than treated as a mathematical failure.
- Strict Luo is `PASS`; one leaf-parametric time limit leaves one missing dual,
  integrated Kocuk--Luo `PARTIAL`, and no final M spatial certificate. Hence
  the row is not epsilon-global M closure.
- A post-M direct MIQCP begins at all-zero tap, uses 15 binaries without
  Cartesian materialization, and independently selects the same tap. Its
  LB/objective are `2175.607601994 / 2175.825164253`, global gap `9.9991e-5`,
  direct runtime `521.199 s`, and process wall `524.397 s`.
- M and direct objectives differ by `1.573e-9`; both physical audits pass.
- Consolidated status is
  `PASS_PUBLICATION_BENCHMARK_AT_1PCT__PARTIAL_EPSILON_GLOBAL_M_CLOSURE`.
- Consolidated-source SHA-256 values are `fdb8ea18...bdc44` for M and
  `e1dae0c9...c660d` for the direct comparator.

The one-percent tier is for breadth evidence only. It does not weaken the
strict primary certificate or permit this row to be called a complete Kocuk--
Luo closure.

### E11 -- Broader-case validation matrix: PARTIAL boundary evidence

Artifact:

`results/experiments/frozen_solver_case_validation_matrix_v1.json`

- The matrix retains the positive case14 core rows together with bounded
  negative case30/case57 scale preflights.
- Case30 four-PST reaches a nonzero AC-feasible incumbent but leaves a
  `10.0298%` gap; case57 completes only one full oracle and leaves a `0.5789%`
  gap under its fixed budget.
- These rows delimit the supported scale claim and are not averaged away or
  promoted into broad-network superiority.

### E11b -- Case57 requested-epsilon Kocuk-Luo certificate: PASS

Artifacts:

- `results/experiments/pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json`
- `results/experiments/pglib_case57_pst4_direct_discrete_acopf_comparator_b3start_gap0p5_v1.json`

- PGLib v23.07 case57 has 57 buses, 80 branches, cycle rank 24, and four
  zero-cost one-degree PSTs on cycle branches `(7,6,10,8)`.
- The standard three-level domain has 12 factorized selector binaries and 81
  complete tap vectors; M does not materialize their Cartesian product.
- At declared `epsilon=0.01`, M selects nonzero `(0,1,1,1)` with LB/AC UB
  `37390.913560126 / 37600.524112907`, gap `0.557467%`, and wall
  `845.919 s`.
- Strict Luo, integrated Kocuk--Luo, the final three-node spatial branching
  certificate, complete dual-leaf coverage, and original-AC physics all pass.
  Maximum balance residual is `5.5650e-11` MVA and limit violation is zero.
- M evaluates two distinct full-oracle taps. One additional integer reference
  gives `3/81 = 3.7037%` combined access.
- The independent nonconvex MIQCP starts from the prior B3 candidate rather
  than the M output and selects `(-1,0,0,0)`. Its LB/UB are
  `37395.996618253 / 37582.439984830`, gap `0.496092%`, wall `226.127 s`,
  physical residual `5.5596e-11` MVA, and zero violation.
- The two certified intervals overlap and their feasible objectives differ by
  `0.04812%`, but the taps differ. The permitted claim is complete
  requested-epsilon M objective closure on an additional network, not exact
  tap identity, uniqueness, or broad scaling superiority.
- M/direct JSON SHA-256 values are
  `87a68a69c131f1bb550f90531b6c7302967f5be97971e86f7b939db02b80d2e2`
  and `b243d3a547fbd369f40db771de4b8f6a0538bfde95b5bb5081c3b0f923b8bc1e`.

### E11d -- Case57 matched pure-transfer ablation: PASS

Artifacts:

- `results/experiments/pglib_case57_pst4_pure_transfer_ablation_v1.json`
- `results/experiments/pglib_case57_pst4_pure_transfer_ablation_v1.md`
- the three matched baseline/Pareto/fractional source JSON/Markdown pairs
  referenced and hash-checked by the aggregate.

- All four rows retain the case57 data, placement, four cycle PSTs, three-level
  zero-cost domain, declared `epsilon=0.01`, spatial limits, four-core Gurobi
  OBBT, and Clarabel dual path. Only the pure transfer family changes.
- Baseline/Pareto/fractional/full all select `(0,1,1,1)`, return LB/AC UB
  `37390.913560126 / 37600.524112907`, and pass strict Luo, integrated
  Kocuk-Luo, final spatial branching, and original-AC checks.
- Full-oracle counts are `3/2/3/2`; combined distinct touches are `3/3/3/3`;
  walls are `914.071/837.109/1015.458/845.919 s`.
- Pareto and full reduce complete AC/Kocuk oracle calls by `33.333%`, but do
  not reduce total touches. Case57 credits the native current/core Pareto
  family; fractional-only does not improve on baseline.
- This complements case14, where fractional-only closes in 19 full oracles and
  Pareto remains open after 24. The two pure cut families have
  network-dependent value; no hybrid or universal-dominance claim is made.
- Aggregate JSON/Markdown SHA-256 values are
  `511892c0ca1bd90fd92d5c0bf27651d873cc7227e08339e88e68f4d95fc58032`
  and `71ca821ad00dea41c6eabba736af4453b222d79317839254bafbc79f7d975d5a`.
- Matched baseline/Pareto/fractional JSON SHA-256 values are
  `ed2a96103a8a73de147acb2d25d63c190724d71bbc03c2e3f9ae069074bb5f32`,
  `1bb64cdddc81e9e8c669eeb98cee0579a2bc19000595555582188c56999bd180`,
  and `a83f6c13e18f8edd88051b81e225639d6103f81274ab5f54863919b2441195b3`.

### E11h -- Case57 three-scenario one-degree theory closure: M PASS; strict B2 PARTIAL

Artifacts:

- `results/experiments/pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json`
- `results/experiments/pglib_case57_pst4_comparators_case57-multiscenario3-rho0p1-eps1pct-full-ac300-cert7200s-core4-recovery-v1.json`
- `results/experiments/pglib_case57_pst4_comparators_case57-multiscenario3-rho0p1-b2-oa-gap1pct-pobbt1800-misocp1800-ac300-core4-v1.json`
- the preregistered physical screen and first 60-second-AC `PARTIAL` M boundary
  referenced and hash-checked by the aggregate.

- The four zero-cost PSTs remain on case57 cycle branches `(7,6,10,8)` with
  one-degree domain `{-1,0,1}^4`. Three recourse scenarios use load multipliers
  `(0.98,1.00,1.02)`, nominal probabilities `(0.25,0.50,0.25)`, and full-L1
  TV radius `0.1`.
- M selects `(0,1,1,-1)` and closes LB/AC robust UB
  `37460.154498136 / 37682.229531378`, gap `0.589336%`. Strict Luo,
  integrated Kocuk--Luo, all three original-AC checks, and the final nine-node
  certificate with three branching oracles pass. Missing leaves and leaf
  failures are zero; full and combined access are both `1/81`.
- Independent factorized B2 selects `(0,-1,-1,1)` and returns LB/physical UB
  `37617.225759567 / 37678.118897885`, gap `0.161614%`, AC residual
  `5.5735e-11`, and zero violation. Its interval overlaps M and its feasible
  objective differs by `0.01091%`; the taps differ.
- B2 remains `PARTIAL` because not every scenario recovery has the exact
  solver status required by the strict comparator gate. There is no B1 truth,
  exact-tap, uniqueness, or strict-B2 claim.
- Aggregate status is
  `PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__PARTIAL_STRICT_B2_AC_STATUS`.
  Aggregate/M/B2 JSON SHA-256 values are
  `38a256b25c0bd647a30ff799b8b2d3cec8ee6c6d30c76630b36dd3720ea4bee9`,
  `8008cd6dfa055d627f7f2dd63eded841ec47ebb9a6d65ac3f3dd2403378e98f9`,
  and `269981f0c76f039568cf28055a504947b2a365b309a951fa82293ec8e2216b93`.
- Claim scope is `ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY`. These rows are not
  representative far-tap physical evidence. E14 executes the separate
  13-position, `2.5`-degree-per-step, `+/-15`-degree protocol and verifies
  far-tap feasibility, nonenumerative access, and an independent original-AC
  benefit over zero tap, but its strict Luo and integrated Kocuk--Luo gates
  remain open.

### E12 -- Primary-case physical interpretation: PASS

Artifacts:

- `results/experiments/pglib_case14_pst4_physical_interpretation_v1.json`
- `results/experiments/pglib_case14_pst4_physical_interpretation_v1.md`

- Independent fixed-tap AC solves reproduce zero and selected objectives
  `2178.080428260 / 2176.139429978`.
- The selected zero-cost tap reduces total branch active loss from
  `15.977136995` to `15.732090879 MW`, a `0.245046117 MW` or `1.5337%`
  reduction.
- PST-branch flow changes show loop-flow transfer from branches 1--2 and 2--4
  toward 1--5 and 2--3. Maximum loading rises from `64.8076%` to `73.0514%`
  but remains feasible, so the benefit is loss reduction rather than peak-load
  relief.
- Original-AC residuals, limits, cycle placement, zero-cost nonzero tap, and
  the generation-loss identity all pass.
- JSON SHA-256:
  `6e9538cfb20f4126d9af6a2adb5723dccb0673299f88f1194a391f28e922f95b`.

### E13 -- Technical reproducibility package: PASS; release metadata PARTIAL

Artifacts:

- `results/experiments/tpwrs_reproducibility_manifest_v1.json`
- `results/experiments/tpwrs_reproducibility_manifest_v1.md`

- Status is
  `PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__PARTIAL_PUBLIC_RELEASE_METADATA`.
- The manifest freezes commit `fe1c58d5b941d765f059eb45cf084d3987efc202`,
  Apple M4 hardware with a four-core experiment budget, macOS 26.5.2,
  Python 3.12.7, Gurobi 13.0.2, CVXPY 1.9.2, Clarabel 0.11.1, and SciPy
  1.18.0.
- It verifies exact package pins, solver ownership boundaries, seeds,
  tolerances, ten source/protocol inputs, and 28 frozen evidence files,
  including the deterministic and robust case57 records plus the split-scope
  13-position M/B2/final/benefit package and release erratum.
- JSON/Markdown SHA-256 values are
  `319605bb487684abcb6f13152057341048bd8039f4e7389098ab82fe1ff708df`
  and `cd353979926ea1daaed25e916a0594a1ebaef5fce381a6e048d382fa26607457`.
- Public repository URL and author/affiliation/funding metadata remain user
  inputs and therefore keep the release layer partial.

### E14 -- Preregistered 13-position physical extension: benefit PASS; strict method certificate PARTIAL

Artifacts:

- `docs/superpowers/specs/2026-07-21-pst-13tap-final-v4-preregistration.md`
- `experiments/pst_13tap_physical_final_v4_preregistration.json`
- `results/experiments/pst_13tap_physical_final_m_v4.json`
- `results/experiments/pst_13tap_physical_final_m_v4.md`
- `results/experiments/pst_13tap_physical_final_b2_v4.json`
- `results/experiments/pst_13tap_physical_final_b2_v4.md`
- `results/experiments/pst_13tap_physical_final_v4.json`
- `results/experiments/pst_13tap_physical_final_v4.md`
- `experiments/case30_13tap_benefit_certificate_preregistration.json`
- `experiments/run_case30_13tap_benefit_certificate.py`
- `results/experiments/case30_13tap_original_ac_benefit_certificate_v1.json`
- `results/experiments/case30_13tap_original_ac_benefit_certificate_v1.md`

- PGLib case30 uses two zero-cost PSTs on cycle branches `(0,17)`. Each domain
  is `{-6,...,6}`, with `2.5` degrees per index and physical range `+/-15`
  degrees. Four total-load-preserving congestion scenarios have equal nominal
  probability and full-L1 total-variation radius `0.1`.
- The factorized first stage has 26 one-hot binaries and does not materialize
  the 169 complete tap vectors.
- M selects `(4,0)`, corresponding to `(10,0)` degrees, with reported
  LB/AC-feasible UB `6721.195620286526 / 6721.195815958056`. The relative
  interval width is `2.9113e-8`, or `2.9113e-6%`.
- M evaluates 33 complete vectors and reaches 38/169 combined vectors after
  references (`22.4852%`). The final spatial branching check passes with 12
  scenario nodes. Maximum AC balance residual is `3.2744e-11` and maximum
  engineering-limit violation is zero.
- Independent zero-tap and selected-tap AC-feasible robust objectives are
  `8215.306207099242 / 6721.195815958052`, an incumbent reduction of
  `18.1869%`. The generic final AC gap audit alone cannot certify that
  difference because its zero-tap lower bound stops at `6039.371736042709`.
- A separately preregistered post-M original-AC certificate fixes zero tap and
  proves all four scenario feasible sets empty below the common ceiling
  `6821.195815958052 = U_(4,0)^AC + 100`. Therefore every admissible robust
  zero-tap value exceeds the feasible selected value by strictly more than
  `100`. This is more than `511060.55` times the frozen M width
  `0.000195671530491`; status
  `PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE` certifies the physical-
  benefit subclaim independently.
- The M status remains `PARTIAL_FINAL_M_V4`: strict Luo and integrated
  Kocuk--Luo are `PARTIAL`. The run records two partition-reference failures,
  three reference-selection failures, and bounded leaf-refinement time limits.
- All four selected-tap AC scenarios are physically feasible, but the
  independent global AC audit closes below 1% in only one scenario and leaves
  a `32.8636%` selected-tap robust aggregate gap. This is a missing independent globality
  proof, not an AC-feasibility failure.
- Firewalled factorized B2 selects `(4,-5)`, corresponding to `(10,-12.5)`
  degrees. Every selected-tap original-AC recovery is infeasible, so B2 is a
  negative lower-model diagnostic and not a corroborating physical comparator.
- Final aggregate status is
  `PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE`. Exact permitted claim scope:
  realistic tap range, physically feasible far nonzero tap, independently
  certified zero-cost benefit over zero tap, and nonenumerative factorized
  access. The artifact must not be described as complete 13-position
  Kocuk--Luo closure, B2 corroboration, or complete fixed-tap objective
  intervals.
- SHA-256 values for preregistration/M/B2/final aggregate JSON are
  `63bbe1790725bb0404ba2635ec21e1c6fdecb51b484e8d3dc09ae153f4a09962`,
  `0bac567ad58f3ed8cdf8d99128086bcbd8b03cf2ff638abefb186e04774eb673`,
  `03c7b3e654feb0d26ecc335caffd9073abb25764ba6c059dec4bccd345d3669c`,
  and `f7c1a6b7fb6c4a45828d258f501f3864eff0fe6362661e183491606d425fc3ae`.
- SHA-256 values for the benefit-certificate preregistration, runner, and JSON
  result are
  `7981ae08ff290afd1fd445e9626bfe74f1b345f864b3b524f54fd000338090a7`,
  `d5f408598d30e7746e4e2a2e589e5ca304bf7ed2171930259c166061fcac7e12`,
  and `48115badf5f8c6ab763b9a13f8691ecf2bc77de33e2c026c6a803120e46359e0`.
- Reproducibility erratum: the preregistered finalizer sends the joint
  zero/M/B2 tap audit as `audit_kind="BASELINE"`, while the audit API reserves
  `BASELINE` for exactly one tap. The final aggregate above was produced by
  rerunning that call with the semantically correct `audit_kind="TRUTH"`.
  The original source remains immutable at hash `f81ec413...40038`; the
  separately hash-sealed erratum entry point differs only in the output path
  and that audit-kind literal. The refreshed reproducibility manifest verifies
  both sources, the erratum record, and all E14 evidence.

### E15 -- Current paired case30 realistic-range evidence: core PASS; B2 PARTIAL

- Authoritative aggregate:
  `results/experiments/case30_13tap_publication_evidence_final_v1.json`.
- Deterministic profile A selects `(4,0)`, or `(10,0)` degrees, with interval
  `[6726.8434870,6727.2211164]`, `0.00561%` gap, and more than five-percent
  original-AC value over zero. The benefit is 937.6 times the certified M
  width.
- The four-scenario row on the same case, placement, domain, and selected tap
  closes `[6721.1956203,6721.1958160]`; strict Luo, integrated Kocuk--Luo,
  final spatial branching, AC physics, and nonenumeration pass with 38/169
  combined touches.
- The conjunction is the complete realistic-range core claim. Independent B2
  and a fresh robust zero-benefit claim remain partial or unclaimed.
- Aggregate SHA-256:
  `a90462e1f370f85f5cdc9e582861b865078581a517149917d657d52617ffc393`.

### E16 -- Case118 network-scale boundary: PARTIAL / NO-GO

- Authoritative gate:
  `results/experiments/case118_full13_m_trajectory_gate_v1.json`.
- The 1800-second four-PST, 13-position trajectory passes strict Luo and
  integrated Kocuk--Luo, forms 74 CGLPs from eight dual-backed leaves with
  zero missing leaves, and returns physical nonzero AC while touching only
  10/28561 vectors.
- Its interval remains `4.030%`, and no final branching certificate was
  requested. The row demonstrates execution at 118 buses but is not
  large-network closure.
- Gate SHA-256:
  `202b135d246689600dbbe2f550643a64363480bd918fa2b407ddaeef1405894d`.

### E17 -- Case14 four-PST realistic-range causal boundary: PARTIAL / NO-GO

- Authoritative gates:
  `results/experiments/case14_13tap_fresh_two_scenario_m_trajectory_gate_v2.json`
  and
  `results/experiments/case14_13tap_fresh_deterministic_m_trajectory_gate_v1.json`.
- The physical/root bridge proves a ten-degree far-feasible region, five
  robustly feasible early points, and two strict 1067-cut roots. With one
  zero-infeasible scenario, M visits 236 vectors but obtains no incumbent,
  forms zero CGLPs, and leaves two dual rows missing.
- Removing only that scenario restores a finite zero incumbent, strict and
  integrated Kocuk--Luo PASS, 58 CGLPs, complete leaf duals, and physical AC.
  The interval nevertheless remains `[2407.14654,3481.61721]`
  (`30.861%`) at zero after six combined touches.
- This paired causal result isolates weak cross-tap lower-bound migration as
  the four-by-thirteen bottleneck. It does not authorize formal M, B2,
  finalization, or a four-PST realistic-range closure claim.
- Gate SHA-256 values:
  `f9a6998ee2c24e3d932b61d6639213722cd0fac14ad5b292ae68bac89ff5b5b3`
  and
  `08a06497caea7acaaf06f6168fdab7502ed01ab698e2564f58b45c56031257f2`.

### E18 -- Case30 profile-A physical mechanism: PASS, interpretation only

- Preregistered result:
  `results/experiments/case30_13tap_profile_a_physical_mechanism_v1.json`.
- The firewalled audit solves only zero and the previously selected `(4,0)`
  tap. Both fixed-tap original-AC points pass balance and limits within the
  registered two-percent gaps; no tap search, M, B2, spatial tree, or CGLP is
  reopened.
- A `+10°` phase on branch 0 lowers its loading from `100%` to `93.912%` and
  transfers flow to the parallel bus 1--3--4 corridor. The lower-cost bus-1
  unit rises by `52.042 MW`, the higher-cost bus-2 unit falls by `47.090 MW`,
  and active losses increase by `4.952 MW`. The mechanism is therefore
  congestion-relieving redispatch rather than loss reduction.
- The feasible-point objective change is descriptive only. The separately
  frozen objective-ceiling artifact remains authoritative for the certified
  greater-than-five-percent benefit.
- Preregistration, runner, JSON-result, and Markdown-result SHA-256 values are
  `63e09d55beb8f66682b4d7554d4b2ee725d0596ade8d67a005aa51be2ab98167`,
  `c51aecad2f7f0f460b63200e67503caadc99c4b0ebf297d077fb6b7b7f4a6f32`,
  `861527a887cf3ccfacbff4ae240f1ffd1cea95b03fd307985f89d3365c30d953`,
  and
  `460b578066dadef38855d076e83bc5147d824767075881ade0f0954084482766`.

### E19 -- Case14 zero-infeasible restoration boundary: PARTIAL / NO-GO

- Authoritative formal gate and M result:
  `results/experiments/case14_13tap_zero_infeasible_restoration_formal_gate_v1.json`
  and
  `results/experiments/case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json`.
- The independently frozen factor on placement `(0,2,5,9)` gives exact zero
  infeasibility, a physical far tap at AC-blind root rank four, six physical
  far taps among 24 ranks, a strict 53-cut root, and no unresolved AC outcome.
- M does not receive the screening truth. It selects `(2,-6,5,1)`, passes
  strict Luo, integrated Kocuk--Luo, final spatial branching, complete
  dual-frontier, CGLP, persistent-master, selected-tap original-AC, and
  nonenumeration checks. Combined access is `657/28561=2.3003%`.
- The certified interval remains `[2375.618105,3259.303307]`, or `27.1127%`,
  after 651 master iterations. The 613 pointwise infeasibility no-goods and
  zero Pareto rows isolate weak cross-tap lower-bound migration after the
  physical incumbent problem has been removed.
- This evidence supports feasibility restoration and a solver-backed
  four-by-thirteen limitation only. It does not authorize B2, finalization, a
  percentage benefit against infeasible zero, or four-PST realistic-range
  closure.
- Formal-gate and M JSON SHA-256 values are
  `c720cc7e950604f281f7263f17a2570784d65439f07ab8dd57863b8c7cc436d0`
  and
  `5134d36077d577ce82305d6590f475735b2331b9ffe97b4c485290e49229c57b`.

### E20 -- Case14 zero-optional low-total compatibility atlas: PARTIAL / NO-GO

- Four independently preregistered training screens allow exact zero-tap
  infeasibility without defining a percentage benefit against zero:
  fixed-total common-P/Q relocation, high-power-factor active relocation,
  a zero-feasible economic boundary, and a fixed-sentinel restoration atlas.
- The atlas checks all 76 exact-zero-infeasible profiles retained by the
  fixed-total screen against 15 predeclared far taps. Its 1140 original-AC
  solves find five genuine nonzero-tap feasibility-restoration points with no
  worker failures and without expanding the `13^4` selector product.
- Three retained points receive the unchanged factorized root audit. Two roots
  pass the strict dual gate but have initial certified widths of `34.16%` and
  `42.49%`; the third misses the registered absolute dual-gap tolerance.
  Consequently no row passes the compatibility gate, no training truth enters
  M, and no formal M, B2, or finalizer is authorized.
- The evidence separates a physical restoration witness from transferable
  master strength. It supports only the negative four-PST 13-position boundary.
- The four result SHA-256 values are
  `03717ae967de9bc2f8e79e14c048d9a1cc074c810a37edbc94b5bd19c8e86f9d`,
  `be119d142b570b7ad0d275ecc1ac4c7fe2c994370b5b55642815d11df519a613`,
  `ef13b1064611d18daf8fd5bd80704a539c39449933fb7e8cf9c6e3c39b5c1932`,
  and
  `ec0537ac805c7474573cd088dcbc6fbc99d7521cc6c235e48c57b097f35a0436`.

### Revision-2 base and Revision-3 reproducibility extension

- V1 remains immutable and authoritative for E1--E14.
- `results/experiments/tpwrs_reproducibility_manifest_v2.json` and its
  portable verifier extend the freeze through E15--E18. The extension includes
  both positive case30 evidence and the PARTIAL/NO-GO case14 and case118
  boundaries, plus the current manuscript, evidence matrix, mathematical
  model, revision log, and independent review.
- V2 is an integrity extension, not a relabeling of V1 and not a public-release
  claim. Author metadata and the public repository URL remain pending.
- `results/experiments/tpwrs_reproducibility_manifest_v3.json` extends the
  immutable V2 base through E19 and freezes the bounded readiness registry,
  claim-integrity gate, updated manuscript, mathematical model, evidence
  matrix, project log, and their focused tests. It does not rewrite V1 or V2.

## Submission blockers

1. Replace author, affiliation, funding, and public-repository placeholders.
2. Complete author-side IEEE formatting, reference, and final editorial review.
3. Retain the exact scale boundary: paired case30 evidence gives complete
   two-PST realistic-range core closure, whereas agreeing B2, four-PST
   13-position closure, and broad 118-bus closure remain `PARTIAL` or false.

Resolved release blocker: the hash-sealed finalizer erratum preserves the
original preregistration hash, reproduces its logged multi-tap `TRUTH`
semantics, and extends the technical reproducibility manifest to E14.

Resolved blocker: the zero-start direct Gurobi nonconvex MIQCP now supplies a
mutually supported global discrete-AC comparison without changing the proposed
solver architecture.

Resolved in the declared breadth scope: the five-PST 243-vector row supplies a
positive `0.4245%` publication extension benchmark and independent direct-
solver agreement. Its epsilon-global M status remains explicitly `PARTIAL`;
the case57 three-level row now supplies complete requested-epsilon M closure on
an additional network with `3/81` combined access. Its independent comparator
returns a different near-optimal tap, so exact tap identity remains unclaimed.

Resolved in the matched-ablation scope: case57 Pareto/full replace one of
three complete AC/Kocuk oracles while preserving the same requested-epsilon
certificate. Combined touches remain three, and the cross-network evidence
supports complementary Pareto/fractional families rather than universal
dominance.

Resolved: the fixed-tap physical audit now explains the nonzero tap through
loop-flow rerouting and a `1.5337%` active-loss reduction, while explicitly
showing that peak loading does not improve.

Resolved at the technical-package layer: the hash-sealed reproducibility
manifest freezes the hardware/software environment, solver architecture,
seeds, tolerances, source hashes, and evidence hashes. Public release metadata
remains separate and pending.

The bounded technical evidence and claim-integrity gates are now ready for
author review. Until the remaining author/release items are addressed, the
correct status is **theory-complete technical evidence package with
deterministic and nonzero-radius primary certificates, paired case30
realistic-range core closure, requested-epsilon network breadth, and explicit
four-PST/118-bus boundaries**, not yet a submission-ready manuscript.
