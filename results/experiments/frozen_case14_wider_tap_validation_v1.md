# Frozen Case14 Wider-Tap Validation V1

Status: `PARTIAL_WIDER_DOMAIN_SCALING`

The solver architecture is unchanged: native Gurobi is used only for reused
ordinary OBBT models inside M, while Kocuk spatial nodes, leaf-parametric SOCP
duals, and Luo cuts remain on the audited Clarabel path. Every PST is on a
cycle, every domain is `{-2,-1,0,1,2}`, and tap cost is exactly zero.

The historical 30% value is now a descriptive scale target, not a mathematical
PASS condition. Absolute full-oracle counts, pure references, access fractions,
global gaps, and certificate statuses are all reported.

| PST/domain | M result | Selected tap | LB / UB | Full taps | Combined taps | Certificate scope |
|---|---|---|---|---:|---:|---|
| `3 x 5` (`125`) | method `PASS` | `(-2,-2,1)` | `2175.825150191 / 2175.825164252` | `80/125 = 64%` | `85/125 = 68%` | strict, integrated, final spatial, and AC `PASS`; B1 not run |
| `4 x 5` (`625`) | `PARTIAL` | `(-2,-2,1,1)` | `2154.637642261 / 2175.994869326` | `52/625 = 8.32%` | `58/625 = 9.28%` | strict `PASS`; integrated `PARTIAL`; final certificate not run |

The three-PST row closes in 587.382 s but behaves near enumeration, so a
125-vector B1 audit would add correctness evidence without supporting the main
scale claim and is not authorized. The four-PST row has promising access but
retains a 0.9815% gap after 1203.403 s and one leaf-parametric timeout. A
625-vector B1 audit and an unchanged long retry are therefore not authorized.

These are useful boundary results, not a completed wider-domain closure.
