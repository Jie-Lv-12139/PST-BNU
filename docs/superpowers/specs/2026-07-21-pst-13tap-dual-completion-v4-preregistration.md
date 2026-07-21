# PST 13-Position Dual-Completion V4 Preregistration

## Scope

V4 is a one-shot algorithm-development gate on the unchanged 13-position
physical protocol. The network, four scenarios, two cycle-branch PSTs,
zero tap cost, 2.5-degree step, `[-15,15]`-degree range, TV ambiguity set,
factorized master, Kocuk spatial tree, Luo CGLP, and zero-first initialization
are identical to V3.

## Registered Changes

1. The four independent exact fractional re-anchor scenario pools run
   concurrently under one common outer deadline. Each scenario still reuses
   its existing leaf SOCP workspaces; equations, tolerances, and accepted rows
   are unchanged.
2. When `reference_dual_feasible` returns a certified min-Linf fallback because
   its weighted secondary solve is not certified, the same already-built SOCP
   is queried with `reference_then_linf`. This computes an epsilon-reference-
   maximal row on the source-optimal KKT dual face and then minimizes Linf.
   The baseline is always retained. If recovery is not certified, the original
   globally valid fallback remains and the final family is marked partial.

There is no hybrid master, B2 perspective embedding, surrogate, physical
change, direct tap cost, Cartesian selector materialization, or exhaustive
truth query.

## Pilot

The pilot is limited to two Luo iterations, 1800 seconds, four scenario
workers, one partition-reference round, 31 spatial nodes, and the existing
Gurobi-native ordinary OBBT plus Clarabel Kocuk/leaf/CGLP ownership.

`GO` requires strict Luo and integrated Kocuk-Luo `PASS`; exactly 27
fractional rows; at least one baseline and two Pareto rows; zero reference,
selection, fallback, recovery, leaf, and worker failures; four effective
fractional scenario workers; at most three combined pure-tap touches; gap at
most 20%; at least 95% of the frozen V1 lower bound; and preregistered
unvisited-target lift coverage of at least 60%, median at least 5, maximum at
least 25. Cartesian materialization and exhaustive truth must both remain
false.

One invocation is authorized. `NO_GO` freezes V4 as `PARTIAL / NOT COMPLETE`
and forbids heavy M. `GO` releases only a Boolean/hash gate for one separately
bounded heavy M run; it does not itself establish physical closure.

## Frozen Result

The one authorized pilot completed in `1287.362949 s` and returned `NO_GO`.
The parallel fractional hypothesis passed: four effective scenario workers
completed exactly 27 fractional rows. Those rows positively lifted `19/23`
unvisited registered targets (`82.61%`), with median lift `3639.354` and maximum
lift `26550.915`. Strict Luo, integrated Kocuk-Luo, all leaf/worker checks,
`3/169` combined access, and both nonenumeration checks passed.

Native fallback recovery also worked where applicable: seven weak valid rows
were retried and all seven recovered on the source-optimal Pareto face, leaving
zero fallbacks and zero recovery failures. The native family nevertheless
remained incomplete because two selections failed before a valid fallback was
available, both at `scaling_min_linf_not_solved`. Consequently no complete
Pareto master family was admitted. The second master point `(4,4)` was
scenario-AC-infeasible, the incumbent remained zero tap, and the two-iteration
interval `[6058.215875, 8215.306207]` had `26.256968%` gap. The Pareto,
selection-failure, reference-round, and 20% gap gates therefore failed.

Per the frozen rule, V4 is `PARTIAL / NOT COMPLETE`; heavy M, B2, and finalizer
are not authorized. The result is positive evidence for nonenumerative exact
fractional transfer and same-model KKT fallback recovery, but not for complete
native-family or physical closure.
