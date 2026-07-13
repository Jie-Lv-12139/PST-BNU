# PGLib case30 Scheme-A B1 truth closure

Status: PASS

- status: `PASS`
- baseline commit: `74ea3b3a1e0f26299353f50b8eddab324f322c0d`
- parent AC audit: `results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json`
- placement reference: `results/experiments/pglib_case30_pst2_comparators_pilot.json`
- tap cost: `0.0`
- Kocuk native-bound safety margin: `0.0`
- certificate composition: AC feasible incumbents and full-domain bounds, strengthened only on surviving taps by Kocuk root cut-loop native Gurobi objective bounds
- diagnostic note: dual gap and recovered-primal violation are reported but are not bound-acceptance conditions; certification uses native Gurobi ObjBound, PSD-valid SEP(S), and normalized box coverage

## Kocuk Native-Bound Certificates

| Tap | Status | Gurobi ObjBound | Safety margin | Certified LB | Dual gap | Violation | Min PSD eig | Nodes/solves | Cycle cuts | Time (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| (1, -1) | optimal | 8013.465954414 | 0.000 | 8013.465954414 | 8.014e+03 | 1.487e-04 | 1.000e-08 | 6 | 58 | 9.916 |
| (1, 0) | NODE_LIMIT_OR_STALLED | 8014.973793664 | 0.000 | 8014.973793664 | 1.674e-01 | 5.685e-05 | 1.000e-08 | 7 | 243 | 48.317 |
| (1, 1) | optimal | 8019.615773050 | 0.000 | 8019.615773050 | 8.020e+03 | 7.362e-04 | 1.000e-08 | 6 | 58 | 11.041 |

## B1 Tap Truth Audit

- status: `PASS`
- best feasible tap: `(1, -1)`
- certified truth tap: `(1, -1)`
- global LB: `8013.465954414474`
- global UB: `8013.706667091434`
- global gap (%): `0.0030037620162457652`
- global gap tolerance: `0.001`
- physical tolerance: `1e-06`
- tap separation tolerance: `1e-06`
- coverage status: `COMPLETE`
- objective gap closed: `True`
- strict tap identity certified: `True`
- surviving tap vectors: `((1, -1),)`
- eliminated tap vectors: `((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 0), (0, 1), (1, 0), (1, 1))`
- winner dominance margin: `1.2671265728295111`
- winner self gap: `0.24071267695944698`
- termination: `global_gap_tolerance`

| Tap | Solver status | Physical status | UB | LB | Gap (%) | AC residual | Limit violation | Time (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| (-1, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8403.460651 | 8390.092631 | 0.159078 | 1.097e-12 | 0.000e+00 | 60.005 |
| (-1, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8404.828128 | 8383.487404 | 0.253910 | 6.976e-13 | 0.000e+00 | 60.006 |
| (-1, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8409.581726 | 8392.722446 | 0.200477 | 6.207e-13 | 0.000e+00 | 60.007 |
| (0, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8207.185354 | 8191.956427 | 0.185556 | 6.827e-13 | 0.000e+00 | 60.003 |
| (0, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8208.515471 | 8189.642908 | 0.229914 | 8.909e-13 | 0.000e+00 | 60.006 |
| (0, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8213.233689 | 8199.098293 | 0.172105 | 9.984e-13 | 0.000e+00 | 60.008 |
| (1, -1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8013.706667 | 8013.465954 | 0.003004 | 5.288e-13 | 0.000e+00 | 69.920 |
| (1, 0) | TIME_LIMIT_WITH_SOLUTION | PASS | 8014.989013 | 8014.973794 | 0.000190 | 6.531e-13 | 0.000e+00 | 108.322 |
| (1, 1) | TIME_LIMIT_WITH_SOLUTION | PASS | 8019.667263 | 8019.615773 | 0.000642 | 6.655e-13 | 0.000e+00 | 71.045 |
