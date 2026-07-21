# PST 13-Position Final V4 Preregistration

## Decision

The mathematical model and solver ownership are frozen. No V6 selector,
fallback, feasibility-cut family, hybrid master, surrogate, physical change,
or tolerance change is eligible. The final run uses the V4 path because its
fixed-budget pilot completed all 27 fractional rows and lifted 19 of 23
unvisited registered tap points, with median lift 3639.353924.

The previous V4 `NO_GO` is not reinterpreted. It arose from pilot-specific
Pareto-count and gap gates. Pareto row count is diagnostic in this final
protocol and is not a scientific acceptance threshold.

## Frozen Physical Model

- PGLib `case30`, two PSTs on cycle branches 0 and 17.
- Thirteen positions per PST: indices -6 through 6.
- 2.5 degrees per position and range -15 to 15 degrees.
- Exactly zero direct tap cost.
- The four frozen congestion scenarios and total-variation radius 0.1.
- Product-one-hot first stage with 26 binaries and no Cartesian materialization.
- PST taps enter every second-stage AC/SOCP scenario exactly as already coded.

## Frozen Solver Architecture

- Gurobi: reusable ordinary OBBT, original AC recovery, and independent B2.
- Clarabel: Kocuk spatial nodes, leaf parametric SOCP duals, native KKT
  selection, and Luo CGLP aggregation.
- V4 full transfer mode, order-one perspective and fractional re-anchors,
  six reference rounds, zero-first initialization, and mandatory baseline rows.

## Budgets

Final M receives 21600 seconds, four scenario workers, 31 spatial nodes per
oracle, a one-percent target gap, and a 25% final branching-certificate reserve.
Independent B2 receives 3600 seconds for pOBBT and 14400 seconds for the direct
factorized MISOCP. Original-AC audits receive 900 seconds per scenario. These
are fixed resource budgets, not changes to equations or certificate tolerances.

## Scientific Gates

There are exactly six scientific gates:

1. M selects a far tap with maximum absolute index at least 4.
2. Fresh original-AC audits pass for zero, M-selected, and B2-selected taps.
3. Strict Luo status is `PASS`.
4. Integrated Kocuk-Luo status is `PASS`.
5. M and B2 use factorized selectors without Cartesian materialization or
   exhaustive-truth reads.
6. The conservative benefit, zero original-AC lower bound minus M-selected
   original-AC upper bound, strictly exceeds the M certificate width `UB-LB`.

Artifact hashes, finite intervals, source hashes, and B2 input isolation are
execution-integrity requirements. Pareto count, fractional count, baseline
count, tap-access fraction, the historical 30% target, one-percent final gap,
M/B2 tap agreement, and interval overlap are diagnostics only.

## Sequence

Run `run_pst_13tap_physical_final_m_v4.py`, then the firewalled
`run_pst_13tap_physical_final_b2_v4.py`, then
`finalize_pst_13tap_physical_final_v4.py`. B2 never opens M output and receives
no M-selected tap. The finalizer alone opens both artifacts and performs fresh
AC audits and the conservative benefit-versus-gap test.

The machine-readable registration is
`experiments/pst_13tap_physical_final_v4_preregistration.json`, SHA-256
`63bbe1790725bb0404ba2635ec21e1c6fdecb51b484e8d3dc09ae153f4a09962`.
