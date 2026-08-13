# Jabr Table-V-Scope MISOCP Comparison Audit

Date: 2026-08-13

Deliverable status: **COMPLETE**

Open numerical certificates: **PARTIAL** for `29_edin`, `30_fsr`, and
`39_epri`, exactly as reported below.

## 1. Question actually answered

This experiment removes PSTs and places the no-PST portability extension of
Method M on Jabr's public device-selection benchmark. It uses all 13 small
cases printed, in order, in Table V of Rabih A. Jabr, “Outer Approximation
Method for Discrete AC Optimal Power Flow,” *IEEE Transactions on Power
Systems*, vol. 40, no. 2, pp. 1943–1954, 2025,
DOI `10.1109/TPWRS.2024.3442088`.

The requested comparator is Jabr's Table-III **MISOCP–NLP outer
approximation**. The MILP alternative and the two nonconvex algorithms timed
in Table V are not comparators. Table V supplies only the public case scope
and compact reporting idea.

## 2. Author-data integrity

The user-supplied author directory `case/OAOPF_DATA` was read only. All 13
companion files used in this table are byte-for-byte identical to the already
vendored and preregistered `data/jabr/2024` copies; their individual SHA-256
values are frozen in
`experiments/jabr_nesta_table_v_author_companion_validation_v1.json`.
The author README has identical text but the vendored archive has one added
trailing newline, so the two raw README hashes intentionally differ.

Larger downloaded companion files were outside this frozen table scope and
were not supplied to either solver. No downloaded file replaced a frozen
input after results were known.

## 3. Matched model and method mapping

| Component | Jabr reproduction | No-PST Method M | Comparability |
|---|---|---|---|
| Network | NESTA v0.7 typical case | Same file | MATCH |
| Generator decision | Binary off/on; on enforces `Pmin=0.2 Pmax` | Same | MATCH |
| Shunt decision | Author min/max capacitor or inductor endpoint | Same | MATCH |
| Direct discrete cost | Zero | Zero | MATCH |
| Thermal limit | Absolute active power at both branch ends | Same | MATCH |
| Discrete master | Jabr MISOCP OA | Kocuk lifted MISOCP selector master | COMPARABLE, DIFFERENT RELAXATIONS |
| Continuous recovery | Fixed-integer nonlinear AC/NLP | Independently solved original nonconvex AC | MATCHED PHYSICS |
| Reported gap | Jabr OAG at the selected configuration | Global lower/upper interval under matched conic/discrete model | NOT THE SAME CERTIFICATE |
| Strict Luo PST decomposition | Not applicable | Not instantiated because there is no PST | PARTIAL BY CONSTRUCTION |
| PST CGLP/parametric OBBT rows | Not applicable | Not transferred to generator/shunt selectors | PARTIAL BY CONSTRUCTION |

The Jabr comparator is a faithful, solver-backed independent reproduction,
not author code. The paper itself states that its OA treatment of the
nonconvex MINLP does not intrinsically ensure global discrete optimality.
Consequently, its OAG is preserved as a selected-configuration consistency
metric and is never relabeled a global gap.

Method M uses a factorized one-hot master; it never materializes the large
Cartesian set. It may use only its own conic roots, its own MISOCP states, and
the fixed configurations it has already selected. Jabr's selected vector,
the printed optimum, complete-enumeration truth, and the original-AC state of
an unevaluated configuration are excluded from the master.

## 4. Complete result

The authoritative publication-facing table and full voltage/P/Q audit are in
`results/experiments/jabr_nesta_table_v_misocp_comparison_v6.md`; the paired
JSON retains configurations, bounds, residuals, node counts, timings, source
hashes, and lineage hashes.

Summary:

- 13/13 requested public cases completed.
- 11/11 feasible comparisons independently passed the same original-AC gate;
  the largest power-balance residual was `3.943e-10` MVA and the largest
  limit violation was zero.
- `3_lmbd` and `6_c` were globally infeasible for both methods.
- Method M certified 10/13 cases within the frozen `0.001%` global interval.
- The three honest open intervals are `29_edin = 0.0540217%`,
  `30_fsr = 0.00100236%`, and `39_epri = 0.0116734%`.
- The two methods have the same independently verified economic objective in
  10/11 feasible cases. Method M is strictly worse in none.
- On `29_edin`, Method M returns GO/CC/LC `30/0/0`, original-AC objective
  `29898.0717985`, and matches the paper's rounded MISOCP row. It is
  `0.0560179%` cheaper than this independent Jabr reproduction
  (`29914.8294626`, `28/0/0`). The Method-M global interval remains open, and
  the Jabr paper-row reproduction mismatch is therefore kept **PARTIAL**;
  neither fact is converted into a claim that the paper is wrong.
- The independent Jabr reproduction exactly matches 8/13 printed rows. The
  other five are visible and explicitly `PARTIAL`, rather than silently tuned
  after observing the paper.

The paper contains an internal wording inconsistency: Section IV-B names
`3_lmbd` and `5_pjm` as infeasible, whereas Tables III–V report a feasible
`5_pjm` and identify `6_c` as infeasible. This experiment follows the tables
and actual companion data and records the prose as an apparent typo.

## 5. State quality and effort boundary

Every feasible configuration was re-optimized by the same independent
original-AC solver. Voltage-magnitude and both directed-end branch P/Q errors
use uniform max/RMSE definitions.

Jabr's fixed-integer nonlinear states are consistently much closer to the
independent AC states than Method M's selected lifted MISOCP states. Its
independently reproduced runtimes are also far lower on this native device
model. These are substantive Jabr advantages, not omitted caveats.

Method-M time in the final table is the sum of immutable diagnostic and
certificate-continuation lineage, whereas Jabr time is the reproduced OA
algorithm time. They are factual effort records, not a matched one-shot speed
comparison; no speed win is claimed for Method M.

## 6. Why the three intervals remain open

The numerical audit and scaled perspective/balance formulation removed
invalid recovered primal bounds and allowed ten cases to close. Remaining
failures are not caused by missing AC-feasible incumbents: all three have
independently verified incumbents. They are lower-bound limitations.

- `29_edin` has `2.951e20` metadata configurations. After 11 selected
  partitions, its remaining-space MISOCP floor is still about `16.15` below
  the incumbent. Extra no-goods move this global floor slowly.
- `30_fsr` was spatially branched to 255 solved nodes with exact leaf coverage,
  no missing duals, and maximum solved-leaf violation `2.06e-7`; its
  `0.00100236%` interval is only `2.36e-6` percentage points above the frozen
  threshold and is still correctly **PARTIAL**.
- `39_epri` improved from `0.0126152%` to `0.0116734%` after 28 retained
  partitions. Its remaining-space MISOCP floor, not the incumbent partition,
  remains limiting.

Thus the evidence supports stronger global certification, but not universal
closure or a claim that no-good partitioning scales ideally. Root/global
feasibility cuts and better shared lower bounds remain the technically useful
next direction.

## 7. Paper-usable, non-overstated conclusion

On the complete 13-case public scope printed in Jabr Table V, the matched
experiment obtains 11 independently original-AC-verified feasible comparisons
and two matched global-infeasibility results. The no-PST Method-M extension
supplies globally valid discrete/conic certificates within `0.001%` on 10/13
cases, whereas the reproduced Jabr OAG remains a selected-configuration
consistency metric rather than a global discrete certificate. The two methods
have the same verified objective on 10/11 feasible cases; on `29_edin`, Method
M returns a 30-generator-off incumbent matching the published rounded row and
is about `0.056%` cheaper than this independent Jabr reproduction, while its
own global interval and the Jabr reproduction mismatch remain explicitly
PARTIAL. Conversely, Jabr's fixed-NLP states are consistently closer to the
independent AC states and its reproduced runtimes are far lower on its native
device model. The defensible Method-M advantage is therefore certificate
strength and one better verified incumbent—not speed, lifted-state fidelity,
or superiority of the strict PST Luo decomposition on a no-PST benchmark.

No manuscript file was modified.
