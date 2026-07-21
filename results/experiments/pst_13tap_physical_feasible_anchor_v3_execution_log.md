# PST 13-Position Feasible-Anchor V3 Execution Log

## Preregistration

- Branch: `codex/pst-13tap-feasible-anchor-v3`.
- Frozen parent: `61c082f39497384fb0cfe2ecf9b4f04f8819baaf`.
- Registration SHA-256:
  `a800fd186000516d89634191be493e322aa9c50b7ef415601ea1c3f9da66ebc1`.
- Physical model and scenarios: unchanged from the V1/V2 13-position case30
  protocol.
- Algorithmic change: existing Luo zero-tap incumbent initialization before
  returning to the unrestricted factorized master.
- Transfer pilot status: `NO_GO / PARTIAL_FEASIBLE_ANCHOR_TRANSFER_PILOT`.
- Heavy M status: `NOT AUTHORIZED`.
- B2 and finalizer status: `NOT AUTHORIZED`.

## V2 Reporting Erratum

The V2 result artifact's `solver_configuration.partition_reference_max_rounds`
field is `6`, but the actual pilot call read the pilot-specific registered value
`1`. The discrepancy came from report merge order: the heavy/theory default was
serialized after the pilot configuration. It did not change the solver call,
the two evaluated taps, any cut count, or the `NO_GO` decision. V3 removes this
ambiguity by using and reporting one asserted effective-configuration object.

## Transfer Pilot

- The sole preregistered invocation completed normally in
  `1644.6168548339047 s` and wrote a Boolean/hash-only `NO_GO` gate.
- Effective configuration was recorded correctly: zero-first policy,
  `initial_tap_vector=(0,0)`, one partition-reference round, two iterations,
  31 spatial nodes, four one-thread workers, and the unchanged full pure family.
- Evaluated taps were `(0,0)` and `(-3,6)`; the one inherited reference tap was
  `(0,6)`. Combined access was exactly `3/169`, with no Cartesian
  materialization or exhaustive truth use.
- The zero anchor produced a feasible incumbent `8215.306207099226`, strict
  Luo `PASS`, integrated Kocuk-Luo `PASS`, one baseline row, and one native
  Pareto row. This confirms that feasible-anchor ordering reaches the complete
  solver-backed Kocuk/Luo path that V2 missed.
- The second master point `(-3,6)` was scenario-AC-infeasible and received a
  valid no-good row. The final LB was `6048.796213380776`, so the pilot gap was
  `26.37162802095275%`.
- The exact fractional family did not complete. Recorded failures were
  `fractional_reanchor_TIME_LIMIT:congestion_nominal:TIME_LIMIT` and
  `incomplete_reference_family:current_master`; selection failures were zero,
  but ten certified native-selection fallbacks were used. Counts were
  fractional/baseline/Pareto `0/1/1`, versus required `27/>=1/>=2`.
- The accepted transfer row lifted the touched reference `(0,6)` by
  `9685.620804584134`, but none of the 23 unvisited registered targets. Positive
  unvisited coverage, median lift, and maximum lift were all zero.
- Worker, leaf solver, leaf certificate, and leaf timeout counters were zero.
  The zero-first, strict/integrated, baseline, access, LB, unvisited-count,
  nonenumeration, and failure-free leaf/worker gates passed. Fractional,
  Pareto-count, reference-failure/fallback, gap, and all unvisited-lift gates
  failed.
- Pilot artifact SHA-256:
  `d1c3b812582e18ed57033199dc835726d86ae55acf8e57eb1590acc91967aba9`.

The preregistered stop rule freezes V3 at `PARTIAL / NOT COMPLETE`. Heavy M,
B2, and the finalizer remain `NOT AUTHORIZED`; no V3 retry is permitted.
