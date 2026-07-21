# PST 13-Position Feasible-Anchor V3 Preregistration

## Scope

V3 is a development test of the unchanged pure Kocuk-Luo architecture. It does
not change the case30 network, PST placement, 13 positions, 2.5-degree step,
`+/-15`-degree range, zero tap cost, four scenarios, ambiguity set, AC model,
SOCP model, CGLP, spatial branching, or solver ownership.

The only algorithmic change from V2 is query order. The already implemented
Luo `initial_tap_vector` mechanism evaluates `(0,0)` before returning to the
factorized master. The original physical prescreen established that `(0,0)` is
AC-feasible in every frozen scenario. This is an incumbent initialization, not
a restriction on the first-stage selector; all 169 analytical tap vectors
remain available to the master.

## Rationale

V2 selected `(0,6)` and `(-1,6)`. Both hit scenario AC infeasibility, so Luo
correctly generated no-good rows but never reached a feasible recourse
partition. Therefore V2 did not test the intended baseline, native Pareto, or
fractional transfer families. Starting from the preregistered feasible zero tap
allows the first complete solver-backed Kocuk partition to generate globally
valid parametric rows before the next master solve. This is part of the Luo
algorithmic framework and introduces no hybrid master or surrogate.

V2 also exposed a reporting-only merge error: its artifact displayed six
partition reference rounds although the frozen pilot invocation used one. V3
constructs one explicit effective-configuration object, asserts its zero-first
policy and one pilot reference round, uses that object for every solver
argument, and serializes the same object.

## Pilot

The pilot is limited to two recourse iterations, 1800 seconds, four one-thread
scenario workers, 31 Kocuk nodes per selected tap, one partition-reference
round, order-one perspective anchors, and order-one fractional re-anchors.
Gurobi remains limited to ordinary OBBT; Clarabel retains Kocuk nodes, leaf
parametric SOCP duals, and Luo CGLP.

GO requires all of the following:

- first evaluated and recorded initial tap exactly `(0,0)`;
- strict Luo and integrated Kocuk-Luo `PASS`;
- no worker, leaf solver, certificate, timeout, reference-selection, or
  fallback failures;
- exactly 27 fractional rows, at least one baseline row, and at least two
  native Pareto rows;
- no more than three combined selected/reference tap vectors;
- gap at most 20% and LB at least 95% of the frozen V1 LB;
- at least 20 unvisited registered targets, with positive transfer lift on at
  least 60%, median lift at least 5, and maximum lift at least 25;
- no Cartesian materialization and no exhaustive truth access.

Any failed item produces `NO_GO`, freezes V3 as `PARTIAL`, and forbids heavy M.
There is no automatic or post-hoc retry.

## Conditional Heavy Run

Only a Boolean/hash-only pilot `GO` may authorize one 7200-second M run with a
1% requested gap, strict branching certificate, six reference rounds, and the
same zero-first policy. Pilot optimizer information cannot be passed to the
heavy method. B2 and final benefit verification remain forbidden until every
heavy M gate passes.

The frozen machine-readable registration hash is
`a800fd186000516d89634191be493e322aa9c50b7ef415601ea1c3f9da66ebc1`.
