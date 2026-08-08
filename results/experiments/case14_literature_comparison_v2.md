# IEEE 14-Bus Literature Comparison — Final v2

Completion classification: **COMPLETE**

Metric completeness: **PARTIAL** for the two baselines' exact complete-tap visit counts, Group A's unavailable AC-state errors, and the nonzero global intervals retained by method M and Group B.

## Frozen experimental setting

- Existing meshed IEEE 14-bus restoration stress scenario; no topology, line, generator-cost, or load-profile edits.
- PST branches `(0, 2, 5, 9)`, all on cycles; four devices with 13 zero-cost positions from -15 to +15 degrees in 2.5-degree increments.
- All selected tap vectors were sent to a fresh fixed-tap original nonconvex AC solve. No baseline result, AC solution, or Cartesian truth entered method M's master.

## Paper-ready comparison

| Method | Taps | Original AC | AC cost | LB | Gap (%) | Relative cost (%) | V max/RMSE (p.u.) | P max/RMSE (MW) | Q max/RMSE (Mvar) | AC residual | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Strict Kocuk-Luo M | `(2, -6, 5, 1)` | OPTIMAL | 3259.3 | 2375.62 | 27.1127 | 0 | 2.22045e-16/1.59788e-16 | 1.98952e-13/7.12988e-14 | 7.53175e-13/1.86131e-13 | 2.98401e-11 | 5424.21 |
| Chowdhury cyclic-envelope MISOCP adaptation | `(3, -1, 0, 1)` | INFEASIBLE | NA | 3213.59 | 0.000111493 | NA | NA/NA | NA/NA | NA/NA | NA | 23.3044 |
| Exact factorized discrete AC-MIQCP | `(2, -3, 1, 1)` | OPTIMAL | 3286.33 | 2513.61 | 23.5129 | 0.829081 | 2.22045e-16/1.35974e-16 | 1.50635e-12/3.42605e-13 | 4.01457e-13/1.44431e-13 | 2.94875e-11 | 900.015 |

The `NA` entries for the Chowdhury adaptation are intentional: the independent original-AC solve proved the selected tap vector infeasible, so voltage and branch-flow errors against a nonexistent AC state are not manufactured.

## Relaxation and cycle evidence

- Chowdhury-adapted maximum edge-SOC slack: `2.29176792214e-09`.
- Explicit-theta cycle residual: `0 deg`; recovered atan2 cycle residual: `4.16763928 deg`.
- Method M and the exact AC-MIQCP incumbent both have zero recovered-angle cycle residual up to the stored numerical precision.

## Paper-ready conclusion

On the preregistered meshed IEEE 14-bus restoration case, the strengthened Chowdhury cyclic-envelope MISOCP selected (3,-1,0,1) with a 0.000111% solver gap and a maximum edge-SOC slack of 2.29e-9, yet the independently solved original AC model proved that tap vector infeasible; its recovered-angle cycle residual was 4.17 degrees despite zero explicit-theta cycle residual. The strict Kocuk-Luo method selected (2,-6,5,1), reproduced an AC-feasible cost of 3259.3033, and passed its strict, integrated, and branching certificate checks. Against the exact factorized discrete AC-MIQCP benchmark, its AC-feasible incumbent was 0.829% cheaper, although the 900-second benchmark had the stronger lower bound and smaller reported gap (23.51% versus 27.11%). These data support claims of AC-consistency and incumbent-economy advantage on this frozen instance, not claims of speed or global-optimality-gap superiority.

## Claim boundaries and errata

- The Chowdhury source is a continuous transmission SOCP; the four-PST one-hot model is an explicit adaptation and is strengthened by the repository's existing edge-minor cuts. Its failure is therefore not produced by weakening the cited model.
- Hayward et al. optimize three-phase distribution SHT placement and NPV with converter investment/control constraints. It is not device-, network-, or objective-equivalent to zero-cost transmission PST operation; Group B consequently uses the stronger exact discrete AC-MIQCP operational benchmark.
- The v1 value `1` for each baseline visit count meant one returned final incumbent, not one internally visited assignment. v2 reports this metric as `PARTIAL`; Group B still reports 69,370 solver nodes and four solver incumbents.
- The frozen preregistration's short Hayward citation omitted Martin Doff-Sotta; the complete verified byline is recorded in the literature audit.
- This is one preregistered stress instance. No speed advantage or globally proven optimal discrete tap claim is made.

## Provenance

- Immutable raw solver artifact: `results/experiments/case14_literature_comparison_v1.json`
- Raw artifact SHA-256: `c66b41530f25d4d262f98a053cd15966a4025efa3d49552ee93eeb6b46fda3bf`
- Final v2 JSON SHA-256: `1e2d0747493236fd1c868950669f1fccd6230771fcb01f50ce56345fb93bb974`
