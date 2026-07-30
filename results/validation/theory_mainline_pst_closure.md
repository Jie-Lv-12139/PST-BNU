# Theory Mainline PST Closure

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `literature_theory_mainline_with_pst_patch`
- terminal_case: `small_ring_ac_pst_nonzero_tap`

## Theory Checklist

| requirement | status | theory_source | evidence |
| --- | --- | --- | --- |
| First-stage master contains only discrete y and eta | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/toy_validation.md` |
| Second-stage AC recourse receives fixed first-stage choices | PASS | `literature/phase_shifter_DistFlow.md` | `results/validation/pst_bridge_validation.md` |
| Master cuts are valid recourse lower bounds | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/toy_validation.md` |
| Luo-Mehrotra node dual rows pass strong-duality gates | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/luo_mehrotra_decomposition.md` |
| Leaf CGLP and worst-case aggregation are validated | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/luo_mehrotra_decomposition.md` |
| Parametric OBBT signs are validated | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/parametric_obbt_validation.md` |
| Fixed-incumbent OBBT constants are rejected globally | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/parametric_obbt_validation.md` |
| Kocuk lifted minor/SOCP local relaxation evidence passes | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md` | `results/validation/leaf_relaxation_bundle.md` |
| Kocuk spatial BNB closes the ring PST demo with solver-backed nodes | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md` | `results/validation/ring_solver_backed_spatial_bnb.md` |
| Spatial leaf boxes cover the branch domain | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/spatial_tree_coverage.md` |
| Strict two-stage AC decomposition selects the nonzero PST tap | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/ring_benders_decomposition.md` |
| Finite-convergence and partial-tree claims stay scoped | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/claim_integrity_audit.md` |
| PST one-stage discrete decision and second-stage AC inclusion | PASS | `literature/phase_shifter_DistFlow.md` | `literature/phase_shifter_DistFlow.md` |
| Demo ring network with PST on ring and nonzero best tap | PASS | `literature/phase_shifter_DistFlow.md` | `results/validation/ring_ac_pst_validation.md` |
| PST Benders master and second-stage oracle are connected by cuts | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/ring_benders_decomposition.md` |
| Full Kocuk branch-and-cut and Luo-Mehrotra dual CGLP are connected on PST AC/SOCP | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md; literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/ring_benders_decomposition.md` |
| Controlled PGLib case30 factorized Kocuk-Luo closure matches independent nonzero B1 truth | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md; literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md; literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/experiments/pglib_case30_pst2_comparators_complete-recourse-2f0d43b-b1-m-core2-1200s.json` |
| Four-scenario PGLib case5 factorized Kocuk-Luo closure matches independent nonzero robust B1/AC truth | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md; literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md; literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/experiments/pglib_case5_pst2_dro_saa_leaf_diagnostic-complete-recourse-693db10-s1701.json; results/experiments/pglib_case5_pst2_robust_b1_saa_truth-s1701.json` |

## Closure Evidence

- luo_mehrotra_closure: raw PST-dependent balance and loss epigraph dual rows
  are extracted from solved SOCP nodes, a raw constraint inventory audits
  the full solver row backlog with dual objective reconstruction,
  raw PST symbolic master-row candidates, raw affine symbolic constant-row
  candidates, raw conic symbolic support-row candidates, leaf-level raw
  symbolic multiplier node cuts with fixed-leaf objective reconstruction, and raw multiplier contributions are
  propagated to the Benders trace and selected-tap plus master-selected
  tap-set BNU scenario-node CGLP cut pool,
  a scenario-node CGLP multiplier-certificate residual reconstructs
  BNU cuts from the active node rows,
  `bnu_tap_status`, `bnu_taps`, `bnu_covered_taps`, and
  `bnu_missing_taps` audit whether the BNU union covers only the
  selected tap or the finite tap domain,
  `bnu_leaf_status`, `bnu_leaves`, `bnu_dual_leaves`, and
  `bnu_missing_leaves` audit whether all solved Kocuk
  leaves have solver-dual rows before CGLP projection,
  `bnu_partition_status`, `bnu_partition_leaves`,
  `bnu_partition_gap`, and `bnu_partition_depth` carry the Kocuk
  spatial leaf partition certificate into the same BNU union,
  finite-domain BNU selector-bundle support remains available as an
  optional acceleration path, but the active report records
  `finite_domain_selector_bundle_status: NOT_USED`,
  the finite-domain local-region BNU/CGLP sidecar now receives full
  raw symbolic multiplier-node affine rows and raw constants rather
  than collapsed selector-value rows,
  master-selected tap-set BNU accumulation is scenario-local and
  contributes active master rows before finite-support worst-case
  probability aggregation,
  `MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION` records that
  the active recourse calls follow the master-selected tap sequence,
  iteration and final-master cut-row slack and violation audits confirm
  the generated CGLP/Benders cuts are enforced as `eta >= cut(y)` rows,
  `bnu_connection_status`, `oracle_call_policy`,
  `bnu_cuts_drive_master`, `cglp_cuts_drive_master`, and
  `validated_fallback_cut_count` distinguish BNU/CGLP master cuts,
  optional selector-bundle rows, complement-floor repairs, post-hoc fallback cuts, and
  upfront finite-tap enumeration,
  `master_solver_backed_cut_status` gates the Benders gap on every
  actual master cut's symbolic CGLP certificate before closure is recorded,
  `fixed_leaf_symbolic_multiplier_closure_status` gates the same
  Benders closure on the raw affine/SOC row ledger and symbolic
  multiplier-row count/residual checks for every active master cut,
  `raw_multiplier_row_ledger_closure_status` gates the active cuts on
  the raw multiplier-row ledger linking PST-parametric, non-SOC
  affine, and SOC/conic source rows to their exported multiplier rows,
  `scenario_raw_multiplier_row_ledger_status` records that every
  finite-support scenario CGLP cut carries the scenario raw multiplier-row ledger
  before Luo-Mehrotra worst-case aggregation,
  `complement_floor_certificate_status` records that every active
  complement-floor certificate for an active BNU cut carries its extra CGLP row
  in each finite-support scenario before it can protect unvisited tap regions,
  `pst_recourse_matrix_parametric_status` records whether selected-tap
  raw PST rows provide tap-domain coefficient snapshots for the
  PST-dependent recourse matrix `W(y)` and whether active master cuts
  use those rows through fixed-region CGLP integration; the current
  active report records `pst_recourse_matrix_parametric_status: PASS`,
  `strict_luo_decomposition_status` records the executable
  master/recourse/cut/aggregation/final-master closure gate,
  `integrated_benders_kocuk_luo_status` records the executable
  no-selector, no-upfront-enumeration master-cut to Kocuk-oracle gate,
  and the current active report records
  `integrated_benders_kocuk_luo_status: PASS`,
  with `master_visited_taps: 2/3` and `master_visited_all_taps: False`,
  strict/integrated gates also reject fallback `row_mode` or `source`
  identities, so zero fallback count alone is not accepted,
  `active_ring_kocuk_luo_solver_backed_closure_status` records the
  active-ring solver-backed gate tying master cuts, Kocuk scenario
  oracles, the multi-node branching certificate, worst-case
  aggregation, and nonzero PST topology together,
  selected-tap raw cuts use complement-floor repair before any
  tap-domain AC sweep and strict validation disables that fallback,
  and the active gate directly rejects any post-hoc fallback `row_mode`
  or `source`,
  `second_stage_scenario_kocuk_status` gates the Benders gap on every
  finite-support scenario oracle's solver status, spatial coverage,
  implemented Kocuk callback policy, and scheduled cycle-family support,
  `second_stage_branching_certificate_status` records a multi-node
  Kocuk callback-policy spatial BNB certificate on the reported tap,
  and final-master one-hot/eta fields identify the actual lower-bound
  master solution,
  non-SOC affine recourse rows and SOC/conic rows are exported as conic recourse rows,
  `raw_symbolic_coverage` records that every fixed-leaf solver dual row
  has a raw affine or SOC recourse-row export before node-row assembly,
  row-level raw symbolic projection fields audit source, projected,
  replaced, and unaccounted symbolic rows before CGLP projection,
  and the active Benders validation uses
  raw symbolic multiplier node cuts assembled from audited SOCP dual rows.
  Finite-support scenario cuts are also aggregated through the
  Luo-Mehrotra worst-case probability LP without changing the physical
  PST recourse, and `scenario_cut_oracle_lower_status` audits each
  scenario CGLP cut against the corresponding solver-backed recourse
  lower bound before aggregation.
  Together these rows are the active symbolic multiplier certificate surface.
- kocuk_branch_and_cut: the ring oracle now has a solver-backed
  KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY with
  Type-1 edge-minor EC rows, detected oriented cycle scheduling,
  supported SDP-cycle family scheduling,
  the all-simple-cycle Kocuk cycle-family scheduler fields
  `kocuk_cycle_family_scheduler`, `detected_kocuk_cycle_families`,
  `scheduled_kocuk_cycle_families`, and
  `unsupported_kocuk_cycle_families`,
  a solver-backed length-4 cycle-family callback-policy test,
  a solver-backed chorded 4-bus meshed simple-cycle callback-policy test
  with `kocuk_cycle_topology_scope` reporting
  `KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER`,
  an all-simple-cycle SEP(M) McCormick cut loop, an all-simple-cycle SEP(M_C^D)
  discretized cut loop and an all-simple-cycle SEP(S) SDP cut loop,
  a combined SEP(M,S) cut loop,
  optimization-based bound tightening, dual-based OBBT row reuse, and a
  dynamic AT envelope cut loop before spatial branching, plus a multi-node
  solver-backed branching certificate on the nonzero ring tap that is
  now also attached to the active Benders recourse report. Publication-scale
  arbitrary non-RingACCase AC network callback scheduling remains outside this terminal demo.

## Demo Summary

- best_tap: `-1`
- reported_solution_tap: `-1`
- best_objective: `0.0123323229`
- zero_tap_objective: `0.0147059503`
- max_residual: `1.591e-12`
- has_ring_network: `True`
- pst_on_ring: `True`

## Controlled PGLib Closure Summary

- case: `pglib_opf_case30_ieee`
- PST branches: `(0,17)`
- PSTs on cycles: `True`
- direct tap cost: `0.0`
- B1 truth tap: `(1,-1)`
- factorized M tap: `(1,-1)`
- M LB/UB: `8013.705698956972 / 8013.706667091443`
- M strict Luo status: `PASS`
- M integrated Kocuk-Luo status: `PASS`
- all-leaf parametric master cuts: `5`
- active path materialized tap product: `False`

## Four-Scenario PGLib Closure Summary

- case: `pglib_opf_case5_pjm`
- PST branches: `(5,2)`
- PSTs on cycles: `True`
- direct tap cost: `0.0`
- scenario count: `4`
- robust B1 truth tap: `(-1,1)`
- factorized M tap: `(-1,1)`
- truth objective / M UB: `13643.09936588606 / 13643.09936588606`
- M LB: `13643.099322091191`
- M strict Luo status: `PASS`
- M integrated Kocuk-Luo status: `PASS`
- branching scenario oracles / spatial nodes: `36 / 240`
- all-leaf parametric master cuts: `5`
- required failure and missing-dual counts: `0`
- active path materialized tap product: `False`
- evidence scope: `DIAGNOSTIC_REPRODUCTION_NOT_PUBLICATION_EVIDENCE`, not formal G4

## Realistic-Range Robust Case30 Summary

- case: `pglib_opf_case30_ieee`
- PST branches: `(0,17)`
- PST count and positions: `2 x 13`
- phase step and range: `2.5 degrees`, `[-15,15] degrees`
- direct tap cost: `0.0`
- scenario count / TV radius: `4 / 0.1`
- selected tap: `(4,0)`, or `10 degrees`
- robust M LB/UB:
  `6721.195620286526 / 6721.195815958056`
- robust M gap: `0.0000029113%`
- strict Luo / integrated Kocuk-Luo: `PASS / PASS`
- branching certificate: `PASS`, three solved nodes
- dual-backed / certified-infeasible / missing leaves: `170 / 363 / 0`
- selected-tap original AC: `PASS` in all four scenarios
- factorized access: `38/169`; Cartesian product materialized: `False`
- deterministic profile-A companion: same tap, certified `>5%` value
- combined evidence:
  `PASS_CASE30_DETERMINISTIC_VALUE_AND_ROBUST_CORE__B2_PARTIAL`
- explicit boundary: independent B2, fresh robust zero-tap benefit,
  four-PST 13-position, and large-network closure remain unclaimed
- authority:
  `results/experiments/case30_13tap_publication_evidence_final_v1.json`

## Interpretation

The user-goal terminal condition is narrower than Transactions readiness:
the ring demo now includes an integrated solver-backed spatial BNB
oracle plus strict finite-tap/two-stage AC split, and the only
physical patch is the PST tap entering AC recourse as a first-stage
discrete decision.
