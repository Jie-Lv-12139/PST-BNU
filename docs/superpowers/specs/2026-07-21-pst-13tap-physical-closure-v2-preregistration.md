# PST 13-Position Physical Closure V2 Preregistration

## Material Passport

- Origin Skill: experiment-agent
- Origin Mode: plan
- Origin Date: 2026-07-21
- Verification Status: UNVERIFIED
- Version Label: pst_13tap_physical_closure_v2

## Experiment Overview

- **Objective:** Test whether the already implemented pure Kocuk--Luo transfer
  family prevents the near-enumerative behavior observed in the frozen physical
  V1 run when every transfer control is explicitly activated.
- **Hypothesis:** Bounded exact fractional re-anchors plus native
  dual-feasible current-master and product-simplex-core rows will lift unvisited
  tap vectors, reduce full-oracle access, and preserve enough wall time for
  strict leaf and final certificates.
- **Type:** solver-backed optimization simulation and reproducibility gate.

The machine-readable authority is
`experiments/pst_13tap_physical_closure_v2_preregistration.json`. This document
does not alter the frozen V1 result or reinterpret it as positive evidence.

## Diagnosed V1 Configuration Gap

V1 recorded 17,711 pOBBT rows and 117,332 leaf-dual rows, but all three
cross-tap partition-transfer counters were exactly zero. The cause is explicit
in the effective configuration: `partition_reference_max_rounds=0` and
`fractional_reanchor_interaction_order=None` remained at their defaults even
though `partition_transfer_mode="full"` was registered. Thus the 100/169 access
result did not test the complete pure transfer family.

V2 changes only those algorithm controls. It does not add a hybrid master,
surrogate, warm start, physical cost, scenario, PST placement, solver path, or
certificate relaxation. The physical model remains case30 with PSTs on cycle
branches `(0,17)`, indices `-6,...,6`, `2.5` degrees per step, range
`[-15,15]`, and zero direct tap cost.

## Frozen Theory Controls

The full pure family retains the source baseline, native conic KKT
current-master reference, native conic KKT product-simplex-core reference, and
exact fractional re-anchors. With two PST blocks, the strict fractional order
is `P-1=1`; the first complete source partition must therefore produce exactly
`1+13+13=27` fractional master rows. Perspective anchors remain order one.
Order two would include the full two-block product and is excluded by the
nonmaterialization design.

The heavy configuration fixes six partition-reference rounds, 25% pOBBT wall
share, 40% leaf-parametric share, 31 spatial nodes, 25% final-certificate
reserve, 7200 seconds total, four cores, and a 1% objective target. Gurobi
remains limited to ordinary reusable OBBT and original AC recovery. Kocuk
spatial nodes, leaf-parametric SOCP duals, and Luo CGLP aggregation remain on
Clarabel.

## Bounded Transfer Pilot

Before heavy M, a two-iteration, 1800-second pilot runs the same solver path
without a final branching certificate. It evaluates transfer rows on 25
symmetrically preregistered target taps; it does not enumerate 169 tap vectors
and reads no truth data. Heavy M is authorized only if all of the following
hold:

1. strict Luo and integrated Kocuk--Luo are `PASS`;
2. all transfer, leaf, and worker failure/timeout counters are zero;
3. the exact transfer family contains 27 fractional rows, at least one
   inherited baseline, and at least two native Pareto rows;
4. at most three combined tap vectors are touched;
5. the pilot gap is at most 20% and its LB is at least 95% of the frozen V1 LB;
6. at least 20 preregistered targets remain unvisited, at least 60% receive a
   positive transfer lift, median positive lift is at least 5 units, and the
   maximum lift is at least 25 units; and
7. no Cartesian tap product is materialized and no exhaustive truth is read.

The pilot releases only Boolean authorization and hashes to heavy M. Failure of
any gate freezes V2 as `PARTIAL` and forbids the heavy run.

## Heavy And Final Gates

If the pilot passes, heavy M is run once with the frozen controls. It must
select a far tap, close to 1%, pass strict Luo, integrated Kocuk--Luo, final
spatial branching/coverage, original AC, and nonenumeration, and touch fewer
than 84 distinct vectors. Only then may the independent B2 comparator and final
benefit checker run. Physical improvement over zero must be at least 1% and
strictly larger than M's certified `UB-LB` width; M and B2 intervals must
overlap. Any missed gate remains `PARTIAL / NOT COMPLETE`.

## Monitoring Configuration

- Pilot timeout: 1800 seconds; maximum two full M iterations.
- Heavy timeout: 7200 seconds plus the separately declared selected-tap AC
  audit already present in the physical protocol.
- Core ceiling: four one-thread scenario workers; no hidden nested parallelism.
- Monitored outputs: V2 pilot JSON/Markdown and Boolean gate, followed only on
  `GO` by V2 M JSON/Markdown.
- No automatic retry is authorized.

## Analysis Plan

The primary pilot metric is unvisited-target transfer lift. The primary heavy
metrics are certified relative gap and combined distinct-tap access. V1 is a
development baseline only: it proves that the inactive-transfer configuration
is inadequate, not that V2 is effective. The existing one-degree evidence
retains scope `ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY`.
