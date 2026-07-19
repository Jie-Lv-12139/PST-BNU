# Case30 12-Scenario Pure-Transfer Recovery

Status: `PARTIAL`

- Scope: `NEGATIVE_FIXED_BUDGET_PURE_TRANSFER_RECOVERY`
- Retry: `NOT_AUTHORIZED`
- Expected/selected tap: `(1,0) / (1,-1)`
- LB/UB/gap: `7170.905458994 / 7879.689286398 / 8.995073%`
- Algorithm/strict/integrated/certificate: `PARTIAL/PASS/PASS/PASS`
- Selected-tap AC residual/violation: `1.602e-12 / 0`
- Full/reference tap coverage: `9/9 = 100%`
- Partition rounds/baseline/fractional cuts: `1/1/0`
- Partition leaf solves/wall/failures: `67 / 80.712 s / 1`
- Fractional failure: `fractional_reanchor_PARTIAL`
- pOBBT rows/failures/time limits: `2477/10/12`
- Leaf-parametric time limits: `12`
- Total four-core wall time: `7873.606 s`

The run preserves valid strict Luo, integrated Kocuk-Luo, spatial branching,
and physical AC evidence, but the all-scenario exact fractional re-anchor round
accepts no fractional cut. The main path consequently visits all nine pure tap
vectors, reaches the screened `(1,0)` point only after its scenario AC budgets
are exhausted, and returns the earlier physical incumbent `(1,-1)`. This is a
negative scale result, not a closure artifact. The registered budget forbids an
unchanged retry or extra wall time.

The 109.8 MB raw artifact remains local and untracked. Its SHA-256 is
`2dc468bf5ae7baa967371791930cda5891d25f3b7c64045b1fab957a668a5e36`.
