# Ring PST Benders Decomposition Progress

Status: PARTIAL

## Material Passport

- artifact_type: `validation_report`
- scope: `ring_pst_master_subproblem_cut_loop`
- limitation: `not_full_luo_mehrotra_closure`

## Summary

- architecture_status: `BENDERS_LOOP`
- bnu_connection_status: `FINITE_DOMAIN_BNU_CUTS_DRIVE_MASTER_NOT_FULL_KOCUK_LUO`
- oracle_call_policy: `MASTER_SELECTED_TAP_WITH_FINITE_DOMAIN_BNU_AUX_ORACLES`
- bnu_cuts_drive_master: `True`
- cglp_cuts_drive_master: `True`
- validated_fallback_cut_count: `0`
- best_tap: `-1`
- objective_value: `0.0127692433`
- lower_bound: `0.0127524873`
- gap: `1.676e-05`
- benders_gap_closed: `True`
- theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`
- final_master_selected_tap: `-1`
- final_master_eta: `0.0127524873`
- final_master_y: `(1, 0, 0)`
- final_master_cut_rows: `2`
- final_master_active_cuts: `2`
- final_master_cut_viol: `0.000e+00`
- final_master_min_cut_slack: `0.000e+00`
- first_selected_tap: `1`
- evaluated_taps: `(1, -1)`
- master_visited_taps: `2/3`
- master_visited_all_taps: `False`
- finite_domain_selector_bundle_status: `PASS`
- finite_domain_selector_bundle_oracle_status: `PASS`
- finite_domain_selector_bundle_oracle_slack_range: `[1.392e-10, 3.516e-09]`
- finite_domain_selector_bundle_oracle_violation_max: `0.000e+00`
- finite_domain_selector_bundle_cglp_certificate_status: `PASS`
- finite_domain_selector_bundle_cglp_certificates: `36`
- finite_domain_selector_bundle_cglp_cert_gap: `0.000e+00`
- finite_domain_selector_bundle_targets: `(-1, 0, 1)`
- finite_domain_selector_bundle_values: `(0.0127524873, 0.0151139025, 0.0185722218)`
- pst_on_ring: `True`
- aggregation_status: `worst_case_probability_aggregation`
- scenario_load_multipliers: `(0.95, 1.05)`
- scenario_cut_values: `(0.0111649524, 0.0134328593); (0.0169433486, 0.0192703103)`
- scenario_cut_oracle_lower_status: `PASS`
- scenario_cut_oracle_lower_slack_range: `[1.392e-10, 3.516e-09]`
- scenario_cut_oracle_lower_violation_max: `0.000e+00`
- dual_row_status: `FINITE_DOMAIN_RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_NOT_FULL_KOCUK_LUO`
- second_stage_oracle_status: `PASS`
- second_stage_oracle_solved_nodes: `1`
- second_stage_scenario_oracle_count: `4`
- second_stage_scenario_oracle_widths: `2`
- second_stage_scenario_oracle_status: `PASS`
- second_stage_scenario_oracle_solved_nodes: `1`
- bnu_tap_domain_status: `FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO`
- bnu_tap_count: `3`
- bnu_covered_taps: `3`
- bnu_missing_taps: `0`
- raw_symbolic_projection_status: `ALL_RAW_SYMBOLIC_ROWS_PROJECTED_OR_REPLACED_NOT_FULL_PARAMETRIC`
- kocuk_callback_policy: `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`
- three_cycle_callback_scheduler: `KOCUK_DETECTED_THREE_CYCLE_CALLBACK_SCHEDULER`
- detected_three_cycles: `1`
- scheduled_three_cycles: `1`
- sdp_cycle_callback_scheduler: `KOCUK_DETECTED_SUPPORTED_SDP_CYCLE_CALLBACK_SCHEDULER`
- detected_sdp_cycles: `1`
- scheduled_sdp_cycles: `1`
- kocuk_cycle_family_scheduler: `KOCUK_DETECTED_SUPPORTED_CYCLE_FAMILY_SCHEDULER_PARTIAL_NETWORK`
- supported_kocuk_cycle_family_lengths: `3`
- detected_kocuk_cycle_families: `1`
- scheduled_kocuk_cycle_families: `1`
- unsupported_kocuk_cycle_families: `0`
- cycle_mccormick_sep_loop: `KOCUK_SEP_M_CYCLE_CUT_LOOP`
- cycle_sdp_sep_loop: `KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP`
- cycle_sdp_supported_cycle_family: `all_simple_cycles`
- cycle_sdp_supported_cycle_lengths: `3`
- cycle_ms_sep_loop: `KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP`
- obbt_bound_tightening: `KOCUK_OPTIMIZATION_AND_DUAL_BASED_BOUND_TIGHTENING`
- obbt_dual_improvement: `KOCUK_DUAL_BASED_OBBT_NO_IMPROVEMENT`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`

## Finite-Domain BNU Audit

- finite_domain_bnu_audit_status: `FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO`
- finite_domain_bnu_audit_selected_tap: `-1`
- finite_domain_bnu_audit_tap_coverage: `3/3`
- finite_domain_bnu_audit_missing_taps: `0`
- finite_domain_bnu_audit_row_mode: `finite_domain_raw_symbolic_multiplier_node_rows`
- finite_domain_bnu_audit_leaves: `3`
- finite_domain_bnu_audit_dual_leaves: `3`
- finite_domain_bnu_audit_missing_dual_leaves: `0`
- finite_domain_bnu_audit_partition_status: `PASS`
- finite_domain_bnu_audit_partition_leaves: `3`
- finite_domain_bnu_audit_partition_gap: `0.000e+00`
- finite_domain_bnu_audit_partition_depth: `0`
- finite_domain_bnu_audit_dual_rows: `3`
- finite_domain_bnu_audit_cglp_certificates: `3`
- finite_domain_bnu_audit_cglp_cert_gap: `0.000e+00`

## Iteration Trace

| iter | tap | master_LB | master_cut_rows | master_active_cuts | master_cut_viol | master_min_cut_slack | oracle_LB | oracle_UB | incumbent | gap | cut_solves | separated_cuts | detected_cycles | scheduled_cycles | detected_sdp_cycles | scheduled_sdp_cycles | detected_kocuk_cycle_families | scheduled_kocuk_cycle_families | unsupported_kocuk_cycle_families | cycle_sep_cuts | cycle_sdp_sep_cuts | cycle_ms_sep_cuts | final_cut_viol | final_cycle_sep_viol | final_cycle_sdp_sep_viol | final_cycle_ms_sep_viol | scenarios | scenario_agg | dual_leaves | bnu_tap_status | bnu_taps | bnu_covered_taps | bnu_missing_taps | bnu_leaf_status | bnu_leaves | bnu_dual_leaves | bnu_missing_leaves | bnu_partition_status | bnu_partition_leaves | bnu_partition_gap | bnu_partition_depth | dual_row_gap | cglp_cert_gap | symbolic_rows | raw_pst_rows | raw_loss_rows | raw_param_rows | raw_loss_param_rows | raw_pst_mult_rows | raw_pst_mult_active | raw_pst_mult_l1 | raw_pst_sym_rows | raw_pst_sym_l1 | raw_pst_sym_resid | raw_affine_mult_rows | raw_affine_mult_active | raw_affine_mult_l1 | raw_affine_mult_const_l1 | raw_affine_sym_rows | raw_affine_sym_const_l1 | raw_affine_sym_resid | raw_conic_sym_rows | raw_conic_sym_l1 | raw_conic_sym_const_l1 | raw_conic_sym_resid | raw_symbolic_piece_rows | raw_symbolic_replaced_affine | raw_symbolic_source_rows | raw_symbolic_projected_rows | raw_symbolic_replaced_rows | raw_symbolic_unaccounted_rows | raw_symbolic_candidates | raw_symbolic_gap | raw_symbolic_node_cuts | raw_symbolic_node_gap | raw_symbolic_coverage | raw_symbolic_covered_rows | raw_symbolic_uncovered_rows | raw_inventory_rows | raw_unexported_rows | raw_dual_obj_gap | raw_affine_rows | raw_conic_rows | raw_recourse_unexported | raw_affine_resid | raw_conic_resid | row_mode | cut |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0.0000000000 | 0 | 0 | 0.000e+00 | 0.000e+00 | 0.0185722248 | 0.0186288890 | 1 | 1.863e-02 | 3 | 5 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 2 | 2 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | finite_domain_worst_case_selector_aggregation | 3 | FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO | 3 | 3 | 0 | FINITE_DOMAIN_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO | 3 | 3 | 0 | PASS | 3 | 0.000e+00 | 0 | 1.676e-09 | 0.000e+00 | 3 | 9 | 3 | 15 | 3 | 15 | 9 | 6.988e-02 | 9 | 6.988e-02 | 5.274e-10 | 174 | 174 | 4.154e+01 | 4.078e-01 | 174 | 4.078e-01 | 5.274e-10 | 9 | 3.417e+01 | 0.000e+00 | 1.680e-10 | 183 | 9 | 192 | 183 | 9 | 0 | 3 | 0.000e+00 | 3 | 2.082e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 183 | 0 | 171 | 162 | 0.000e+00 | 174 | 9 | 0 | 5.274e-10 | 1.680e-10 | finite_domain_bnu_selector_cut_from_cglp_bundle | luo_mehrotra_finite_domain_bnu_selector_cut |
| 2 | -1 | 0.0127524873 | 1 | 1 | 0.000e+00 | 0.000e+00 | 0.0127524877 | 0.0127692433 | -1 | 1.676e-05 | 3 | 6 | 1 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 2 | 3 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | finite_domain_worst_case_selector_aggregation | 3 | FINITE_DOMAIN_ALL_TAPS_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO | 3 | 3 | 0 | FINITE_DOMAIN_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_KOCUK_LUO | 3 | 3 | 0 | PASS | 3 | 0.000e+00 | 0 | 1.676e-09 | 0.000e+00 | 3 | 9 | 3 | 15 | 3 | 15 | 9 | 6.988e-02 | 9 | 6.988e-02 | 5.274e-10 | 174 | 174 | 4.154e+01 | 4.078e-01 | 174 | 4.078e-01 | 5.274e-10 | 9 | 3.417e+01 | 0.000e+00 | 1.680e-10 | 183 | 9 | 192 | 183 | 9 | 0 | 3 | 0.000e+00 | 3 | 2.082e-17 | FIXED_LEAF_ALL_RAW_AC_SOC_DUAL_ROWS_EXPORTED_NOT_FULL_PARAMETRIC | 183 | 0 | 171 | 162 | 0.000e+00 | 174 | 9 | 0 | 5.274e-10 | 1.680e-10 | finite_domain_bnu_selector_cut_from_cglp_bundle | luo_mehrotra_finite_domain_bnu_selector_cut |

## Interpretation

This is a real master-subproblem cut loop for the ring PST demo: the
master solves over one-hot tap variables and eta, each selected tap
calls the solver-backed Kocuk-style spatial BNB oracle with a dynamic
AT envelope cut loop (`separated_cuts`). The Kocuk callback scheduler
detects the supported oriented three-cycle embedding and the supported
SDP cycle family, then stores the
branch-index/sign map used by SEP(M), SEP(S), and SEP(M,S) rows,
then separates Kocuk SEP(M)
cycle-McCormick cuts (`cycle_sep_cuts`), and Kocuk SEP(S)
cycle-SDP cuts (`cycle_sdp_sep_cuts`) for all detected simple-cycle
minors before branching. When both
cycle separators are active, the same node solution is separated
against both `M_C^D` and `S_C` and recorded as SEP(M,S)
(`cycle_ms_sep_cuts`) before re-solving. A
Luo-Mehrotra-style scenario CGLP cut is added before the next
master solve.
When `scenarios` is greater than one, each finite-support scenario
uses its own load-scaled ring PST recourse in the second-stage
AC/SOCP oracle and CGLP row, then the scenario rows are aggregated
through Luo-Mehrotra worst-case probabilities.
In finite-domain selector-bundle mode, the same BNU/CGLP row union
also generates a binary one-hot master cut
`eta >= sum_t theta_t y_t`, where each theta is the Luo worst-case
scenario CGLP lower bound at that tap vertex. This is a master cut
from BNU rows, not a tap-cost term and not a sidecar objective table.
`finite_domain_selector_bundle_oracle_status` audits the same bundle
against the solver-backed lower bound of every finite-domain tap
region before the selector row is used by the master.
`finite_domain_selector_bundle_cglp_certificate_status` audits the
multiplier certificate for every tap-vertex CGLP solve in the bundle.
`master_visited_all_taps` records whether the master had to visit the
whole tap domain before closing the numerical Benders gap.
`scenario_cut_oracle_lower_status` checks the main recourse-to-cut
link directly: each scenario CGLP cut value at the master-selected
tap must be no larger than that scenario's solver-backed second-stage
lower bound before worst-case probability aggregation.
The CGLP rows now use audited SOCP dual rows from solved spatial
leaves. In `selected_tap_raw_symbolic_multiplier_node_rows` mode,
the selected second-stage Kocuk leaf exports its raw symbolic
multiplier node row directly into the Luo-Mehrotra scenario-node
CGLP; this is the BNU-style leaf-union connection used by this
validation run and it does not call an auxiliary oracle for every
tap. In finite-domain parametric mode each tap instead gets its
own local one-hot leaf region before the CGLP projection.
`bnu_tap_status`, `bnu_taps`, `bnu_covered_taps`, and
`bnu_missing_taps` audit whether the CGLP node union covers only the
selected first-stage tap or the whole finite tap domain.
When present, the finite-domain BNU audit section is a non-driving
sidecar: it runs all-tap local-region CGLP coverage and certificate
checks separately from the cuts used by the master. In selector-bundle
mode, the driving master row is the finite-domain selector cut
reported in the summary, not this audit sidecar.
`bnu_leaf_status`, `bnu_leaves`, `bnu_dual_leaves`, and
`bnu_missing_leaves` audit the BNU leaf-union handoff into the
CGLP: selected-tap mode must account for every solved leaf in the
selected Kocuk oracle and explicitly expose any solved leaf that
lacks a solver dual row. This is still a selected-tap BNU audit,
not a full finite-domain parametric Luo-Mehrotra closure; when the
selected-tap raw-symbolic BNU path covers every solved dual-backed
leaf, its label is
`SELECTED_TAP_ALL_SOLVED_LEAVES_IN_BNU_CGLP_NOT_FULL_PARAMETRIC`.
`bnu_partition_status`, `bnu_partition_leaves`,
`bnu_partition_gap`, and `bnu_partition_depth` carry the Kocuk
spatial leaf partition certificate into the BNU/CGLP trace, auditing
the leaf-box cover that Luo-Mehrotra uses when taking the union of
scenario-node epigraph rows. This is still partition evidence for
the current selected-tap spatial tree, not full symbolic closure.
In selected-tap BNU and finite-domain local-region modes,
`cglp_cert_gap` records the scenario-node CGLP multiplier-certificate
residual that reconstructs the reported master cut from the node rows.
`master_cut_rows`, `master_active_cuts`, `master_cut_viol`, and
`master_min_cut_slack` audit the current master MILP solution against
the previously generated `eta >= cut(y)` rows, so generated CGLP/Benders
cuts are visibly enforced rather than only reported. The final master
solve repeats the same audit in the summary fields prefixed by
`final_master_`; those fields also expose the final one-hot tap vector
and eta value whose objective value is the reported Benders lower bound.
The summary field `bnu_connection_status` records whether
BNU/CGLP cuts drive master rows, including cases where
pure selected-tap BNU cuts drive master rows. In selected-tap raw
symbolic mode, the CGLP now uses fixed-tap regions for the solved
selected-tap BNU leaves and a complement floor region for all
unvisited taps. This keeps the raw selected-tap row tight at the
master-selected tap while forcing the cut back to the global recourse
floor outside the visited region, so the master sees an all-tap-valid
CGLP row rather than a post-hoc integer fallback.
In finite-domain selector-bundle mode,
`master_visited_all_taps` is the explicit audit of whether the master
closed by visiting the whole finite tap domain.
In the older selected-tap dual-objective mode, each dual objective
row is recorded as a perspective leaf-epigraph row of the form
eta >= theta_leaf * y_t; that mode is still not a raw AC/SOCP
constraint multiplier row.
The trace also counts raw PST-dependent balance and loss epigraph dual rows extracted
from the solved SOCP nodes as a prerequisite for raw multiplier cuts.
`raw_pst_mult_rows` and `raw_pst_mult_l1` audit the contribution of those
finite-domain `W x >= r - T y` rows after applying their solver multipliers;
this is still a contribution audit, not the final symbolic master cut.
`raw_pst_sym_rows` and `raw_pst_sym_l1` expose raw PST symbolic master-row candidates
of the form lambda * (r - T y), with
`raw_pst_sym_resid` auditing the source row activity.
`raw_affine_mult_rows`, `raw_affine_mult_l1`, and `raw_affine_mult_const_l1`
add a raw affine multiplier contribution audit for every exported non-SOC
affine recourse row; this is recourse-row multiplier evidence, not yet a
complete symbolic parametric master cut.
`raw_affine_sym_rows` and `raw_affine_sym_const_l1` expose raw affine symbolic constant-row candidates
of the form lambda * b for non-SOC rows that do not carry a first-stage
technology coefficient.
`raw_conic_sym_rows`, `raw_conic_sym_l1`, and `raw_conic_sym_const_l1`
expose raw conic symbolic support-row candidates from SOC dual vectors
applied to the exported `SOC(t, x)` row representation.
`raw_symbolic_piece_rows`, `raw_symbolic_replaced_affine`, and
`raw_symbolic_candidates` assemble the raw PST, affine, and conic
symbolic pieces into leaf-level raw symbolic multiplier candidates.
The PST parametric symbolic rows replace their fixed-y affine source
rows in this raw symbolic multiplier objective reconstruction audit;
`raw_symbolic_gap` is the audited gap to the solver dual objective.
`raw_symbolic_source_rows`, `raw_symbolic_projected_rows`,
`raw_symbolic_replaced_rows`, and `raw_symbolic_unaccounted_rows`
audit the row-level handoff from raw PST, affine, and conic symbolic
pieces into the node cut: every source row must either be projected
into the raw symbolic node row or explicitly replaced by its
PST-parametric counterpart before the CGLP projection.
In selected-tap BNU mode, raw symbolic multiplier node cuts feed
the CGLP directly from the selected Kocuk leaf. In finite-domain
local-region mode, they feed the CGLP after fixed-tap local-region
normalization. `raw_symbolic_node_cuts` counts those rows and
`raw_symbolic_node_gap` audits the raw symbolic value at the
source leaf before normalization or direct projection.
`raw_symbolic_coverage` records whether all fixed-leaf raw AC/SOCP
solver dual constraints have been exported as raw affine or SOC
recourse rows before assembling the symbolic multiplier node row.
All solver constraints audited at each leaf are also counted in
`raw_inventory_rows`; `raw_unexported_rows` is the PST-parametric
`W x >= r - T y` export backlog inside that inventory, not the same
as fixed-leaf raw affine/SOC recourse-row coverage.
The `raw_dual_obj_gap` column audits raw multiplier dual objective reconstruction
against the solver-backed leaf dual objective before any master cut claim.
The trace also exports non-SOC affine recourse rows and SOC conic recourse rows
from the raw solver constraints; `raw_recourse_unexported` is zero only for
this fixed-leaf recourse-row export, not for symbolic master-cut closure.
The PST-dependent balance/loss rows are also exported as finite-domain
`W x >= r - T y` rows; the broader recourse-row export is fixed-leaf evidence,
not yet a complete symbolic master-cut export.
The trace records a scenario-node CGLP multiplier-certificate
residual for selected-tap BNU and local-region projections.
It is still PARTIAL because those rows are not yet symbolic parametric multiplier rows
for every PST-dependent AC/SOCP constraint, and the
complete Kocuk/Luo symbolic closure is not implemented even when the
numerical Benders gap is tracked separately from theory closure.
