# case30 Four-PST Leaf-Parametric Strength Gate

Gate status: `FAIL`

Decision: `BLOCK_FORMAL_CASE30_B5_G3`

## Immutable Input

- PGLib-OPF: `v23.07`
- source SHA-256: `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`
- PST branches: `(0, 17, 26, 4)`
- every PST on a cycle: `True`
- tap domain per PST: `(-6, ..., 6)`
- direct tap cost: `0.0`
- code commit: `4fd7439`

## Bounded Protocol

- one nominal scenario at zero tap `(0, 0, 0, 0)`
- M oracle with at most `7` spatial nodes
- oracle wall budget: `60 s`
- continuation fraction: `0.5`
- leaf-parametric fraction: `0.25`
- artificial complete-recourse penalty: `1e6`

## Result

- spatial oracle: `PASS`, LB/UB `8208.514738922415 / 8208.515471225459`
- all-y leaf bundle: `PASS`, `3/3` leaves, `2` artificial leaves
- leaf failures/timeouts/refinements: `0 / 0 / 0`
- maximum absolute/relative dual gap: `1.076e-7 / 1.517e-11`
- selected leaf-CGLP value: `6786.950364316839`
- selected closure loss from the spatial LB: `1421.564374605576`
- scenario floor: `3303.6355356434224`
- exact minimum of the affine CGLP cut over the four product-simplex blocks:
  `-38226.1923156109`
- cut minimum minus floor: `-41529.82785125432`

## Decision

The certificate machinery is complete and numerically clean, so more runtime
cannot fix this gate. The missing strength is structural: fixed-tap OBBT made
the Kocuk leaves strong, while the all-y leaf model legally omitted those
constant incumbent bounds. The 5-scenario/300-second case30 run, B5, and G3 are
blocked until selective node-local parametric OBBT restores both selected-point
closure and cross-device product-simplex strength.
