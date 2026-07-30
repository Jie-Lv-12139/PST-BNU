# Revision 4 Claim Integrity Audit

Status: PASS

## Material Passport

- artifact_type: `claim_registry_audit`
- manuscript_gate: `revision4_case_evidence_verified__submission_metadata_pending`
- verification_status: `VERIFIED`

## Claim registry

| claim_id | type | evidence_status | decision |
| --- | --- | --- | --- |
| case30_realistic_range_core | positive | COMPLETE_CORE | accepted |
| case57_full_rank_requested_epsilon | positive | COMPLETE | accepted |
| case14_full_rank_bridge | limitation | PARTIAL_NO_GO | accepted |
| case118_large_network | limitation | PARTIAL_NO_GO | accepted |
| case30_independent_b2 | limitation | PARTIAL_NUMERIC_ERROR | accepted |

## Boundary audit

- PASS: the full-rank case14 bridge is reported only as `PARTIAL / NO_GO`.
- PASS: the positive case30 and case57 evidence remains unchanged.
- PASS: no universal case14 impossibility, four-independent-PST 13-position closure, broad scale closure, or agreeing B2 is claimed.
- PASS: the evidence matrix no longer authorizes a stale bridge run.
