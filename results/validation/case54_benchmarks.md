# Case54 PST Benchmark

Status: PASS

## Benchmark Table

| scenario | sites | sizes | candidates | converged | capacity | objective | seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| no_pst_baseline | 0 | 0 | 1 | 1 | 0 | 0.0801236279 | 0.057293 |
| fixed_site_tap | 1 | 1 | 3 | 1 | 2 | 0.0811236279 | 0.224977 |
| site_ablation | 3 | 1 | 9 | 3 | 6 | 0.0811236279 | 0.673055 |
| siting_sizing | 3 | 2 | 24 | 6 | 18 | 0.0811236279 | 1.925245 |
| scale_sites_1 | 1 | 2 | 8 | 2 | 6 | 0.0811236279 | 0.677553 |
| scale_sites_3 | 3 | 2 | 24 | 6 | 18 | 0.0811236279 | 1.929887 |
| scale_sites_6 | 6 | 2 | 48 | 12 | 36 | 0.0811236279 | 3.912560 |

## Interpretation

This benchmark records no-PST, fixed-site, site-ablation,
site-and-size, and site-domain scaling rows. Wall-clock times are
single-run diagnostics, not a statistically rigorous performance claim.
