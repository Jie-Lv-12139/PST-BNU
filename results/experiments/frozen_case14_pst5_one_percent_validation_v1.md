# Case14 Five-PST One-Percent Validation

- Status: **PASS_PUBLICATION_BENCHMARK_AT_1PCT / PARTIAL_EPSILON_GLOBAL_M_CLOSURE**
- Network: PGLib v23.07 `pglib_opf_case14_ieee`
- PST cycle branches: `(1, 2, 0, 3, 4)`
- Tap domain: `{-1,0,1}^5`, 243 complete vectors
- Tap cost: `0.0`

## Factorized M Result

- Selected tap: `(-1,-1,1,1,1)`
- Valid LB / AC-feasible UB: `2166.589282701 / 2175.825164252`
- Gap: `0.424477%`
- Full oracle taps: `84/243 = 34.57%`
- Full-oracle plus reference taps: `90/243 = 37.04%`
- Wall: `902.025 s` on four cores
- Strict Luo: **PASS**
- Integrated Kocuk--Luo: **PARTIAL**
- Final spatial certificate: **NOT REACHED**
- Missing dual leaves: `1` due to one leaf-parametric time limit
- AC balance residual / limit violation: `6.763e-11 / 0`
- Active path materialized Cartesian taps: `false`

## Independent Zero-Start MIQCP

- Initial tap: `(0,0,0,0,0)`
- Selected tap: `(-1,-1,1,1,1)`
- LB / objective: `2175.607601994 / 2175.825164253`
- Global solver gap: `9.9991e-5`
- Runtime / process wall: `521.199 / 524.397 s`
- Spatial nodes: `744,905`
- Selector binaries: `15`; Cartesian vectors materialized: `false`
- AC balance residual / limit violation: `3.285e-13 / 0`

The two methods select the same nonzero zero-cost tap. Their AC objectives
differ by `1.573e-9`. The direct run begins from zero tap and is executed only
after the M run, so it is an independent validation result rather than an M
oracle or warm-start source.

## Claim Boundary

This row is positive publication benchmark evidence because M has a valid
solver-backed lower bound, an original-AC feasible nonzero incumbent, a gap
below one percent, strict Luo validity, factorized non-Cartesian execution, and
independent global-solver agreement. It remains **PARTIAL** as an epsilon-global
M closure because one leaf dual and the final integrated spatial certificate
are missing.

Source SHA-256 values:

- M: `fdb8ea18fc3df0db6fb8df8b25ad1b548930d71798166404a632384ba2fbdc44`
- Direct MIQCP: `e1dae0c9f6ebf6e8aec43313b494e292f7d420e46de2997442e68d94c8fc660d`
