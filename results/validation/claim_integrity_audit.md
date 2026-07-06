# Claim Integrity Audit

Status: PASS

## Material Passport

- artifact_type: `claim_registry_audit`
- manuscript_gate: `partial_pre_manuscript_only`
- verification_status: `ANALYZED`

## Claim Registry

| claim_id | type | evidence_status | allowed | evidence |
| --- | --- | --- | --- | --- |
| toy_theory_cut_validity | positive_result | PASS | True | `results/validation/toy_validation.md` |
| pst_master_subproblem_bridge | positive_result | PASS | True | `results/validation/pst_bridge_validation.md` |
| case54_ac_smoke | positive_result | PASS | True | `results/validation/case54_ac_smoke.md` |
| siting_sizing_capacity_gate | positive_result | PASS | True | `results/validation/pst_siting_validation.md` |
| finite_decomposition_exactness | positive_result | PASS | True | `results/validation/decomposition_benchmark.md` |
| not_submission_ready | limitation | ANALYZED | False | `results/validation/trans_readiness_audit.md` |

## Scope

This audit verifies internal project evidence bindings for claims that
may later enter a manuscript. It is not a substitute for a final
reference-by-reference WebSearch audit of a completed paper draft.
