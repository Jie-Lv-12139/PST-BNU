# Ring PST Benders Decomposition Progress

Status: PARTIAL

## Material Passport

- artifact_type: `validation_report`
- scope: `ring_pst_master_subproblem_cut_loop`
- limitation: `not_full_luo_mehrotra_closure`

## Summary

- architecture_status: `BENDERS_LOOP`
- best_tap: `-1`
- objective_value: `0.0142931211`
- lower_bound: `0.0060000000`
- gap: `8.293e-03`
- benders_gap_closed: `False`
- theory_closure_status: `NOT_FULL_KOCUK_LUO_SYMBOLIC_CLOSURE`
- first_selected_tap: `0`
- evaluated_taps: `(0, -1, 1, -2, 2, -3)`
- pst_on_ring: `True`
- aggregation_status: `worst_case_probability_aggregation`
- dual_row_status: `FINITE_DOMAIN_RAW_SYMBOLIC_MULTIPLIER_NODE_CUTS_NOT_FULL_KOCUK_LUO`
- kocuk_callback_policy: `DISABLED`
- cycle_mccormick_sep_loop: `KOCUK_SEP_M_CYCLE_CUT_LOOP`
- cycle_sdp_sep_loop: `KOCUK_SEP_S_CYCLE_SDP_CUT_LOOP`
- cycle_ms_sep_loop: `KOCUK_SEP_MS_CYCLE_MCCORMICK_SDP_CUT_LOOP`
- obbt_bound_tightening: `DISABLED`
- obbt_dual_improvement: `DISABLED`
- dynamic_at_envelope_cut_loop: `DYNAMIC_AT_ENVELOPE_CUT_LOOP`

## Iteration Trace

| iter | tap | master_LB | oracle_LB | oracle_UB | incumbent | gap | cut_solves | separated_cuts | cycle_sep_cuts | cycle_sdp_sep_cuts | cycle_ms_sep_cuts | final_cut_viol | final_cycle_sep_viol | final_cycle_sdp_sep_viol | final_cycle_ms_sep_viol | scenarios | scenario_agg | dual_leaves | dual_row_gap | cglp_cert_gap | symbolic_rows | raw_pst_rows | raw_loss_rows | raw_param_rows | raw_loss_param_rows | raw_pst_mult_rows | raw_pst_mult_active | raw_pst_mult_l1 | raw_pst_sym_rows | raw_pst_sym_l1 | raw_pst_sym_resid | raw_affine_mult_rows | raw_affine_mult_active | raw_affine_mult_l1 | raw_affine_mult_const_l1 | raw_affine_sym_rows | raw_affine_sym_const_l1 | raw_affine_sym_resid | raw_conic_sym_rows | raw_conic_sym_l1 | raw_conic_sym_const_l1 | raw_conic_sym_resid | raw_symbolic_piece_rows | raw_symbolic_replaced_affine | raw_symbolic_candidates | raw_symbolic_gap | raw_symbolic_node_cuts | raw_symbolic_node_gap | raw_inventory_rows | raw_unexported_rows | raw_dual_obj_gap | raw_affine_rows | raw_conic_rows | raw_recourse_unexported | raw_affine_resid | raw_conic_resid | row_mode | cut |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 0 | 0.0000000000 | 0.0137148104 | 0.0146665259 | 0 | 1.467e-02 | 18 | 18 | 1 | 7 | 8 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 51 | 1.654e-08 | 0.000e+00 | 51 | 153 | 51 | 255 | 51 | 255 | 153 | 1.047e+01 | 153 | 1.125e+01 | 1.228e-08 | 2767 | 2741 | 1.557e+03 | 1.042e+02 | 2741 | 1.042e+02 | 1.228e-08 | 153 | 7.265e+02 | 0.000e+00 | 4.612e-08 | 2894 | 153 | 51 | 1.699e-12 | 51 | 1.699e-12 | 2716 | 2563 | 0.000e+00 | 2767 | 153 | 0 | 1.228e-08 | 4.612e-08 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 2 | -1 | 0.0020000000 | 0.0135561639 | 0.0142931211 | -1 | 1.229e-02 | 8 | 2 | 0 | 4 | 4 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 51 | 1.654e-08 | 0.000e+00 | 51 | 153 | 51 | 255 | 51 | 255 | 153 | 1.047e+01 | 153 | 1.125e+01 | 1.228e-08 | 2767 | 2741 | 1.557e+03 | 1.042e+02 | 2741 | 1.042e+02 | 1.228e-08 | 153 | 7.265e+02 | 0.000e+00 | 4.612e-08 | 2894 | 153 | 51 | 1.699e-12 | 51 | 1.699e-12 | 2716 | 2563 | 0.000e+00 | 2767 | 153 | 0 | 1.228e-08 | 4.612e-08 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 3 | 1 | 0.0020000000 | 0.0191975121 | 0.0201404605 | -1 | 1.229e-02 | 16 | 18 | 2 | 5 | 7 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 51 | 1.654e-08 | 0.000e+00 | 51 | 153 | 51 | 255 | 51 | 255 | 153 | 1.047e+01 | 153 | 1.125e+01 | 1.228e-08 | 2767 | 2741 | 1.557e+03 | 1.042e+02 | 2741 | 1.042e+02 | 1.228e-08 | 153 | 7.265e+02 | 0.000e+00 | 4.612e-08 | 2894 | 153 | 51 | 1.699e-12 | 51 | 1.699e-12 | 2716 | 2563 | 0.000e+00 | 2767 | 153 | 0 | 1.228e-08 | 4.612e-08 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 4 | -2 | 0.0040000000 | 0.0156916295 | 0.0164352354 | -1 | 1.029e-02 | 3 | 0 | 0 | 2 | 2 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 51 | 1.654e-08 | 0.000e+00 | 51 | 153 | 51 | 255 | 51 | 255 | 153 | 1.047e+01 | 153 | 1.125e+01 | 1.228e-08 | 2767 | 2741 | 1.557e+03 | 1.042e+02 | 2741 | 1.042e+02 | 1.228e-08 | 153 | 7.265e+02 | 0.000e+00 | 4.612e-08 | 2894 | 153 | 51 | 1.699e-12 | 51 | 1.699e-12 | 2716 | 2563 | 0.000e+00 | 2767 | 153 | 0 | 1.228e-08 | 4.612e-08 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 5 | 2 | 0.0040000000 | 0.0257926754 | 0.0267142371 | -1 | 1.029e-02 | 18 | 34 | 3 | 9 | 12 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 51 | 1.654e-08 | 0.000e+00 | 51 | 153 | 51 | 255 | 51 | 255 | 153 | 1.047e+01 | 153 | 1.125e+01 | 1.228e-08 | 2767 | 2741 | 1.557e+03 | 1.042e+02 | 2741 | 1.042e+02 | 1.228e-08 | 153 | 7.265e+02 | 0.000e+00 | 4.612e-08 | 2894 | 153 | 51 | 1.699e-12 | 51 | 1.699e-12 | 2716 | 2563 | 0.000e+00 | 2767 | 153 | 0 | 1.228e-08 | 4.612e-08 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |
| 6 | -3 | 0.0060000000 | 0.0224305577 | 0.0233853773 | -1 | 8.293e-03 | 19 | 17 | 3 | 7 | 10 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 0.000e+00 | 2 | worst_case_probability_aggregation | 51 | 1.654e-08 | 0.000e+00 | 51 | 153 | 51 | 255 | 51 | 255 | 153 | 1.047e+01 | 153 | 1.125e+01 | 1.228e-08 | 2767 | 2741 | 1.557e+03 | 1.042e+02 | 2741 | 1.042e+02 | 1.228e-08 | 153 | 7.265e+02 | 0.000e+00 | 4.612e-08 | 2894 | 153 | 51 | 1.699e-12 | 51 | 1.699e-12 | 2716 | 2563 | 0.000e+00 | 2767 | 153 | 0 | 1.228e-08 | 4.612e-08 | finite_domain_raw_symbolic_multiplier_node_rows | luo_mehrotra_worst_case_aggregated_scenario_cuts |

## Interpretation

This is a real master-subproblem cut loop for the ring PST demo: the
master solves over one-hot tap variables and eta, each selected tap
calls the solver-backed Kocuk-style spatial BNB oracle with a dynamic
AT envelope cut loop (`separated_cuts`), Kocuk SEP(M)
cycle-McCormick cuts (`cycle_sep_cuts`), and Kocuk SEP(S)
cycle-SDP cuts (`cycle_sdp_sep_cuts`) before branching. When both
cycle separators are active, the same node solution is separated
against both `M_C^D` and `S_C` and recorded as SEP(M,S)
(`cycle_ms_sep_cuts`) before re-solving. An
Luo-Mehrotra-style single-scenario CGLP cut is added before the next
master solve.
When `scenarios` is greater than one, the same physical ring PST
recourse is copied over finite-support scenario labels and aggregated
through Luo-Mehrotra worst-case probabilities; this exercises the
paper's aggregation row without adding another physical patch.
The CGLP rows now use audited SOCP dual objective rows from solved
spatial leaves; in finite-domain parametric mode each tap gets its
own local one-hot leaf region before the CGLP projection.
Each dual objective row is recorded as a perspective leaf-epigraph
symbolic row of the form eta >= theta_leaf * y_t; this is still not
a raw AC/SOCP constraint multiplier row.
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
In finite-domain local-region mode, raw symbolic multiplier node cuts feed the CGLP
after fixed-tap local-region normalization; `raw_symbolic_node_cuts` counts
those rows and `raw_symbolic_node_gap` audits the raw symbolic value at the
fixed-tap leaf before normalization.
all solver constraints audited at each leaf are also counted in
`raw_inventory_rows`; `raw_unexported_rows` is the explicit backlog
not yet converted into Luo-Mehrotra symbolic multiplier cuts.
The `raw_dual_obj_gap` column audits raw multiplier dual objective reconstruction
against the solver-backed leaf dual objective before any master cut claim.
The trace also exports non-SOC affine recourse rows and SOC conic recourse rows
from the raw solver constraints; `raw_recourse_unexported` is zero only for
this fixed-leaf recourse-row export, not for symbolic master-cut closure.
The PST-dependent balance/loss rows are also exported as finite-domain
`W x >= r - T y` rows; the broader recourse-row export is fixed-leaf evidence,
not yet a complete symbolic master-cut export.
The trace records a CGLP multiplier-certificate residual for those
local-region projections.
It is still PARTIAL because those rows are not yet symbolic parametric multiplier rows
for every PST-dependent AC/SOCP constraint, and the
complete Kocuk/Luo symbolic closure is not implemented even when the
numerical Benders gap is tracked separately from theory closure.
