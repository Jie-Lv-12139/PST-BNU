# Theory Mainline PST Closure

Status: PARTIAL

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
| Strict two-stage AC decomposition selects the nonzero PST tap | PARTIAL | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/ring_benders_decomposition.md` |
| Finite-convergence and partial-tree claims stay scoped | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/claim_integrity_audit.md` |
| PST one-stage discrete decision and second-stage AC inclusion | PASS | `literature/phase_shifter_DistFlow.md` | `literature/phase_shifter_DistFlow.md` |
| Demo ring network with PST on ring and nonzero best tap | PASS | `literature/phase_shifter_DistFlow.md` | `results/validation/ring_ac_pst_validation.md` |
| PST Benders master and second-stage oracle are connected by cuts | PARTIAL | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/ring_benders_decomposition.md` |
| Full Kocuk branch-and-cut and Luo-Mehrotra dual CGLP are connected on PST AC/SOCP | PARTIAL | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md; literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `not_full_luo_mehrotra_closure` |

## Blocking Gaps

- not_full_luo_mehrotra_closure: raw PST-dependent balance and loss epigraph dual rows
  are extracted from solved SOCP nodes, a raw constraint inventory audits
  the full solver row backlog with dual objective reconstruction,
  raw PST symbolic master-row candidates, raw affine symbolic constant-row
  candidates, raw conic symbolic support-row candidates, leaf-level raw
  symbolic multiplier node cuts with fixed-leaf objective reconstruction, and raw multiplier contributions are
  propagated to the Benders trace and finite-domain BNU scenario-node CGLP,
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
  finite-domain BNU audit sidecar fields record all-tap local-region
  CGLP coverage and certificate residuals without driving the master,
  finite-domain selector-bundle fields record a driving binary
  one-hot master cut from those BNU/CGLP rows and show that the
  active master closes without visiting the whole tap domain,
  `finite_domain_selector_bundle_oracle_status: PASS` and the
  selector-bundle oracle slack fields audit each tap/scenario bundle
  value against the matching solver-backed recourse lower bound,
  `finite_domain_selector_bundle_cglp_certificate_status: PASS`
  audits the CGLP multiplier certificates for every tap-vertex
  selector-bundle solve,
  iteration and final-master cut-row slack and violation audits confirm
  the generated CGLP/Benders cuts are enforced as `eta >= cut(y)` rows,
  `bnu_connection_status`, `oracle_call_policy`,
  `bnu_cuts_drive_master`, `cglp_cuts_drive_master`, and
  `validated_fallback_cut_count` distinguish BNU/CGLP master cuts,
  selector-bundle rows, complement-floor repairs, post-hoc fallback cuts, and
  upfront finite-tap enumeration,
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
  They are still not a complete symbolic parametric multiplier-row system
  for every raw AC/SOCP constraint multiplier.
- not_full_kocuk_branch_and_cut: the ring oracle now has a solver-backed
  KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY with
  Type-1 edge-minor EC rows, detected oriented three-cycle scheduling,
  supported SDP-cycle family scheduling,
  the Kocuk cycle-family scheduler fields
  `kocuk_cycle_family_scheduler`, `detected_kocuk_cycle_families`,
  `scheduled_kocuk_cycle_families`, and
  `unsupported_kocuk_cycle_families`,
  a 3-cycle SEP(M) McCormick cut loop, a discretized 3-cycle SEP(M_C^D)
  cut loop and an all-simple-cycle SEP(S) SDP cut loop,
  a combined 3-cycle SEP(M,S) cut loop,
  optimization-based bound tightening, dual-based OBBT row reuse, and a
  dynamic AT envelope cut loop before spatial branching, plus a multi-node
  solver-backed branching certificate on the nonzero ring tap, but it still does not implement
  arbitrary-network callback scheduling for every Kocuk strong cut family.

## Demo Summary

- best_tap: `-1`
- best_objective: `0.0123323229`
- zero_tap_objective: `0.0147059503`
- max_residual: `1.591e-12`
- has_ring_network: `True`
- pst_on_ring: `True`

## Interpretation

The user-goal terminal condition is narrower than Transactions readiness:
the ring demo now includes an integrated solver-backed spatial BNB
oracle plus strict finite-tap/two-stage AC split, and the only
physical patch is the PST tap entering AC recourse as a first-stage
discrete decision.
