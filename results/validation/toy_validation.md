# Toy Decomposition Validation

Status: PASS

## Exhaustive Truth

- best_y: `(0, 0)`
- objective: `4.8000000000`
- risk: `4.8000000000`
- first_stage_cost: `0.0000000000`

## Decomposition Result

- best_y: `(0, 0)`
- objective: `4.8000000000`
- lower_bound: `4.8000000000`
- iterations: `2`
- aggregate_cuts: `2`
- all_cuts_valid: `True`

## Iteration Trace

| iter | master_y | lower_bound | true_objective | cut_valid |
| ---: | --- | ---: | ---: | --- |
| 1 | `(0, 0)` | 0.0000000000 | 4.8000000000 | True |
| 2 | `(1, 0)` | 3.8500000000 | 5.6500000000 | True |

## Interpretation

The toy LP recourse is small enough to enumerate exactly. The
decomposition result matches exhaustive truth and every aggregate cut
was checked against every binary first-stage vector.
