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

## Capacity Gate

- status `converged` means AC residual and PST MVA rating both pass.
- status `capacity_violation` means the AC solve converged but the
  selected size rating is smaller than the computed PST branch MVA.

## Size Options

| name | rating_mva | tap_values | step_deg | install_cost |
| --- | ---: | --- | ---: | ---: |
| small-angle | 0.500 | `(-1, 0, 1)` | 1.250 | 0.001000 |
| medium-angle | 1.000 | `(-2, -1, 0, 1, 2)` | 2.500 | 0.004000 |

## Candidate Table

| site | size | tap | status | pst_mva | margin | residual | objective |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| (51, 1) | small-angle | 0 | converged | 0.11748190 | 0.38251810 | 1.045e-09 | 0.0811236279 |
| (51, 3) | small-angle | 0 | converged | 0.09400912 | 0.40599088 | 1.045e-09 | 0.0811236279 |
| (52, 11) | small-angle | 0 | converged | 0.07566070 | 0.42433930 | 1.045e-09 | 0.0811236279 |
| (51, 1) | medium-angle | 0 | converged | 0.11748190 | 0.88251810 | 1.045e-09 | 0.0841236279 |
| (51, 3) | medium-angle | 0 | converged | 0.09400912 | 0.90599088 | 1.045e-09 | 0.0841236279 |
| (52, 11) | medium-angle | 0 | converged | 0.07566070 | 0.92433930 | 1.045e-09 | 0.0841236279 |
| (51, 3) | small-angle | 1 | capacity_violation | 1.16976898 | -0.66976898 | 1.540e-11 | 1000.7584833163 |
| (51, 3) | small-angle | -1 | capacity_violation | 1.31943203 | -0.81943203 | 1.308e-11 | 1000.9080780606 |
| (52, 11) | small-angle | 1 | capacity_violation | 1.38024967 | -0.88024967 | 1.213e-11 | 1000.9697468849 |
| (52, 11) | small-angle | -1 | capacity_violation | 1.50077296 | -1.00077296 | 1.151e-11 | 1001.0902022779 |
| (51, 3) | medium-angle | 1 | capacity_violation | 2.41220280 | -1.41220280 | 1.956e-10 | 1001.5201471087 |
| (51, 1) | small-angle | 1 | capacity_violation | 1.96575031 | -1.46575031 | 2.299e-11 | 1001.5579750742 |
| (51, 3) | medium-angle | -1 | capacity_violation | 2.56199544 | -1.56199544 | 1.902e-10 | 1001.6698714336 |
| (51, 1) | small-angle | -1 | capacity_violation | 2.15287262 | -1.65287262 | 2.087e-11 | 1001.7450290798 |
| (52, 11) | medium-angle | 1 | capacity_violation | 2.81947381 | -1.81947381 | 1.730e-10 | 1001.9306644786 |
| (52, 11) | medium-angle | -1 | capacity_violation | 2.94004779 | -1.94004779 | 1.777e-10 | 1002.0511701540 |
| (51, 1) | medium-angle | 1 | capacity_violation | 4.02292824 | -3.02292824 | 3.504e-10 | 1003.1448642203 |
| (51, 1) | medium-angle | -1 | capacity_violation | 4.21014757 | -3.21014757 | 3.512e-10 | 1003.3320152309 |
| (51, 3) | medium-angle | 2 | capacity_violation | 4.89710518 | -3.89710518 | 4.206e-09 | 1004.0713916426 |
| (51, 3) | medium-angle | -2 | capacity_violation | 5.04697530 | -4.04697530 | 4.099e-09 | 1004.2211932956 |
| (52, 11) | medium-angle | 2 | capacity_violation | 5.69730361 | -4.69730361 | 7.676e-09 | 1004.8848031994 |
| (52, 11) | medium-angle | -2 | capacity_violation | 5.81790923 | -4.81790923 | 7.406e-09 | 1005.0053402075 |
| (51, 1) | medium-angle | 2 | capacity_violation | 8.13655089 | -7.13655089 | 6.737e-13 | 1007.3666756564 |
| (51, 1) | medium-angle | -2 | capacity_violation | 8.32384462 | -7.32384462 | 3.841e-13 | 1007.5539010230 |

## Interpretation

This is the first closed-loop numerical PST siting/sizing prototype.
The master domain is finite: site, size option, and tap. Each fixed
choice calls the 54-node AC power-flow subproblem. The present size
model changes tap range, phase step, rating, and install cost. Thermal
feasibility is now enforced on the selected PST branch apparent MVA.
