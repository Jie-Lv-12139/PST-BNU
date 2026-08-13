# IEEE 14-Bus Literature Comparison

Overall status: **COMPLETE**

## Frozen setting

- Meshed PGLib IEEE 14-bus network; existing restoration pressure profile.
- PST cycle branches: `(0, 2, 5, 9)`.
- Four PSTs, 13 positions each, 2.5 degrees per position, range +/-15 degrees.
- Direct tap cost: `0.0`; no topology, line, generator, or cost changes.

## Comparison table

| Method | Tap | AC objective | LB | Gap (%) | V max/RMSE | P max/RMSE | Q max/RMSE | AC residual | Visited | Time (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M | `(2, -6, 5, 1)` | 3259.3 | 2375.62 | 27.1127 | 2.22045e-16/1.59788e-16 | 1.98952e-13/7.12988e-14 | 7.53175e-13/1.86131e-13 | 2.98401e-11 | 651 | 5424.21 |
| Chowdhury-adapted MISOCP | `(3, -1, 0, 1)` | NA | 3213.59 | 0.000111493 | NA/NA | NA/NA | NA/NA | NA | NA | 31.6772 |
| Exact discrete AC-MIQCP | `(2, 4, -5, 1)` | 3259.3 | 2571.09 | 21.1154 | 4.44089e-16/1.18688e-16 | 2.13163e-12/4.81034e-13 | 5.00933e-13/1.66865e-13 | 2.95977e-11 | NA | 14400.1 |

## Model boundaries

- Group A is a documented one-hot PST extension of Chowdhury equations (14)-(17). The source paper is continuous and names mixed-integer OPF as future work.
- Hayward's three-phase SHT placement/NPV model is not device- or objective-equivalent to zero-cost transmission PST operation. Group B therefore uses the stronger exact discrete AC-MIQCP benchmark instead of a misleading transplant.
- Every reported voltage/flow error uses the same fresh fixed-tap original-AC reference and directed branch-end definition from the preregistration.

## Paper-ready conclusion

On the frozen case14 restoration instance, the strict Kocuk-Luo method retained an independently AC-feasible incumbent and a complete strict/integrated/branching certificate chain. The Chowdhury cyclic-envelope PST adaptation exhibited a material AC-consistency or physical verification deficit under the preregistered metrics, while the exact factorized discrete AC-MIQCP supplied the stronger discrete operational benchmark. Runtime is descriptive only; no speed superiority is claimed.

## Integrity checks

- group_a_real_solver_run: **PASS**
- group_a_independent_original_ac_attempted: **PASS**
- group_b_real_solver_run: **PASS**
- group_b_has_independent_original_ac: **PASS**
- proposed_method_fresh_original_ac: **PASS**
- proposed_method_certificate_chain: **PASS**
- material_proposed_advantage: **PASS**
- zero_direct_tap_cost_and_13_positions: **PASS**
- no_cartesian_truth_entered_proposed_master: **PASS**

Source JSON: `results/experiments/case14_literature_comparison_timeprobe_4h_v1.json`
Source JSON SHA-256: `7f648e2f773876674ca9fbf6200bd6864a0c6329ccc2fd404fb0693872fbdd95`
