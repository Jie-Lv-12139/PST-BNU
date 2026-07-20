# PST 13-Position Physical-Evidence Preregistration

**Status:** frozen before the `2.5`-degree code patch and before any new
nonzero-tap computation. The machine-readable authority is
`experiments/pst_13tap_physical_preregistration_v1.json`.

## Scope boundary

This stage creates new physical evidence. It does not modify or reinterpret the
frozen case57 one-degree results. Commit
`f4c8b7d98816dc4ef79809c0d7d710bb40f1562a` remains the original evidence node,
and `9cf552c17ed24a78e487d29331c72a974c2be1a4` remains the frozen
scope/manuscript/reproducibility node. Every prior `{-1,0,1}` result retains the
claim scope `ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY`.

The new claim scope is `THIRTEEN_POSITION_PHYSICAL_EVIDENCE_ONLY`. Failure of
any gate below yields `PARTIAL`; it cannot be described as closure complete.

## Frozen physical model

- Network: unmodified PGLib-OPF case30, v23.07, source SHA-256
  `cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70`.
- Two PSTs: branch indices `(0,17)`, endpoints `(1,2)` and `(12,15)`. These are
  the first two zero-tap AC loading scores in the sealed placement reference;
  no nonzero-tap result is used for placement.
- Each PST has indices `-6,...,6`, step `2.5` degrees, range `[-15,15]`
  degrees, and first-stage direct cost exactly zero.
- A chosen integer index is converted to `index * 2.5` degrees and is passed
  unchanged into every scenario's original AC and SOCP branch equations.
- The master remains the factorized pure Kocuk--Luo architecture: 26 one-hot
  binaries describe an analytical 169-point joint domain. Hybrid masters and
  engineering surrogates are forbidden.

## Frozen pressure and ambiguity set

The four total-active-load-preserving case30 congestion profiles are regenerated
from the existing deterministic generator with seed `2026071710`, 5000 raw
draws, multiplier box `[0.8,1.2]`, accepted profile indices `4` and `1466`, and
interpolation weight `0.95`. Their factor hashes are frozen in the JSON
registration. This reuses a prior DC-only pressure preselection and does not use
new AC/SOCP optimizer feedback.

Scenarios are nominal, profile A, interpolated profile A, and profile B, each
with nominal probability `0.25`. The ambiguity set is the full-L1 total-
variation ball `p >= 0`, `sum(p)=1`, `||p-p0||_1 <= 0.1`.

## Cheap go/no-go screen

Before M, the independent physical screen solves the zero tap and exactly 12
symmetrically predeclared far sentinels. It may only release a Boolean go/no-go
and protocol hashes to M. The heavy run is authorized only if:

1. zero tap is original-AC feasible in all four scenarios;
2. at least one sentinel with `max |k_d| >= 4` is original-AC feasible in all
   four scenarios;
3. its robust physical objective improves on zero by at least 1% and 100
   objective units; and
4. there are no worker failures and all residual/limit checks are at most
   `1e-6`.

Sentinel identities, objectives, bounds, AC points, cuts, and warm starts are
sealed away from M. The screen consumes at most 52 AC scenario solves, each
with a 20-second limit and 1% ordinary solver gap, using four one-thread
workers. It is evidence for deciding whether to spend compute, not a truth
oracle and not part of the M certificate.

## Frozen far-tap and final benefit rules

A selected tap is materially far only if `max_d |k_d| >= 4`, i.e., at least one
PST has absolute phase shift at least 10 degrees. This threshold is frozen
before optimization.

For a final PASS, the selected robust original-AC objective must improve on the
zero-tap robust original-AC objective by at least 1%. Its absolute improvement
must also be strictly larger than the final certified M interval width
`UB - LB`. The comparison uses physical AC objectives under the same four
scenarios and ambiguity set; no relaxation objective is substituted.

## Solver and budget ownership

M receives 7200 seconds total, a 1% breadth target, four cores, up to 31 spatial
nodes, mandatory branching coverage with 25% of the wall budget reserved for
the final certificate, leaf-parametric cuts, and 300 seconds per scenario AC
recovery. Gurobi is permitted only for ordinary OBBT and original AC recovery.
Kocuk spatial nodes, leaf-parametric SOCP duals, and CGLP/Luo use Clarabel.

The independent shared-selector B2 comparator uses the same 26 factorized
binaries, zero-tap AC initialization only, Gurobi ordinary OBBT/MIQCP/original
AC recovery, and no M artifacts. Its budgets are 1800 seconds for OBBT, 3600
seconds for MIQCP, and 300 seconds per scenario recovery, with a 1% gap and four
threads. Different taps are allowed; certified objective intervals must
overlap and every reported comparator scenario must pass the original-AC audit.

The ordinary 1% objective target never relaxes AC residuals, limit checks,
SOCP dual closure, CGLP reconstruction, spatial coverage, or cut validity.

## Access and nonenumeration accounting

Both methods must report full-oracle, reference, and combined distinct-tap
access. The Cartesian product may not be materialized, exhaustive truth may not
be read, and systematic Cartesian scanning is forbidden. A 30% combined-access
fraction is a warning that triggers explicit visit-pattern audit, not a hard
publication line. Access of 84 or more distinct taps (at least half of 169), or
behaviorally systematic scanning, fails the preregistered nonenumeration gate.
Prescreen calls are disclosed separately and never credited as algorithmic
access.

## Blocking PASS gates

All of the following must hold simultaneously: zero-tap original AC PASS in
every scenario; M chooses a far tap; the physical benefit gates pass; M row,
strict Luo, integrated Kocuk--Luo, spatial branching/coverage, every selected-
tap original AC check, and nonenumeration all PASS; missing leaves, leaf
failures, and worker failures are zero; and the independent comparator supplies
an overlapping certified physical objective interval. Otherwise the stage is
`PARTIAL`.

## Leakage firewall

M may read only this registration, the network, frozen pressure/scenario
definitions, permitted zero-tap placement fields, and a Boolean screen gate. It
must not read screen or comparator taps, objectives, bounds, AC points, cuts,
or warm starts. The comparator must not read any M tap, objective, bound, AC
point, cut, or warm start. Neither path may read exhaustive truth.
