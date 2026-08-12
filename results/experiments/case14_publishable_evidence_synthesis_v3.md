# IEEE 14-Bus Publishable Evidence Synthesis — v3

## Verdict

- Overall status: **COMPLETE_CASE14_PUBLISHABLE_EVIDENCE_WITH_NATIVE_JABR**
- Deliverable completeness: **COMPLETE**
- Metric completeness: **PARTIAL** where listed below
- No manuscript file was modified.

This version preserves the two four-PST comparison groups from v2 and adds
a faithful run of Jabr's own public NESTA IEEE-14 device model. The added
evidence separates native-method behavior from cross-device transfer behavior.

## Native Jabr public IEEE-14 comparison

| Method | I/visits | GO | CC | LC | independent AC objective | LB | gap (%) | AC residual | wall (s) | certificate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Jabr 2025 MISOCP-NLP OA reproduction | 2 | 0 | 2 | 0 | 243.993216593 | NA | NA | 3.943e-10 | 0.163819 | PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE |
| Factorized Kocuk method-M joint-root diagnostic | 12 | 0 | 2 | 0 | 243.993216593 | 243.698282158 | 0.120878 | 3.943e-10 | 28.738722 | PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT |

The two implementations select the same all-generators-on, two-capacitors-on,
inductor-off configuration and the same independently verified AC objective.
Jabr reaches it in two OA iterations on its native model. Method M supplies a
dual-audited joint-root lower bound and a 0.120878% interval, but this is only a
non-PST portability diagnostic and does not carry the strict Luo/CGLP/OBBT certificate.

## Native-versus-transfer diagnosis

| Setting | Jabr result | Method-M / reference result | Defensible interpretation |
|---|---|---|---|
| Native NESTA IEEE-14 generator/shunt model | 2 OA iterations; AC-feasible objective 243.993216593 | Same device configuration and AC objective; 0.120878% joint-root interval | Jabr reproduction is healthy and efficient on its native problem |
| Frozen meshed IEEE-14, 4 PST × 13 taps | Structural OA transfer: 20 selected taps, 0 AC-feasible subproblems | Strict M and 3600-s exact AC-MIQCP both return AC-feasible objective 3259.303307155 | Failure is a device/model-transfer limitation, not evidence that Jabr's native algorithm fails |

## Corrected interpretation

The faithful public NESTA IEEE-14 reproduction reaches Jabr's reported rounded configuration and objective in two OA iterations and passes an independent original-AC audit. Therefore the earlier 0-of-20 PST outcome diagnoses a cross-device structural-transfer limitation: generator/shunt OA behavior cannot be assumed to transfer to four zero-cost phase-shifter decisions. It is not evidence against Jabr's native formulation or solver.

## Paper-usable conclusion

Across the frozen four-PST comparison, method M retains a narrow AC-consistency and certificate-transparency advantage over the Chowdhury and Jabr structural transfers, while exact AC-MIQCP matches its AC objective and supplies the stronger lower bound. On Jabr's own public NESTA IEEE-14 generator/shunt model, however, the faithful MISOCP-NLP OA reproduction is AC-consistent, reaches the published rounded solution in two iterations, and is much more efficient than the method-M portability diagnostic. The combined evidence supports a model-scope conclusion: method M is robust on the preregistered PST instance, whereas Jabr is strong on its native device class; neither result establishes general speed or global-optimality superiority.

## Supported claim boundary

- AC-consistency advantage of method M over the two disclosed PST transfers on the one frozen four-PST instance
- independent agreement of Jabr OA and method M on the one native public NESTA IEEE-14 device configuration and AC objective
- healthy faithful Jabr reproduction on its native IEEE-14 model
- dual-audited 0.120878% method-M joint-root interval on the native public diagnostic
- stronger lower bound from the 3600-second exact AC-MIQCP on the frozen four-PST instance
- explicit separation of native-method validity from cross-device transfer compatibility

## Claims not supported

- a claim that Jabr's native algorithm fails
- speed superiority of method M over Jabr or MIQCP
- global discrete optimality of any open-interval or heuristic row
- strict Luo/CGLP/parametric-OBBT certification for generator/shunt decisions
- economic superiority of method M over the extended exact AC-MIQCP
- population-level superiority beyond the frozen PST scenario or the single native Jabr public case

## Explicit PARTIAL items

- **PARTIAL_NONZERO_INTERVAL — method M global discrete optimality:** 27.0511112% reported interval in the fresh extended run
- **PARTIAL_NONZERO_INTERVAL — extended AC-MIQCP global discrete optimality:** 21.6321269% reported interval after 3600 seconds
- **PARTIAL_AC_INFEASIBLE — Chowdhury selected-tap AC state errors:** no feasible original-AC state exists at the selected tap
- **PARTIAL_NO_OA_INCUMBENT — Jabr OA incumbent, OAG, and AC state errors:** 0 of 20 fixed-tap original-AC subproblems were feasible
- **PARTIAL_STRUCTURAL_ADAPTATION — Jabr source reproduction fidelity:** device and multiplier/solver mappings are not verbatim
- **PARTIAL_NOT_EXPOSED_BY_SOLVER — exact MIQCP distinct complete tap visits:** 217232 nodes and 5 incumbents are reported without relabeling them as tap visits
- **PARTIAL_NO_MATERIAL_IMPROVEMENT — root conflict finite-budget performance advantage:** LB delta -0.0093577 and gap delta +0.0002704 percentage points against the matched 600-second no-conflict control
- **PARTIAL_SINGLE_FROZEN_INSTANCE — population-level generalization:** all primary claims are limited to one preregistered stress scenario
- **PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE — native Jabr global discrete optimality:** Algorithm 1 stops at the first non-improving feasible fixed-integer NLP
- **PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT — method-M strict certificate on native Jabr device semantics:** joint-root interval 0.120878%; strict PST certificate is not applicable
- **PARTIAL_SINGLE_NATIVE_PUBLIC_INSTANCE — native Jabr public-suite generalization:** only NESTA IEEE-14 was run faithfully in this extension

## Provenance

- `prior_synthesis`: `results/experiments/case14_publishable_evidence_synthesis_v2.json`, SHA-256 `6d5853ee77fbd5afa727edb622a71015407b4adac9436980fd329909e53ba836`
- `native_jabr_public_comparison`: `results/experiments/jabr_nesta_case14_table_v_style_v1.json`, SHA-256 `4a6c389559b1beb1f57054cd0417bdc8917288c05c189ab313eb6364425b6a7f`
- `pst_jabr_transfer_comparison`: `results/experiments/case14_jabr_extended_comparison_v1.json`, SHA-256 `a4ead3601b87b09bd1064317205130725cebad41f4e8c8c4fa0f7e82a3dcbebc`

- This JSON SHA-256: `265cde35690a1b71895a15bb96eb88d90b4fc4d7af26b48d02b09487392af31c`
