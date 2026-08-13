# Audit: Jabr Table-V three-method comparison

## Scope

This audit covers the same 13 public NESTA/Jabr Table-V cases and the same zero-direct-cost generator/shunt decisions. It does not contain PST devices and therefore does not establish strict Luo-decomposition transfer. No manuscript file was edited.

## Evidence controls

- The exact joint AC-MIQCP was prospectively registered before execution and used a static all-generators-on/zero-shunt start only.
- Method-M/Jabr/enumeration configurations, objectives, cuts, states, and ordering were excluded from the MIQCP solve.
- All 13 MIQCP cases are fresh formal executions. Every frozen input/result hash was verified before normalization.
- All feasible MIQCP comparisons use a fresh, no-MIQCP-warm-start, fixed-configuration original-AC solve.
- A global MIQCP claim means Gurobi status OPTIMAL at the preregistered 1e-5 relative gap tolerance, not mathematical zero gap.

## Main evidence

Method M: 10/13 global certificates and 11/11 feasible AC incumbents. MIQCP: 6/13 global certificates and 10/11 feasible AC incumbents. Objectives agree on 8/11 feasible cases; Method M is better on case14_ieee and case24_ieee_rts, while MIQCP has no incumbent on case30_fsr.

## Claim boundary

The defensible advantage is Method M's stronger certificate coverage and incumbent robustness under these budgets, not speed. Jabr OA is the fastest observed workflow but has no global discrete certificate. MIQCP provides a faithful exact-equation comparator; several large cases remain time-limited. Runtime-limit overruns and the inconsistent sum of solver-reported runtimes versus matrix wall time make all timing comparisons descriptive only.

## PARTIAL

- case24_ieee_rts raw MIQCP state is not fixed-configuration optimal, despite an independently AC-feasible selector.
- case30_fsr has no MIQCP incumbent and therefore no AC/state/error metrics.
- MIQCP rows 14, 24, 29, 30_as, 30_ieee, and 39 are time-limited; Method-M rows 29, 30_fsr, and 39 retain open certificate intervals.
- No claim is made that these no-PST generator/shunt results prove superiority of the strict PST two-stage architecture.
