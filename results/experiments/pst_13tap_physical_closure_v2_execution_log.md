# PST 13-Position Physical Closure V2 Execution Log

## Preregistration

- Branch: `codex/pst-13tap-physical-closure-v2`.
- Frozen parent: `7cb66ba4eb66d8e71306956534f0f8a2e982777d`.
- Physical protocol: unchanged V1 case30, two-PST, 13-position protocol.
- Theory correction: activate the existing full pure partition-transfer
  controls that remained at inactive defaults in V1.
- Transfer pilot status: `NO_GO / PARTIAL_TRANSFER_ACTIVATION_PILOT`.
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

## Transfer pilot attempt PILOT-1

- Authorization: explicit user authorization for one unchanged rerun after the
  report-only serialization fix.
- Frozen protocol hash: `4759f85fda8a50a2437364f3b917bfe784cbd09d45e6cf6092c5b203707b210c`.
- Status: `PARTIAL_TRANSFER_ACTIVATION_PILOT`; gate: `NO_GO`; solver
  termination: `iteration_limit`; wall time: `487.0713297079783 s`.
- The two master points were `(0,6)` and `(-1,6)`. At both points at least one
  scenario returned AC `INFEASIBLE`, so strict Luo installed valid
  `luo_ac_infeasibility_no_good` rows and never reached the feasible-recourse
  path that constructs partition baseline, native Pareto, or exact fractional
  re-anchor rows.
- Lower bound: `6048.796213368589`; no feasible incumbent was produced, so the
  upper bound and relative gap remain undefined. Strict Luo and integrated
  Kocuk-Luo are both `PARTIAL`.
- Combined access was `2/169`, with no Cartesian materialization and no
  exhaustive truth use. Worker, leaf solver, leaf certificate, leaf timeout,
  partition reference, selection, and fallback failure counters were all zero.
- Transfer-family counts were fractional/baseline/Pareto `0/0/0`, not the
  required `27/>=1/>=2`. Across 24 unvisited preregistered targets, positive
  lift coverage, median lift, and maximum lift were all zero.
- Passed gates: bounded access, V1 lower-bound fraction, 24 unvisited targets,
  no Cartesian/exhaustive path, and all failure counters. Failed gates: strict
  Luo, integrated Kocuk-Luo, bounded pilot gap, all three transfer-family
  presence checks, and all three transfer-strength checks.
- Artifact hash: `2a5f552ad65bd9390844b409f896088cba5fdff43b6d543c3851c43cbdeebc9b`.
  The GO-gate artifact records `NO_GO`; therefore heavy M, B2, and the finalizer
  remain `NOT AUTHORIZED`. The preregistered no-retry rule freezes this branch
  at `PARTIAL / NOT COMPLETE`.
