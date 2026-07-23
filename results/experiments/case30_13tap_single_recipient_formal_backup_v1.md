## Material Passport

- Material ID: `case30-13tap-single-recipient-formal-backup-v1`
- Type: experiment result
- Verification status: `ANALYZED`
- Evidence class: `FORMAL_ATTEMPT_PARTIAL_NOT_CLOSURE`

# Case30 Single-Recipient 14.7% FORMAL Backup

Status: `PARTIAL_FORMAL_M_NO_GO_EARLY_STOP`

The corrected firewalled FORMAL run completed two Luo iterations before an
irreversible hard-gate failure was observed. It selected incumbent tap
`(5,-6)`, with interval `[5985.384228, 7377.643990]` and `18.8713%` gap at the
latest completed checkpoint. This far tap is diagnostic only.

The run accumulated one partition-reference construction failure and two
reference-selection failures. These counts are cumulative, while the
preregistered FORMAL gate requires all of them to equal zero. Continuing the
registered four-hour solve could not produce a FORMAL PASS, so the current
checkpoint was frozen and the process stopped after `308.55 s`.

This result is not closure. Strict Luo, integrated Kocuk--Luo, the final
spatial certificate, sub-1% LB/UB, and independent zero/selected original-AC
audits were not established. Missing dual leaves were zero only at the latest
completed iteration. No TRAIN artifact or Cartesian truth entered the FORMAL
master.

The same failure family occurred in the separately shaped dual-recipient TRAIN
M row. The campaign therefore records a reproduced reference
construction/selection blocker rather than another case-design failure.
