# Case30 Profile-A Fixed-Tap Physical Mechanism

Status: `PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM`

| Metric | Zero tap | Selected `(4,0)` | Change |
| --- | ---: | ---: | ---: |
| AC-feasible objective | 8225.796719 | 6727.221116 | -1498.575603 |
| Active loss (MW) | 15.896657 | 20.848603 | 4.951945 |
| Maximum loading | 100.000% | 98.452% | -1.548 pp |
| Minimum voltage (p.u.) | 0.979261 | 0.979480 | 0.000219 |

The objective benefit remains certified by the independent post-M
objective-ceiling artifact. This record explains the AC-feasible
flow and dispatch mechanism only; it does not search taps or create
a new lower bound, master cut, or optimality claim.

## Largest Generator Redispatch

| Gen | Bus | Zero MW | Selected MW | Change MW |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 218.958 | 271.000 | 52.042 |
| 1 | 2 | 80.339 | 33.249 | -47.090 |
| 2 | 5 | 0.000 | 0.000 | 0.000 |
| 3 | 8 | 0.000 | 0.000 | 0.000 |
| 4 | 11 | 0.000 | 0.000 | 0.000 |
| 5 | 13 | 0.000 | 0.000 | 0.000 |

## Largest Branch-Flow Changes

| Branch | Buses | PST | Zero MVA | Selected MVA | Change MVA | From-P change MW |
| ---: | --- | :---: | ---: | ---: | ---: | ---: |
| 1 | 1-3 | no | 81.381 | 141.581 | 60.200 | 60.536 |
| 3 | 3-4 | no | 76.068 | 132.910 | 56.843 | 55.143 |
| 6 | 4-6 | no | 69.952 | 98.431 | 28.479 | 25.948 |
| 2 | 2-4 | no | 47.039 | 25.553 | -21.486 | -26.600 |
| 5 | 2-6 | no | 62.744 | 43.076 | -19.668 | -20.052 |
| 7 | 5-7 | no | 20.266 | 30.584 | 10.318 | -7.894 |
| 8 | 6-7 | no | 40.536 | 49.169 | 8.632 | 8.330 |
| 4 | 2-5 | no | 86.687 | 78.090 | -8.597 | -8.542 |
| 0 | 1-2 | yes | 138.000 | 129.599 | -8.401 | -8.494 |
| 14 | 4-12 | no | 47.549 | 49.157 | 1.608 | 1.904 |

Preregistration SHA-256: `63e09d55beb8f66682b4d7554d4b2ee725d0596ade8d67a005aa51be2ab98167`
