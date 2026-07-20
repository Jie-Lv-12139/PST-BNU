# PST 13-Position Physical Closure V2 Execution Log

## Preregistration

- Branch: `codex/pst-13tap-physical-closure-v2`.
- Frozen parent: `7cb66ba4eb66d8e71306956534f0f8a2e982777d`.
- Physical protocol: unchanged V1 case30, two-PST, 13-position protocol.
- Theory correction: activate the existing full pure partition-transfer
  controls that remained at inactive defaults in V1.
- Transfer pilot status: `NOT RUN`.
- Heavy M status: `NOT AUTHORIZED`.
- B2 and finalizer status: `NOT AUTHORIZED`.

The branch must remain `PARTIAL / NOT COMPLETE` unless every preregistered
pilot, heavy M, physical benefit, independent comparator, and nonenumeration
gate passes.

## Transfer pilot attempt PILOT-0

- Status: `SERIALIZATION_FAILURE_NO_RESULT`.
- The preregistered solver process completed, but the reporter rejected a
  temporary infinite incumbent in the iteration trace under strict
  `allow_nan=False` JSON output.
- No pilot JSON, Markdown, Boolean GO gate, tap, objective, bound, cut-strength
  metric, or authorization artifact was written. Heavy M remains
  `NOT AUTHORIZED`.
- The correction is report-only: recursively encode nonfinite intermediate
  trace values as JSON `null`. Solver inputs, theory controls, scenarios,
  budgets, gates, and stop rules are unchanged.
- No automatic retry is performed. A new invocation requires explicit user
  confirmation and will be logged as `PILOT-1`.
