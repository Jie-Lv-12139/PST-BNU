# Frozen Solver Case Validation Matrix v1

Status: `PARTIAL_BROADER_CASE_CLOSURE`

## Frozen Architecture

- Ordinary fixed-node OBBT: native Gurobi, one model per spatial node and many
  objective reoptimizations.
- Kocuk root/child SOCP nodes, spatial B&B, leaf-parametric dual rows, BNU/CGLP,
  and Luo aggregation: CLARABEL.
- PST tap cost: exactly zero. Every PST is a first-stage discrete decision on a
  meshed cycle and enters the second-stage AC/SOCP equations.
- No hybrid native spatial nodes and no adaptive main-oracle gap schedule.

## Results

| case | scenarios | result | selected tap | gap | strict / integrated / certificate | full + reference taps | access gate |
| --- | ---: | --- | --- | ---: | --- | ---: | --- |
| case14 | 1 | `PASS` | `(-1,-1,1,1)` | `1.414e-9` | `PASS / PASS / PASS` | `24/81 = 29.63%` | `PASS` |
| case14 | 3 | `PASS` mathematical closure | `(-1,-1,1,1)` | `6.968e-9` | `PASS / PASS / PASS` | `25/81 = 30.86%` | `PARTIAL`, one tap high |
| case30 | 1 | `PARTIAL_PREFLIGHT` | `(1,-1,-1,1)` | `10.0298%` | `PASS / PASS / NOT RUN` | `21/81 = 25.93%` | gap open |
| case57 | 1 | `PARTIAL_PREFLIGHT` | `(0,0,0,0)` | `0.5789%` | `PASS / PASS / NOT RUN` | `1/81 = 1.23%` | only one oracle |

The case30 preflight completed 15 full oracles, all six pure reference points,
and the complete 193-cut transfer family in 601 seconds. It found a physical
nonzero incumbent, but the lower bound remained 10.03% open. With six reference
points already charged, the 30% gate permits only three additional full oracle
points; an unchanged long run is therefore not supported by the preflight.

The case57 preflight spent 601 seconds on one complete zero-tap oracle. Its
strict and integrated local certificates pass, but 185 inherited-leaf reference
solves did not complete one transferable reference round. This identifies the
large-network all-leaf transfer cost as the limiting stage, not ordinary OBBT.

## Decision

Neither preflight authorizes a longer unchanged retry or an independent B1
truth sweep. Case118 is also withheld because the preregistered progression
requires a viable case57 row first. Three identical end-to-end repetitions of
the closed case14 three-scenario row subsequently pass; see
`frozen_case14_multiscenario3_repeatability_v1.json/.md`. The next experiment
class is manuscript evidence and comparator consolidation, not another solver
migration or a blind scale run.
