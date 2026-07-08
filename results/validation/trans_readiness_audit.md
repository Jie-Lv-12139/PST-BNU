# Trans Readiness Audit

## Material Passport

- artifact_type: `validation_report`
- scope: `theory_to_pst_numerical_closure`
- verification_status: `ANALYZED`
- verdict: `not_ready_for_trans_submission`

## Evidence Matrix

| requirement | state | blocking | evidence_status | evidence |
| --- | --- | --- | --- | --- |
| Toy recourse cut validity | proved | True | PASS | `results/validation/toy_validation.md` |
| Parametric OBBT dual cut generation | proved | True | PASS | `results/validation/parametric_obbt_validation.md` |
| Luo-Mehrotra leaf CGLP aggregation | proved | True | PASS | `results/validation/luo_mehrotra_decomposition.md` |
| Luo-Mehrotra node dual status audit | proved | True | PASS | `results/validation/luo_mehrotra_decomposition.md` |
| Master-tap/subproblem bridge | proved | True | PASS | `results/validation/pst_bridge_validation.md` |
| Two-bus near-AC tap optimization | proved | True | PASS | `results/validation/ac_pf_tap_validation.md` |
| Small ring AC PST nonzero tap | proved | True | PASS | `results/validation/ring_ac_pst_validation.md` |
| Ring PST Benders master-cut loop | partial | True | PARTIAL | `results/validation/ring_benders_decomposition.md` |
| 54-node data provenance and parser | proved | True | PASS | `results/validation/case54_inventory.md` |
| 54-node near-AC tap smoke | partial | True | PASS | `results/validation/case54_ac_smoke.md` |
| 54-node BIM/SOCP master tap sweep | partial | True | PASS | `results/validation/bim_socp_tap_sweep.md` |
| 54-node near-AC load stress sweep | partial | True | PASS | `results/validation/case54_load_stress.md` |
| PST siting/sizing capacity gate | partial | True | PASS | `results/validation/pst_siting_validation.md` |
| 54-node BIM/SOCP siting-sizing bridge | partial | True | PASS | `results/validation/bim_socp_siting_sizing.md` |
| BIM/SOCP siting-sizing load stress sweep | partial | True | PASS | `results/validation/bim_socp_siting_sizing_stress.md` |
| BIM/SOCP siting-sizing lower-bound audit | partial | True | PASS | `results/validation/bim_socp_siting_sizing_lower_bound.md` |
| BIM/SOCP siting-sizing lower-bound load stress sweep | partial | True | PASS | `results/validation/bim_socp_siting_sizing_lower_bound_stress.md` |
| BIM/SOCP lower-bound finite master loop | partial | True | PASS | `results/validation/bim_socp_finite_master_loop.md` |
| BIM/SOCP finite master loop load stress sweep | partial | True | PASS | `results/validation/bim_socp_finite_master_loop_stress.md` |
| BIM/SOCP finite master loop domain scaling | partial | True | PASS | `results/validation/bim_socp_finite_master_loop_domain_scaling.md` |
| BIM/SOCP loss-weighted finite master loop | partial | True | PASS | `results/validation/bim_socp_loss_weighted_master_loop.md` |
| BIM/SOCP loss-weighted load stress sweep | partial | True | PASS | `results/validation/bim_socp_loss_weighted_load_stress.md` |
| PST siting/sizing load stress sweep | partial | True | PASS | `results/validation/pst_siting_stress.md` |
| Full near-AC decomposition benchmark | partial | True | PASS | `results/validation/decomposition_benchmark.md` |
| Decomposition load stress sweep | partial | True | PASS | `results/validation/decomposition_stress.md` |
| Kocuk SOCP branch-and-cut migration map | partial | True | PASS | `results/validation/kocuk_migration_audit.md` |
| Conic solver availability gate | partial | True | PASS | `results/validation/conic_solver_availability.md` |
| Edge-SOC solver-backed node smoke | partial | True | PASS | `results/validation/edge_soc_socp_node.md` |
| Network lifted Edge-SOC solver smoke | partial | True | PASS | `results/validation/network_socp_projection.md` |
| Fixed-tap BIM/SOCP feasibility smoke | partial | True | PASS | `results/validation/bim_socp_feasibility.md` |
| BIM/SOCP voltage objective lower-bound audit | partial | True | PASS | `results/validation/bim_socp_lower_bound.md` |
| BIM/SOCP lifted AC diagnostic | partial | True | PASS | `results/validation/socp_diagnostics.md` |
| Kocuk spatial branching kernel | partial | True | PASS | `results/validation/spatial_branching_probe.md` |
| Spatial tree leaf coverage certificate | partial | True | PASS | `results/validation/spatial_tree_coverage.md` |
| Leaf AT/EC envelope input validity | partial | True | PASS | `results/validation/leaf_envelope_validity.md` |
| Sampled AT envelope construction | partial | True | PASS | `results/validation/at_envelope_sampling.md` |
| Dense AT envelope stress sweep | partial | True | PASS | `results/validation/at_envelope_dense.md` |
| Analytic AT envelope candidate audit | partial | True | PASS | `results/validation/at_envelope_analytic.md` |
| Sampled Edge-SOC leaf diagnostics | partial | True | ANALYZED | `results/validation/edge_soc_sampling.md` |
| Edge-SOC separating cut sanity | partial | True | PASS | `results/validation/edge_soc_cut_sanity.md` |
| Sampled Edge-SOC cut loop closure | partial | True | PASS | `results/validation/edge_soc_cut_loop.md` |
| Analytic Edge-SOC box worst-point cuts | partial | True | PASS | `results/validation/edge_soc_box_cuts.md` |
| Edge-SOC cut-loop validity audit | partial | True | PASS | `results/validation/edge_soc_cut_validity.md` |
| Edge-SOC leaf-box vertex coverage | partial | True | PASS | `results/validation/edge_soc_vertex_coverage.md` |
| Edge-SOC LP vertex gap audit | partial | True | LIMIT | `results/validation/edge_soc_lp_audit.md` |
| Edge-SOC LP vertex strengthening loop | partial | True | IMPROVED | `results/validation/edge_soc_lp_strengthening.md` |
| Edge-SOC LP batch strengthening loop | partial | True | IMPROVED | `results/validation/edge_soc_lp_batch.md` |
| Edge-SOC LP node-bound audit | partial | True | PASS | `results/validation/edge_soc_node_bound.md` |
| Edge-SOC conic support gap audit | partial | True | PASS | `results/validation/edge_soc_conic_gap.md` |
| Edge-SOC conic support sweep | partial | True | PASS | `results/validation/edge_soc_conic_sweep.md` |
| Leaf relaxation evidence bundle | partial | True | PASS | `results/validation/leaf_relaxation_bundle.md` |
| Leaf relaxation cut pool export | partial | True | PASS | `results/validation/leaf_cut_pool.md` |
| Leaf cut pool descriptor audit | partial | True | PASS | `results/validation/leaf_cut_pool_audit.md` |
| Leaf cut pool LP attachment audit | partial | True | PASS | `results/validation/leaf_cut_pool_lp_attachment.md` |
| Descriptor separation callback step | partial | True | IMPROVED | `results/validation/descriptor_separation_step.md` |
| Baseline, scalability, and ablation benchmark | partial | True | PASS | `results/validation/case54_benchmarks.md` |
| Repeated case54 benchmark timing | partial | True | PASS | `results/validation/case54_repeat_timing.md` |
| Manuscript claim/reference integrity gate | partial | True | PASS | `results/validation/claim_integrity_audit.md` |

## Blocking Gaps

- **Ring PST Benders master-cut loop:** One-hot tap master and eta are connected to the solver-backed spatial BNB oracle with Kocuk Type-1 edge-minor EC rows, detected oriented simple-cycle callback scheduling, supported SDP-cycle family scheduling, the unified all-simple-cycle Kocuk scheduler fields, all-simple-cycle SEP(M) McCormick cuts, optional all-simple-cycle SEP(M_C^D) discretized cuts, all-simple-cycle SEP(S) SDP cuts, combined SEP(M,S) cuts, optional optimization-based OBBT, optional dual-based OBBT row reuse, and a dynamic AT envelope cut loop; the active ring validation report now requires the Benders-driving second-stage scenario oracles themselves to solve at least three spatial BNB nodes under KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY, not only a sidecar fixed-tap branching certificate. A 4-bus ring solver-backed callback-policy test now schedules the length-4 simple-cycle family and separates SEP(M)/SEP(S), a chorded 4-bus meshed callback-policy test schedules two triangular cycles plus one four-cycle under `kocuk_cycle_topology_scope: KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER`, and the fixed-tap AC upper-bound solve supports the general RingACCase non-slack state dimension. The numerical Benders gap closes through selected-tap and master-selected tap-set BNU raw symbolic multiplier node rows projected by the Luo-Mehrotra scenario-node CGLP, with `strict_luo_decomposition_status: PASS`, BNU tap-domain, leaf-union, and spatial-partition audits, `second_stage_oracle_min_solved_nodes: 3`, `second_stage_scenario_kocuk_status: PASS` over every finite-support scenario oracle, `second_stage_branching_certificate_status: PASS` for a multi-node callback-policy Kocuk spatial BNB certificate on the reported nonzero tap, `master_solver_backed_cut_status: PASS` over every cut enforced by the master, `fixed_leaf_symbolic_multiplier_closure_status: PASS` over every active master cut's raw affine/SOC row ledger, `raw_multiplier_row_ledger_closure_status: PASS` over every active cut's PST-parametric/non-SOC-affine/SOC-conic multiplier-row ledger, `scenario_raw_multiplier_row_ledger_status: PASS` over every finite-support scenario CGLP cut's raw multiplier-row ledger, and `complement_floor_certificate_status: PASS` over every complement-floor BNU cut's extra CGLP certificate row in every finite-support scenario. However the integrated active closure is deliberately rejected: `integrated_benders_kocuk_luo_status: MASTER_VISITED_ALL_TAPS` and `active_ring_kocuk_luo_solver_backed_closure_status: INTEGRATED_KOCUK_LUO_GATE_FAIL` record that the current valid multi-node cut pool closes only after the master has visited the full tap domain. Selected-tap raw rows that would cut off the incumbent feasible upper bound are capped at the incumbent one-hot point before insertion, and the trace keeps direct rejection of any fallback row mode or source, a scenario-node CGLP multiplier-certificate residual, iteration/final-master cut-row slack/violation audits confirming `eta >= cut(y)` enforcement, and final-master one-hot/eta fields identifying the lower-bound master solution. The optional finite-domain BNU audit sidecar remains separate from the active no-selector path, so tap-domain coverage is audited without replacing the selected-tap and master-selected tap-set cuts that drive the master. Raw PST balance/loss dual rows, raw PST symbolic master-row candidates, raw affine symbolic constant-row candidates, raw conic symbolic support-row candidates, and leaf-level raw symbolic multiplier node cuts are audited with objective reconstruction; the raw multiplier-row ledger now counts covered and uncovered raw PST-parametric, non-SOC affine, and SOC/conic source rows before the active gap gate can pass; the scenario raw multiplier-row ledger repeats that gate for every load-scaled finite-support recourse scenario before Luo-Mehrotra worst-case aggregation; the complement-floor certificate row gate prevents unvisited tap coverage from being accepted without the extra CGLP certificate row; raw_symbolic_coverage records fixed-leaf raw AC/SOCP solver-row export coverage before node-row assembly, and raw_symbolic_source/projected/replaced/unaccounted rows audit the row-level projection ledger before CGLP projection. Finite-support scenario cuts are aggregated through the Luo-Mehrotra worst-case probability LP over load-scaled ring PST recourse scenarios, but arbitrary non-RingACCase Kocuk callbacks, every AC/SOCP multiplier row, and non-enumerative active closure are not yet represented in a complete symbolic multiplier-row master-cut system.
- **54-node near-AC tap smoke:** Large-case AC residual closes, but this is smoke-scale validation.
- **54-node BIM/SOCP master tap sweep:** Finite tap master calls solver-backed BIM/SOCP subproblems and matches the near-AC best tap.
- **54-node near-AC load stress sweep:** Tap optimization converges across load scales; external cases remain open.
- **PST siting/sizing capacity gate:** Finite site/size/tap master filters branch PST MVA violations.
- **54-node BIM/SOCP siting-sizing bridge:** Small-domain site/size/tap master calls solver-backed BIM/SOCP subproblems and matches near-AC selection.
- **BIM/SOCP siting-sizing load stress sweep:** Solver-backed site/size/tap bridge aligns with near-AC selection across load scales.
- **BIM/SOCP siting-sizing lower-bound audit:** Small-domain site/size/tap BIM/SOCP voltage-square optima lower-bound near-AC lifted candidate objectives.
- **BIM/SOCP siting-sizing lower-bound load stress sweep:** Small-domain BIM/SOCP lower-bound relation survives 54-node load-scale stress scenarios.
- **BIM/SOCP lower-bound finite master loop:** Finite master loop ordered by BIM/SOCP lower bounds matches the near-AC surrogate optimum while exposing weak pruning.
- **BIM/SOCP finite master loop load stress sweep:** Lower-bound finite master loop closes across 54-node load-scale scenarios while pruning remains weak.
- **BIM/SOCP finite master loop domain scaling:** Lower-bound finite master loop closes for 54-node site limits 2, 3, and 6 while pruning remains weak.
- **BIM/SOCP loss-weighted finite master loop:** Scaled real-loss terms strengthen the BIM/SOCP lower bound enough to prune candidates on the 54-node finite domain.
- **BIM/SOCP loss-weighted load stress sweep:** Loss-weighted lower-bound pruning survives 54-node load stress under explicit numerical tolerance.
- **PST siting/sizing load stress sweep:** Joint site/size/tap optimization is rerun across load scales.
- **Full near-AC decomposition benchmark:** Finite master/subproblem trace matches exhaustive enumeration; still needs strong branch-and-cut cuts.
- **Decomposition load stress sweep:** Finite decomposition trace matches exhaustive enumeration across load scales.
- **Kocuk SOCP branch-and-cut migration map:** Upstream PST/SOCP/spatial-B&C components are mapped; solver-backed strong cuts are not ported.
- **Conic solver availability gate:** Current solver-backed SOCP closure requires an available conic-capable dependency path.
- **Edge-SOC solver-backed node smoke:** Clarabel solves local Edge-SOC SOCP boxes; full network SOCP closure remains open.
- **Network lifted Edge-SOC solver smoke:** Shared-voltage network Edge-SOC projection solves; OPF/SOCP lower-bound proof remains open.
- **Fixed-tap BIM/SOCP feasibility smoke:** Power-balance BIM/SOCP fixed-tap subproblem solves; optimization lower-bound closure remains open.
- **BIM/SOCP voltage objective lower-bound audit:** Fixed-tap BIM/SOCP voltage-square optima lower-bound near-AC lifted voltage objectives on the 54-node tap domain.
- **BIM/SOCP lifted AC diagnostic:** AC voltage states satisfy lifted edge-SOC checks; no SOCP lower-bound proof yet.
- **Kocuk spatial branching kernel:** Branch rule and immutable box split are ported; no SOCP node lower bounds yet.
- **Spatial tree leaf coverage certificate:** Leaf boxes cover the constant parent box; no SOCP leaf relaxation proof yet.
- **Leaf AT/EC envelope input validity:** Leaf bounds are safe for local AT/EC recomputation; cuts are not implemented yet.
- **Sampled AT envelope construction:** Local arctangent envelope planes pass sampled checks; no SOCP node dual cuts yet.
- **Dense AT envelope stress sweep:** Arctangent envelope planes pass a denser grid on all case54 leaf boxes.
- **Analytic AT envelope candidate audit:** AT planes pass finite corner and stationary-point candidate checks.
- **Sampled Edge-SOC leaf diagnostics:** Leaf boxes are sampled for SOC violations; edge cuts are not implemented yet.
- **Edge-SOC separating cut sanity:** A separating plane is validated on samples; it is not solver-integrated yet.
- **Sampled Edge-SOC cut loop closure:** A finite sampled separation loop closes; full solver integration remains open.
- **Analytic Edge-SOC box worst-point cuts:** Per-box analytic worst points are cut closed; node lower bounds remain open.
- **Edge-SOC cut-loop validity audit:** Generated cuts are source-separating and sampled-valid on rank-one AC points.
- **Edge-SOC leaf-box vertex coverage:** All finite leaf-edge box vertices are cut closed; solver lower bounds remain open.
- **Edge-SOC LP vertex gap audit:** LP-relaxation vertices still expose residual after current cuts.
- **Edge-SOC LP vertex strengthening loop:** Finite LP-vertex separation reduces but does not close the residual gap.
- **Edge-SOC LP batch strengthening loop:** Per-box LP-vertex separation lowers the finite residual gap further.
- **Edge-SOC LP node-bound audit:** Batch cuts improve a finite LP lower-bound surrogate; no conic solver proof yet.
- **Edge-SOC conic support gap audit:** Strengthened LP bound nearly reaches an analytic local Edge-SOC support bound.
- **Edge-SOC conic support sweep:** All case54 leaf-edge boxes close against local analytic support bounds.
- **Leaf relaxation evidence bundle:** Coverage, analytic AT, and Edge-SOC local gates pass together.
- **Leaf relaxation cut pool export:** Validated AT and Edge-SOC cuts are exported as solver-neutral descriptors.
- **Leaf cut pool descriptor audit:** Exported cut descriptors pass sign and feasible-point checks.
- **Leaf cut pool LP attachment audit:** Descriptor-attached LP closes a diagnostic support bound; full residual closure remains open.
- **Descriptor separation callback step:** One solver-neutral separation step lowers the maximum LP residual; full closure remains open.
- **Baseline, scalability, and ablation benchmark:** Has no-PST, fixed-site, ablation, and site-limit scaling rows; needs broader cases and repeat timing.
- **Repeated case54 benchmark timing:** Repeated runs show objective stability; broader external cases remain open.
- **Manuscript claim/reference integrity gate:** Pre-manuscript claim registry binds internal claims to PASS reports; final draft still needs reference audit.

## Interpretation

The current evidence is strong enough to justify continuing the
algorithmic path, but not strong enough to claim Transactions-level
submission readiness. Numerical PASS reports are treated as authoritative
within their scoped experiments; smoke tests remain partial evidence.
