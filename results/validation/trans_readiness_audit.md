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
| Ring PST Benders master-cut loop | proved | True | COMPLETE | `results/validation/ring_benders_decomposition.md` |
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
| Meshed active Kocuk-Luo topology gate | complete | True | PASS | `results/experiments/meshed_topology_gate.md` |
| PGLib standard physical comparator gate | complete | True | PASS | `results/experiments/pglib_case5_comparators.md` |
| PGLib case14 exactness comparator gate | complete | True | PASS | `results/experiments/pglib_case14_comparators.md` |
| PGLib two-PST correctness gate | complete | True | PASS | `results/experiments/pglib_case5_pst2_comparators.md` |
| PGLib case30 budgeted pilot | partial | True | PARTIAL | `results/experiments/pglib_case30_pst2_comparators_pilot.md` |
| PGLib case30 referenced B5 anytime gate | partial | True | PARTIAL | `results/experiments/pglib_case30_pst2_comparators_referenced-b5.md` |
| PGLib case30 budgeted B1 truth audit | partial | True | PARTIAL | `results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.md` |
| PGLib case30 B1 candidate refinement | partial | True | PARTIAL | `results/experiments/pglib_case30_pst2_truth_refinement_300s.md` |
| Baseline, scalability, and ablation benchmark | partial | True | PASS | `results/validation/case54_benchmarks.md` |
| Repeated case54 benchmark timing | partial | True | PASS | `results/validation/case54_repeat_timing.md` |
| Manuscript claim/reference integrity gate | partial | True | PASS | `results/validation/claim_integrity_audit.md` |

## Blocking Gaps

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
- **PGLib case30 budgeted pilot:** The configured 300 s feasible-incumbent placement pilot selects cycle branches (0, 17) and remains non-global. B0 reuses that physically audited baseline with B0 UB 8208.515471225433 and B0 LB 8198.369446346713. B2 uses selector width 6 versus analytical domain 9, with B2 LB 6662.150917039288, B2 UB 8208.515471225433, and B2 gap 18.838541 percent. The artifact is PARTIAL with no B1 truth, no nonzero-tap claim, and negative scale evidence; strict case30 exactness remains blocking.
- **PGLib case30 referenced B5 anytime gate:** The factorized root-only B5 path evaluates six tap vectors and selects nonzero feasible tap (1,-1), with AC UB 8013.706667091434, LB 6658.844322714258, and gap 16.906812 percent. AC balance residual is 5.288e-13 and limit violation is zero. 12 of 984 node OBBT solves fail numerically and retain their original valid bounds. The artifact is PARTIAL anytime evidence, not case30 tap truth or scale closure.
- **PGLib case30 budgeted B1 truth audit:** The exhaustive nine-tap AC audit records physically valid incumbents for every tap. Best feasible tap is (1,-1), with UB 8013.706667091434, global LB 7997.908006444755, and gap 0.197145 percent versus the declared 0.1 percent threshold. Top-level truth remains null. Bounds exclude six taps and leave only the three (+1,*) candidates for targeted refinement.
- **PGLib case30 B1 candidate refinement:** The 300 s refinement reruns only the three surviving (+1,*) taps and reuses six valid parent lower bounds. Best feasible tap remains (1,-1), with full-domain UB 8013.706667091434 and LB 8003.141655940064, so gap falls to 0.131837 percent. This remains above the declared 0.1 percent objective threshold; all three (+1,*) taps also remain strict identity survivors. Certified truth is null and exactness blocks.
- **Baseline, scalability, and ablation benchmark:** Has no-PST, fixed-site, ablation, and site-limit scaling rows; needs broader cases and repeat timing.
- **Repeated case54 benchmark timing:** Repeated runs show objective stability; broader external cases remain open.
- **Manuscript claim/reference integrity gate:** Pre-manuscript claim registry binds internal claims to PASS reports; final draft still needs reference audit.

## Interpretation

The current evidence is strong enough to justify continuing the
algorithmic path, but not strong enough to claim Transactions-level
submission readiness. Numerical PASS reports are treated as authoritative
within their scoped experiments; smoke tests remain partial evidence.
