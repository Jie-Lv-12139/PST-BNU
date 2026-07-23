# Case30 Dual-Recipient 13-Tap Continuous Campaign

Status: `CAMPAIGN_STOPPED_ON_REPRODUCED_REFERENCE_BLOCKER`

Campaign window: at least 12 hours from the first corrected execution unless
all high-value formal rows close earlier or a reproduced blocker is recorded.
Elapsed wall alone is not evidence and does not authorize low-value retries.

## Evidence Bottleneck

The case14 four-PST, 13-position same-P/Q reconstruction direction is closed as
a negative case-design result. Three distinct mechanisms have already failed:
strict order-two Q/V economics, remote thermal pressure under original AC, and
local low-Q thermal pressure under original AC. Reopening that search would
repeat old work.

The highest-value open row is case30 with two zero-cost PSTs and 13 positions.
The physical domain is exactly 13 positions at 2.5 degrees per position,
covering `-15` to `+15` degrees.
The existing single-recipient TRAIN row selects `(4,0)`, reaches a `0.774%`
Kocuk--Luo interval, passes strict Luo and integrated Kocuk--Luo, passes
original AC, improves zero tap by `21.16%`, and touches `44/169` combined full
oracle/reference taps. It is still `PARTIAL`: one partition-reference
construction and two reference selections fail, its fresh selected-tap AC
audit retains an `8.65%` solver gap, and the formal holdout remains unopened.

## Unique Primary Experiment

Use the already preregistered `(0,5)` dual-recipient direction. It sends 75% of
the transferred load to sensitivity-ranked bus 2 and 25% to bus 5, lowering
the maximum bus multiplier below `2.4` while preserving total active load,
power factors, topology, line data, generators, costs, PST domain, and zero tap
cost. This is valuable because it attacks the observed numerical conditioning
defect without changing Luo--Mehrotra, Kocuk, OBBT, dual cuts, solver
ownership, or the physical model.

The first attempt completed AC but stopped before serialization because the
12.5% formal scenario-set provenance fingerprint was preregistered
incorrectly. The factor row itself is unchanged. The execution amendment
corrects only that fingerprint and runner hash before rerunning the frozen AC
stage.

## Decision Queue

1. Corrected AC funnel, expected under one hour.
   Success requires a confirmed far tap, at least 5% zero-to-far benefit,
   at least 2.5% far-over-inner margin, the registered generation/flow
   mechanism, physical original AC, and zero worker failures. Failure is
   `NO_GO` and immediately activates the registered backup below.
2. If AC passes, freeze exactly one unchanged-V4 TRAIN M preflight for the
   lowest passing share. Budget: 1,800 seconds plus the registered independent
   AC audit. Success requires benchmark, strict Luo, integrated Kocuk--Luo,
   six clean reference rounds, zero selection failures, zero missing dual
   leaves, zero leaf time limits, far tap, physical AC, gap at most 2%, and
   combined access at most 50%.
3. If TRAIN M passes, freeze and run one firewalled FORMAL holdout M. Budget:
   4--6 hours, four cores, with checkpointed LB/UB/gap/tap/access/spatial and
   certificate state. FORMAL may read only public network data, placement,
   the already frozen factor row, and solver protocol. It may not read any
   TRAIN tap, objective, bound, state, master point, cut, oracle, or truth.
   The paper-admissible gate requires a selected absolute tap index of at least
   four (`10` degrees), original-AC improvement of at least `5%`, final gap at
   most `1%`, and improvement at least five times the certified gap. A
   near-zero selection or small-benefit/large-gap row is `NO_GO` for the
   realistic-range claim even if its numerical solver status is otherwise
   clean.
4. A FORMAL M pass authorizes an equal-budget independent B2 comparator and
   then a finalizer. A complete row additionally requires final spatial
   certificate PASS, original AC PASS, valid ordered LB/UB, requested gap,
   missing dual leaves zero, all physical constraints PASS, and no Cartesian
   tap materialization.
5. If the dual-recipient AC or TRAIN M row is `NO_GO`, the `(3,1)` clean
   profile-A holdout is not a backup because its largest shift is only
   `7.5` degrees. The registered backup is the already frozen single-recipient
   `14.7%` FORMAL factor `e5ec3634...3c95e`, whose TRAIN predecessor selected
   `(4,0)` with `21.16%` AC improvement. It receives one 4--6 hour M budget
   under the same 10-degree, 5%-benefit, 1%-gap, five-to-one materiality, clean
   reference/dual, nonenumeration, and information-firewall gates. Prior TRAIN
   taps, bounds, cuts, and states remain forbidden inputs.

No queue transition permits a selector, fallback, heuristic penalty, relaxed
failure count, open-ended tuning, case14 resampling, or complete enumeration.
Every incomplete stage remains `PARTIAL`; a reproduced protocol, solver, or
resource blocker is logged with the last valid checkpoint before stopping.

## Frozen AC Outcome And M Authorization

The corrected AC funnel finishes in `517.6513 s` with zero worker failures.
Both candidates pass, and the frozen lowest-share rule selects `12.5%`.
The far tap `(4,0)` is `10` degrees, improves zero tap by `20.7063%`, beats
the best sampled inner tap `(3,1)` by `2.6535%`, increases cheap bus-1
generation by `59.857 MW`, decreases expensive bus-2 generation by
`54.377 MW`, and changes a top-loaded branch by `62.109 MVA`. The factor
SHA-256 is `e367550c...6307ad5f`; the FORMAL `12.25%` factor remains unopened.

One unchanged-V4 TRAIN M preflight is now frozen for 1,800 seconds and four
cores, followed by an independent 1,200-second selected-tap AC audit. Its
registration SHA-256 is `880d83db...fa5b371`. GO requires the full benchmark,
strict, integrated, reference, dual, leaf, physical, far-tap, materiality, and
nonenumeration gates; this TRAIN row cannot itself be called closure.

## Dual-Recipient M Outcome

The M row terminates on its registered `2%` gap rule at `1.909585%`, selects
far tap `(4,0)`, passes strict Luo and integrated Kocuk--Luo, has zero missing
dual leaves and zero leaf-parametric time limits, and touches `45/169` combined
taps. Fresh original AC passes and retains `20.7063%` benefit, a benefit/gap
ratio of `10.84`.

The result is nevertheless `NO_GO`: two partition-reference constructions,
two reference selections, and one fallback fail, so benchmark method status is
`PARTIAL`. The FORMAL dual-recipient factor remains unopened. Per the frozen
queue, the next task is the single-recipient `14.7%` FORMAL backup under the
same far/materiality/dual/reference rules.

Before that 4-hour task, the formal runner adds an external read-only monitor
thread. It periodically snapshots the active Luo frame's already completed
iterations and oracles into an atomic checkpoint with tap, LB, UB, gap, AC
statuses, evaluated/combined touches, oracle and spatial-node counts, missing
dual leaves, reference failures, elapsed wall, and certificate state. No
frozen core module, master, cut, oracle, bound, branching decision, solver, or
stopping condition is changed.

## Single-Recipient FORMAL Backup Freeze

The independent `14.7%` FORMAL factor is now frozen for execution. Its factor
SHA-256 is `e5ec3634...3c95e`; the independently reconstructed FORMAL scenario
fingerprint is `2f451772...f69e`. The runner's frozen inputs contain public
network/model files and the embedded FORMAL factor only. No TRAIN artifact,
tap, objective, bound, cut, master state, oracle, checkpoint, AC ranking, or
exhaustive truth is an input.

The registered M call receives `14,400 s`, four cores, a `1%` gap target, 31
spatial nodes, six full-transfer reference rounds, ordinary Gurobi OBBT, and
Clarabel Kocuk/leaf/CGLP work. Twenty percent of the wall budget is reserved
for the final branching certificate. Independent zero and selected original-AC
audits receive `1,200 s` each and the same `1%` gap target.

PASS requires every method, certificate, dual, reference, AC, far-tap,
materiality, access, and nonenumeration gate. In particular, the selected tap
must include index magnitude at least four, original-AC improvement must be at
least `5%`, improvement must be at least five times the certified M gap,
combined access must be at most `50%`, and reference/selection/fallback,
missing-dual-leaf, leaf-time-limit, and worker-failure counts must all be zero.
Registration SHA-256 is
`46bde564e1143d111f18df0242551247a9a0078533be9d4330095016fc720315`.
No result exists at freeze time.

The first execution attempt stopped in input validation before any master,
oracle, OBBT, spatial, or AC solve. The repository accepts optimization
scenario manifests only with role `TRAIN` or `INTEGRATION`; `TEST` is reserved
for out-of-sample evaluation. A frozen execution amendment therefore encodes
the still-scientifically-FORMAL scenario as `INTEGRATION`, consistent with the
existing independent publication-optimization interface. This changes the
manifest fingerprint to `106e85e3...6d98ce` but leaves the factor SHA-256,
factor row, firewall, physics, budgets, algorithms, solvers, and gates
unchanged. Amendment SHA-256 is `ef5a3fa4...fbd975`.

## Single-Recipient FORMAL Backup Outcome

The corrected FORMAL run reaches two completed Luo iterations before the
registered zero-reference-defect gate becomes irreversibly unattainable. At
`240.30 s`, the read-only checkpoint records incumbent `(5,-6)`, interval
`[5985.384228,7377.643990]`, gap `18.8713%`, four combined distinct taps, two
oracles, two spatial nodes, and zero missing dual leaves. It also records one
partition-reference construction failure and two selection failures.

Because these counters are cumulative and FORMAL PASS requires them to remain
zero, further compute could not change the decision. The snapshot was frozen
and the process was stopped at `308.55 s`. This is
`PARTIAL_FORMAL_M_NO_GO_EARLY_STOP`: strict/integrated final status, the final
spatial certificate, sub-1% closure, and independent original-AC audits were
not established. The far incumbent is diagnostic only.

Together with the dual-recipient TRAIN counts (two construction failures, two
selection failures, one fallback), this is a reproduced reference
construction/selection blocker across two separately shaped load factors. The
campaign stops rather than spend the remainder of the 4-hour budget on a row
that cannot satisfy its frozen gate. This reproduced blocker meets the
campaign's early-stop exception; it does not constitute case or project
completion.
