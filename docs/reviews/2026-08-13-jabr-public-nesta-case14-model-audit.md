# Jabr Public NESTA IEEE-14 Model and Comparison Audit

## Scope

This audit supports a new public, no-PST diagnostic comparison. It does not
modify the manuscript, replace the four-PST experiments, or claim that the PST
algorithm's native Luo/Kocuk certificate transfers unchanged to generator and
switched-shunt decisions.

Source paper: Rabih A. Jabr, “Outer Approximation Method for Discrete AC
Optimal Power Flow,” *IEEE Transactions on Power Systems*, 40(2), 1943–1954,
2025, DOI `10.1109/TPWRS.2024.3442088`.

## Frozen public inputs

- Network: NESTA v0.7.0 `nesta_case14_ieee.m`, SHA-256
  `a18c8e6c974020f7e5b773aed2df66c022ef97442eb88fa994a30fb0daa0797b`.
- Jabr companion: `nesta_case14_ieee_lc`, supplied from the downloaded
  `case/OAOPF_DATA` directory, SHA-256
  `5b640472b977f8da777647265553642c7acb561866aec3f201d9cf92945edbf6`.
- The companion provides min/max endpoints only. The faithful IEEE-14 mapping
  is therefore three two-state banks: bus 4 `{0,10}` Mvar, bus 10
  `{-11,0}` Mvar, and bus 14 `{0,12}` Mvar.
- Native bus-9 `+19` Mvar shunt remains part of the NESTA network and is not
  replaced by the companion devices.

## Model mapping

| Paper component | Reproduction mapping | Status |
|---|---|---|
| Generator selection | Five binary `alpha` variables; offline implies P=Q=0 | MATCH |
| Minimum active generation | `Pmin = 0.2 Pmax` for selected generators | MATCH |
| Capacitor/inductor choice | Complement-coded two-level beta/gamma variables | MATCH |
| Direct switching cost | Zero | MATCH |
| Voltage-product variables | `u=V²/sqrt(2)`, branch R/T, voltage angle | MATCH |
| Master | Gurobi MISOCP | MATCH |
| Fixed-integer nonlinear subproblem | IPOPT | MATCH |
| OA penalties | `100*abs(NLP multiplier)` | MATCH |
| Perspective approximation | Five sample points | MATCH |
| Flow limit | Absolute active flow at both ends, paper (17)–(18) | MATCH |
| Stopping rule | First non-improving feasible fixed-integer NLP | MATCH |
| Global certificate | None inherent in this OA stopping rule | PARTIAL |

The vendored code is an independent reproduction, not author-supplied source.
Its IEEE-14 run reproduces the paper row after rounding: two iterations,
GO=0, CC=2, LC=0, and objective about 244.00.

## Table-V reporting boundary

Jabr Table V compares dynamic OA and a static piecewise-linear/spatial
branching implementation. The present table borrows only its compact reporting
layout. Per the requested scientific question, the comparator is Jabr's MISOCP
OA, not its MILP alternative. Cross-language runtime is reported as fact only
and is not used for a speed claim.

## Independent original-AC verification

The original-AC audit is a separately developed rectangular-voltage Gurobi
nonconvex QCP. It fixes only the returned discrete configuration, enforces the
same active-flow thermal semantics, and re-optimizes all continuous AC
variables. It does not reuse the Jabr NLP state except as an optional warm
start. The final voltage and P/Q errors are recomputed from complex voltage
phasors at both directed branch ends.

## Method-M portability boundary

The no-PST device semantics differ from the native PST problem. The diagnostic
therefore reports:

1. a persistent factorized one-hot master;
2. two global analytic feasibility cuts (active and conservative reactive
   capacity);
3. a joint continuous Kocuk-SOCP root with generator on/off bounds and exact
   one-hot–voltage-square shunt disaggregation;
4. existing fixed-configuration Kocuk roots and independent original-AC
   recovery;
5. point-support cuts and certified-infeasible no-goods after the joint root.

The joint root is a valid global relaxation and is dual-audited. It is not an
iterative PST CGLP/parametric-OBBT cut chain. Accordingly:

- `strict_luo_status = PARTIAL_DEVICE_SEMANTICS_NOT_PST`;
- `integrated_kocuk_luo_status = PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT`.

No Jabr incumbent, paper objective, enumerated optimum, or complete 256-point
Cartesian list enters the method-M master. The initial configuration is the
truth-independent all-generators-on/all-companion-shunts-off state. The second
candidate is the blockwise argmax of the joint relaxation.

## Defensible conclusion boundary

The IEEE-14 public diagnostic shows that both implementations independently
return the same discrete configuration and essentially the same original-AC
economic objective. Jabr's two-iteration OA is far more efficient on its
native device model. The method-M extension supplies a solver-backed global
root lower bound and transparent AC/certificate diagnostics, but its remaining
interval is nonzero and its strict PST certificate is not applicable. This is
useful portability evidence and an algorithm diagnosis; it is not evidence
that method M outperforms Jabr on Jabr's own problem class.

