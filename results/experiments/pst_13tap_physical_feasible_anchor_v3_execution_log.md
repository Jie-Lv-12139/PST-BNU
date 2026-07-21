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
- Transfer pilot status: `NOT RUN`.
- Heavy M status: `NOT AUTHORIZED`.
- B2 and finalizer status: `NOT AUTHORIZED`.

## V2 Reporting Erratum

The V2 result artifact's `solver_configuration.partition_reference_max_rounds`
field is `6`, but the actual pilot call read the pilot-specific registered value
`1`. The discrepancy came from report merge order: the heavy/theory default was
serialized after the pilot configuration. It did not change the solver call,
the two evaluated taps, any cut count, or the `NO_GO` decision. V3 removes this
ambiguity by using and reporting one asserted effective-configuration object.

This branch remains `PREREGISTERED / NOT RUN`. No physical closure or transfer
activation claim is made before the frozen pilot is executed and audited.
