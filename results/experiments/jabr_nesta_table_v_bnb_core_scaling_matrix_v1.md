# Jabr Table-V B&B core-scaling matrix v1

Status: **PASS_COMPLETE_13_CASE_CORE_SCALING_MATRIX**
Cases: 13; immutable matrix wall time: 3346.860499916016 s

Finalization note: the frozen matrix runner completed and wrote the JSON, then its Markdown formatter raised `TypeError: str.format() got multiple values for keyword argument 'method'`. This finalizer verified every case hash and check before creating only this Markdown file; no solver result or JSON field was rewritten.

## Aggregate

| Method | Cores | Same terminal | Same selector | Global terminal | Geomean speedup* | Faster/slower |
|---|---:|---:|---:|---:|---:|---:|
| Method M MISOCP | 1 | 13/13 | 13/13 | 9/13 | 1x | 0/0 |
| Method M MISOCP | 4 | 11/13 | 9/13 | 7/13 | 1.149x | 6/5 |
| Method M MISOCP | 8 | 11/13 | 8/13 | 7/13 | 1.134x | 7/4 |
| Exact AC-MIQCP | 1 | 13/13 | 13/13 | 5/13 | 1x | 0/0 |
| Exact AC-MIQCP | 4 | 13/13 | 10/13 | 5/13 | 1.185x | 6/7 |
| Exact AC-MIQCP | 8 | 13/13 | 7/13 | 5/13 | 1.252x | 6/7 |

## Full factual table

| Case | Method | Cores | Terminal | Status-comparable | Same selector | Time (s) | Speedup* | Nodes | Gap (%) | AC objective |
|---|---|---:|---|---|---|---:|---:|---:|---:|---:|
| case3_lmbd | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.0448291 | 1x | 0.0 | -- | None |
| case3_lmbd | M-MISOCP | 4 | GLOBAL_TERMINAL | True | True | 0.0533502 | 0.8403x | 0.0 | -- | None |
| case3_lmbd | M-MISOCP | 8 | GLOBAL_TERMINAL | True | True | 0.0415442 | 1.079x | 0.0 | -- | None |
| case3_lmbd | AC-MIQCP | 1 | GLOBAL_TERMINAL | True | True | 0.000247955 | 1x | 0.0 | -- | None |
| case3_lmbd | AC-MIQCP | 4 | GLOBAL_TERMINAL | True | True | 0.000187874 | 1.32x | 0.0 | -- | None |
| case3_lmbd | AC-MIQCP | 8 | GLOBAL_TERMINAL | True | True | 0.000177145 | 1.4x | 0.0 | -- | None |
| case4_gs | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.0319128 | 1x | 1.0 | 0.00021925 | 111.94213563447063 |
| case4_gs | M-MISOCP | 4 | GLOBAL_TERMINAL | True | True | 0.0582692 | 0.5477x | 1.0 | 0.00021925 | 111.94213563447063 |
| case4_gs | M-MISOCP | 8 | GLOBAL_TERMINAL | True | True | 0.0319192 | 0.9998x | 1.0 | 0.00021925 | 111.94213563447063 |
| case4_gs | AC-MIQCP | 1 | GLOBAL_TERMINAL | True | True | 0.113436 | 1x | 351.0 | 0.000178034 | 111.94213563447063 |
| case4_gs | AC-MIQCP | 4 | GLOBAL_TERMINAL | True | True | 0.0779681 | 1.455x | 79.0 | 0.000744081 | 111.94213563447063 |
| case4_gs | AC-MIQCP | 8 | GLOBAL_TERMINAL | True | True | 0.075114 | 1.51x | 163.0 | 0.000191779 | 111.94213563447063 |
| case5_pjm | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.058197 | 1x | 1.0 | 0 | 17504.242602365288 |
| case5_pjm | M-MISOCP | 4 | GLOBAL_TERMINAL | True | True | 0.0596183 | 0.9762x | 1.0 | 0 | 17504.242602365288 |
| case5_pjm | M-MISOCP | 8 | GLOBAL_TERMINAL | True | True | 0.0724208 | 0.8036x | 1.0 | 0 | 17504.242602365288 |
| case5_pjm | AC-MIQCP | 1 | GLOBAL_TERMINAL | True | True | 8.61549 | 1x | 36519.0 | 0.000993974 | 17494.970630662385 |
| case5_pjm | AC-MIQCP | 4 | GLOBAL_TERMINAL | True | True | 5.84973 | 1.473x | 92725.0 | 0.000592983 | 17494.970630662385 |
| case5_pjm | AC-MIQCP | 8 | GLOBAL_TERMINAL | True | True | 2.33755 | 3.686x | 32866.0 | 3.32147e-05 | 17494.970630662385 |
| case6_c | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.0541798 | 1x | 1.0 | -- | None |
| case6_c | M-MISOCP | 4 | GLOBAL_TERMINAL | True | True | 0.0547494 | 0.9896x | 1.0 | -- | None |
| case6_c | M-MISOCP | 8 | GLOBAL_TERMINAL | True | True | 0.0560771 | 0.9662x | 1.0 | -- | None |
| case6_c | AC-MIQCP | 1 | GLOBAL_TERMINAL | True | True | 0.171493 | 1x | 74.0 | -- | None |
| case6_c | AC-MIQCP | 4 | GLOBAL_TERMINAL | True | True | 0.0736299 | 2.329x | 1.0 | -- | None |
| case6_c | AC-MIQCP | 8 | GLOBAL_TERMINAL | True | True | 0.107624 | 1.593x | 14.0 | -- | None |
| case6_ww | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.185278 | 1x | 6.0 | 1.45511e-14 | 3125.529962048294 |
| case6_ww | M-MISOCP | 4 | GLOBAL_TERMINAL | True | True | 0.176244 | 1.051x | 36.0 | 0 | 3125.529962048294 |
| case6_ww | M-MISOCP | 8 | GLOBAL_TERMINAL | True | True | 0.175454 | 1.056x | 36.0 | 0 | 3125.529962048294 |
| case6_ww | AC-MIQCP | 1 | GLOBAL_TERMINAL | True | True | 0.516603 | 1x | 677.0 | 0.00097225 | 3125.529962048294 |
| case6_ww | AC-MIQCP | 4 | GLOBAL_TERMINAL | True | True | 0.374307 | 1.38x | 826.0 | 0.000162991 | 3125.529962048294 |
| case6_ww | AC-MIQCP | 8 | GLOBAL_TERMINAL | True | True | 0.343906 | 1.502x | 2037.0 | 0.000493489 | 3125.529962048294 |
| case9_wscc | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.156594 | 1x | 3.0 | 2.7669e-09 | 5295.105262008021 |
| case9_wscc | M-MISOCP | 4 | GLOBAL_TERMINAL | True | False | 0.150311 | 1.042x | 13.0 | 2.8125e-07 | 5295.105262007998 |
| case9_wscc | M-MISOCP | 8 | GLOBAL_TERMINAL | True | False | 0.154177 | 1.016x | 13.0 | 2.8125e-07 | 5295.105262007998 |
| case9_wscc | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0002 | 1x | 129075.0 | 0.00140893 | 5295.105262008021 |
| case9_wscc | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | True | 60.0004 | 1x | 226646.0 | 0.0356781 | 5295.105262008021 |
| case9_wscc | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.001 | 1x | 445940.0 | 0.0267506 | 5295.105262007998 |
| case14_ieee | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.332787 | 1x | 4.0 | 2.36417e-08 | 243.99321659326046 |
| case14_ieee | M-MISOCP | 4 | PARTIAL_OR_LIMIT | False | False | 0.366356 | -- | 14.0 | 0.00560694 | 244.00698326929225 |
| case14_ieee | M-MISOCP | 8 | PARTIAL_OR_LIMIT | False | False | 0.360746 | -- | 14.0 | 0.00560694 | 244.00698326929225 |
| case14_ieee | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0001 | 1x | 98227.0 | 2.61006 | 244.00698326929225 |
| case14_ieee | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | False | 60.0006 | 1x | 331215.0 | 0.0517518 | 243.99321659326046 |
| case14_ieee | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.002 | 1x | 379215.0 | 0.0452916 | 243.99321659326046 |
| case24_ieee_rts | M-MISOCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.7682 | 1x | 705.0 | 0.00429988 | 54941.01040856198 |
| case24_ieee_rts | M-MISOCP | 4 | PARTIAL_OR_LIMIT | True | True | 60.5335 | 1.004x | 2184.0 | 0.00429976 | 54941.01040856198 |
| case24_ieee_rts | M-MISOCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.5302 | 1.004x | 2881.0 | 0.00430013 | 54941.01040856198 |
| case24_ieee_rts | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0001 | 1x | 14182.0 | 4.96159 | 56717.54958792268 |
| case24_ieee_rts | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | False | 60.0006 | 1x | 47365.0 | 0.687443 | 54978.88340528551 |
| case24_ieee_rts | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.0043 | 0.9999x | 53081.0 | 0.542274 | 54942.52793753093 |
| case29_edin | M-MISOCP | 1 | PARTIAL_OR_LIMIT | True | True | 61.333 | 1x | 31.0 | -- | None |
| case29_edin | M-MISOCP | 4 | PARTIAL_OR_LIMIT | True | True | 61.2743 | 1.001x | 257.0 | -- | None |
| case29_edin | M-MISOCP | 8 | PARTIAL_OR_LIMIT | True | True | 61.2423 | 1.001x | 302.0 | -- | None |
| case29_edin | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0004 | 1x | 4591.0 | 0.996417 | 29898.433265814136 |
| case29_edin | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | False | 60.0037 | 0.9999x | 9222.0 | 1.35456 | 29911.245644816976 |
| case29_edin | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.0024 | 1x | 6094.0 | 0.278079 | 29898.071798503548 |
| case30_as | M-MISOCP | 1 | PARTIAL_OR_LIMIT | True | True | 1.82614 | 1x | 12.0 | 0.00309067 | 803.0788914585212 |
| case30_as | M-MISOCP | 4 | PARTIAL_OR_LIMIT | True | True | 1.54349 | 1.183x | 48.0 | 0.00311888 | 803.0788914585212 |
| case30_as | M-MISOCP | 8 | PARTIAL_OR_LIMIT | True | True | 1.37859 | 1.325x | 48.0 | 0.00311888 | 803.0788914585212 |
| case30_as | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0001 | 1x | 6564.0 | 41.4283 | 803.0543452858742 |
| case30_as | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | True | 60.0022 | 1x | 11416.0 | 1.76939 | 803.0543452858742 |
| case30_as | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.0027 | 1x | 4735.0 | 1.39197 | 803.054345285874 |
| case30_fsr | M-MISOCP | 1 | PARTIAL_OR_LIMIT | True | True | 1.03144 | 1x | 17.0 | 0.00229638 | 574.2668730285393 |
| case30_fsr | M-MISOCP | 4 | PARTIAL_OR_LIMIT | True | True | 1.05063 | 0.9817x | 135.0 | 0.00229635 | 574.2668730285393 |
| case30_fsr | M-MISOCP | 8 | PARTIAL_OR_LIMIT | True | True | 1.11191 | 0.9276x | 133.0 | 0.00229695 | 574.2668730285393 |
| case30_fsr | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0002 | 1x | 3873.0 | 1.94478 | 574.2668730285393 |
| case30_fsr | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | True | 60.0011 | 1x | 8701.0 | 1.2578 | 574.2668730285393 |
| case30_fsr | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | True | 60.0018 | 1x | 4143.0 | 1.03529 | 574.2668730285393 |
| case30_ieee | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 0.651518 | 1x | 10.0 | 1.47405e-06 | 204.47878217164003 |
| case30_ieee | M-MISOCP | 4 | PARTIAL_OR_LIMIT | False | False | 2.01854 | -- | 151.0 | 0.029641 | 204.53778898698403 |
| case30_ieee | M-MISOCP | 8 | PARTIAL_OR_LIMIT | False | False | 1.63754 | -- | 149.0 | 0.0230371 | 204.52409492952384 |
| case30_ieee | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0002 | 1x | 19266.0 | 1.13267 | 204.47878217164003 |
| case30_ieee | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | True | 60.001 | 1x | 45124.0 | 1.28712 | 204.47878217164003 |
| case30_ieee | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | True | 60.0054 | 0.9999x | 72852.0 | 1.00069 | 204.47878217164003 |
| case39_epri | M-MISOCP | 1 | GLOBAL_TERMINAL | True | True | 46.1194 | 1x | 339.0 | 0.000683952 | 96501.5558147238 |
| case39_epri | M-MISOCP | 4 | GLOBAL_TERMINAL | True | False | 5.70428 | 8.085x | 171.0 | 0 | 96498.7303712158 |
| case39_epri | M-MISOCP | 8 | GLOBAL_TERMINAL | True | False | 12.8901 | 3.578x | 454.0 | 0.000786886 | 96499.39487264723 |
| case39_epri | AC-MIQCP | 1 | PARTIAL_OR_LIMIT | True | True | 60.0064 | 1x | 2440.0 | 0.761788 | 96498.7303712158 |
| case39_epri | AC-MIQCP | 4 | PARTIAL_OR_LIMIT | True | True | 60.0013 | 1x | 3206.0 | 0.488978 | 96498.7303712158 |
| case39_epri | AC-MIQCP | 8 | PARTIAL_OR_LIMIT | True | False | 60.0061 | 1x | 2108.0 | 0.716853 | 96499.50781186484 |

## Frozen full-flow Amdahl diagnostic

| Case | Frozen full flow (s) | MISOCP kernel (s) | Kernel share (%) | Perfect 4-core ceiling | Perfect 8-core ceiling |
|---|---:|---:|---:|---:|---:|
| case3_lmbd | 1.68781 | 0.0495028 | 2.933 | 1.022x | 1.026x |
| case4_gs | 1.08149 | 0.102602 | 9.487 | 1.077x | 1.091x |
| case5_pjm | 34.2494 | 0.718394 | 2.098 | 1.016x | 1.019x |
| case6_c | 1.31673 | 0.104978 | 7.973 | 1.064x | 1.075x |
| case6_ww | 4.5598 | 0.431301 | 9.459 | 1.076x | 1.09x |
| case9_wscc | 62.4122 | 0.243192 | 0.3897 | 1.003x | 1.003x |
| case14_ieee | 309.731 | 0.394843 | 0.1275 | 1.001x | 1.001x |
| case24_ieee_rts | 315.624 | 1.76302 | 0.5586 | 1.004x | 1.005x |
| case29_edin | 1802.32 | 373.465 | 20.72 | 1.184x | 1.221x |
| case30_as | 327.409 | 1.43898 | 0.4395 | 1.003x | 1.004x |
| case30_fsr | 961.69 | 5.39464 | 0.561 | 1.004x | 1.005x |
| case30_ieee | 635.634 | 2.65686 | 0.418 | 1.003x | 1.004x |
| case39_epri | 1800.02 | 11.7894 | 0.655 | 1.005x | 1.006x |

## Evidence-bounded interpretation

- Method-M MISOCP has 4-core and 8-core geometric-mean kernel speedups of 1.149x and 1.134x on same-terminal rows. The strongest individual signal is case39_epri: 46.12 s at one core, 5.70 s at four cores, and 12.89 s at eight cores; more cores are not monotonically better.
- Exact AC-MIQCP has 4-core and 8-core geometric-mean kernel speedups of 1.185x and 1.252x. On hard 60-second rows, wall time is fixed by the limit, so the meaningful output is the bound/gap and independently AC-verified incumbent, not nominal speedup.
- Method M changes selector or terminal class on several multicore rows. Those outcomes are retained. In particular, case14_ieee and case30_ieee are globally terminal at one core but numerically partial at four/eight cores under the same cut pool, so no multicore robustness claim is supported.
- The frozen full-flow phase shares show why kernel parallelism usually cannot accelerate the whole decomposition much: most cases spend their wall time in root/cut generation, fixed-partition work, and especially independent original-AC verification. case39_epri is the exception where the MISOCP kernel is material and four cores help substantially.
- One run per treatment on one host is exploratory scaling evidence, not a statistical performance study. The defensible paper claim remains certificate coverage and incumbent robustness; multicore speed is a secondary, case-dependent engineering result.

*Speedup is descriptive and shown only against core 1 when the terminal class matches. The Amdahl rows are upper-bound diagnostics based on frozen single-core phase shares, not measured end-to-end multicore runs.

Immutable JSON SHA-256: 7c3e4b16ab2e17a8fa579f493ad66b3cb74102766bd35f1a55bcd06e74b7b268
