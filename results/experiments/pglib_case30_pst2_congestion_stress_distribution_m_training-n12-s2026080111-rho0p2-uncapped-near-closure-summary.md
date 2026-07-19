# Case30 Uncapped Near-Closure Result

- status: `PARTIAL`
- best/expected tap: `(1,0) / (1,0)`
- strict Luo: `PASS`
- integrated Kocuk-Luo: `PARTIAL`
- branching certificate: `PARTIAL`
- selected-tap AC physics: `PASS`
- LB/UB: `7879.670530239 / 7879.672569590`
- relative gap: `2.588e-7`
- iterations: `8`
- wall time: `1187.438 s`

The objective and tap selection are numerically closed, but three pOBBT tasks,
one fractional dual-gap certificate, and one certificate spatial tree remain
incomplete. Eight taps received full oracles and the ninth was used as a pure
reference. This is therefore neither complete closure nor non-enumerative
scalability evidence.
