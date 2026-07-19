# Case30 Frozen 12-Scenario Two-Iteration Gate

- status: `PARTIAL`
- scope: bounded transfer gate, not closure
- strict Luo: `PASS`
- integrated Kocuk-Luo: `PASS`
- branching certificate: `PASS`
- selected-tap AC physics: `PASS`
- termination: `iteration_limit`
- evaluated taps: `(0,0)`, `(1,-1)` of 9
- next master tap: `(-1,1)`, not yet evaluated
- LB/UB: `6131.859943879 / 7879.689286398`
- relative gap: `22.181450%`
- wall time: `572.418 s`

The master moved to unseen tap vectors and both iteration bounds improved, but
the fixed pOBBT sub-budget was too short: all 12 pools timed out and two
near-deadline retries remained failed. The fractional re-anchor family stopped
after 33 solves and admitted no complete family. This artifact therefore does
not claim closure or scalable non-enumerative behavior.
