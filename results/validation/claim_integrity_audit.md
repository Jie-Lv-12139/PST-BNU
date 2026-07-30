# Claim Integrity Audit

Status: PASS

## Material Passport

- artifact_type: `claim_registry_audit`
- manuscript_gate: `revision3_technical_claims_verified__submission_metadata_pending`
- verification_status: `ANALYZED`

## Claim Registry

| claim_id | type | required | accepted | evidence_status | allowed | evidence |
| --- | --- | --- | --- | --- | --- | --- |
| theory_mainline_complete | positive_result | True | True | PASS | True | `results/validation/theory_mainline_pst_closure.md` |
| case14_deterministic_exact | positive_result | True | True | PASS | True | `results/experiments/pglib_case14_pst4_matched_cut_transfer_matrix_order2-face3-i19-r6-certificate-core4-native-current-3600s.json` |
| case14_robust_complete | positive_result | True | True | PASS | True | `results/experiments/pglib_case14_pst4_comparators_transfer-multiscenario3-combined-certificate-core4.json` |
| case57_deterministic_requested_epsilon | positive_result | True | True | PASS | True | `results/experiments/pglib_case57_pst4_comparators_case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json` |
| case57_robust_requested_epsilon | positive_result | True | True | PASS | True | `results/experiments/pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json` |
| case30_realistic_range_core | positive_result | True | True | true | True | `results/experiments/case30_13tap_publication_evidence_final_v1.json` |
| case30_physical_mechanism | positive_result | True | True | PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM | True | `results/experiments/case30_13tap_profile_a_physical_mechanism_v1.json` |
| transfer_ablation | positive_result | True | True | PASS | True | `results/experiments/pglib_case14_pst4_pure_transfer_ablation.json` |
| case14_four_pst_13_position_partial | limitation | True | True | PARTIAL_CASE14_RESTORATION_M_NO_GO | True | `results/experiments/case14_13tap_zero_infeasible_restoration_deterministic_m_v1.json` |
| case118_partial | limitation | True | True | PARTIAL_TRAINING_ONLY_NOT_CLOSURE | True | `results/experiments/case118_full13_m_trajectory_gate_v1.json` |
| case30_b2_partial | limitation | True | True | PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2_NUMERIC_ERROR | True | `results/experiments/case30_13tap_profile_a_b2_v1.json` |
| submission_metadata_pending | pending_user | False | True | false | False | `results/experiments/tpwrs_reproducibility_manifest_v2.json` |

## Manuscript Boundary Audit

- PASS: required PARTIAL boundaries are present and no prohibited completion claim was found.

## Scope

This audit binds the Revision-3 technical claims to immutable local
artifacts and checks the manuscript's principal PASS/PARTIAL boundaries.
It deliberately does not promote the case14 four-PST 13-position row,
case118, or independent case30 B2 path to closure. Public-release and
author metadata remain outside this technical gate.
