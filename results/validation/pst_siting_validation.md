# PST Siting Sizing Validation

Status: PASS

## Domain

- candidate_sites: `((51, 1), (51, 3), (52, 11))`
- candidate_count: `24`
- size_options: `('small-angle', 'medium-angle')`

## Selected Candidate

- status: `optimal`
- best_site: `(51, 1)`
- best_size_name: `small-angle`
- best_tap: `0`
- objective: `0.0811236279`

## Size Options

| name | rating_mva | tap_values | step_deg | install_cost |
| --- | ---: | --- | ---: | ---: |
| small-angle | 0.500 | `(-1, 0, 1)` | 1.250 | 0.001000 |
| medium-angle | 1.000 | `(-2, -1, 0, 1, 2)` | 2.500 | 0.004000 |

## Candidate Table

| site | size | tap | status | residual | v_min | v_max | loss | objective |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| (51, 1) | small-angle | 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0811236279 |
| (51, 3) | small-angle | 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0811236279 |
| (52, 11) | small-angle | 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0811236279 |
| (51, 1) | medium-angle | 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0841236279 |
| (51, 3) | medium-angle | 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0841236279 |
| (52, 11) | medium-angle | 0 | converged | 1.045e-09 | 1.03937753 | 1.04000000 | 0.0000806544 | 0.0841236279 |
| (51, 3) | small-angle | -1 | converged | 1.308e-11 | 1.03931795 | 1.04000000 | 0.0054009609 | 0.0886460351 |
| (51, 3) | small-angle | 1 | converged | 1.540e-11 | 1.03932076 | 1.04000000 | 0.0054009608 | 0.0887143395 |
| (52, 11) | small-angle | -1 | converged | 1.151e-11 | 1.03935979 | 1.04000000 | 0.0062414762 | 0.0894293222 |
| (52, 11) | small-angle | 1 | converged | 1.213e-11 | 1.03935907 | 1.04000000 | 0.0062414762 | 0.0894972134 |
| (51, 1) | small-angle | -1 | converged | 2.087e-11 | 1.03934360 | 1.04000000 | 0.0088871383 | 0.0921564570 |
| (51, 1) | small-angle | 1 | converged | 2.299e-11 | 1.03934295 | 1.04000000 | 0.0088871383 | 0.0922247615 |
| (51, 3) | medium-angle | -1 | converged | 1.902e-10 | 1.03914201 | 1.04000000 | 0.0213593483 | 0.1078759907 |
| (51, 3) | medium-angle | 1 | converged | 1.956e-10 | 1.03914765 | 1.04000000 | 0.0213593481 | 0.1079443096 |
| (52, 11) | medium-angle | -1 | converged | 1.777e-10 | 1.03930584 | 1.04000000 | 0.0247210096 | 0.1111223632 |
| (52, 11) | medium-angle | 1 | converged | 1.730e-10 | 1.03930439 | 1.04000000 | 0.0247210096 | 0.1111906680 |
| (51, 1) | medium-angle | -1 | converged | 3.512e-10 | 1.03924116 | 1.04000000 | 0.0353023986 | 0.1218676653 |
| (51, 1) | medium-angle | 1 | converged | 3.504e-10 | 1.03923986 | 1.04000000 | 0.0353023987 | 0.1219359786 |
| (51, 3) | medium-angle | -2 | converged | 4.099e-09 | 1.03842995 | 1.04000000 | 0.0851549247 | 0.1742179974 |
| (51, 3) | medium-angle | 2 | converged | 4.206e-09 | 1.03844537 | 1.04000000 | 0.0851549243 | 0.1742864631 |
| (52, 11) | medium-angle | -2 | converged | 7.406e-09 | 1.03865216 | 1.04000000 | 0.0985951711 | 0.1874309791 |
| (52, 11) | medium-angle | 2 | converged | 7.676e-09 | 1.03866766 | 1.04000000 | 0.0985951712 | 0.1874995917 |
| (51, 1) | medium-angle | -2 | converged | 3.841e-13 | 1.03860033 | 1.04000000 | 0.1409005850 | 0.2300564035 |
| (51, 1) | medium-angle | 2 | converged | 6.737e-13 | 1.03861534 | 1.04000000 | 0.1409005850 | 0.2301247646 |

## Interpretation

This is the first closed-loop numerical PST siting/sizing prototype.
The master domain is finite: site, size option, and tap. Each fixed
choice calls the 54-node AC power-flow subproblem. The present size
model changes tap range, phase step, rating label, and install cost;
thermal capacity constraints are still a future strengthening step.
