# Table-V-Style Public NESTA IEEE-14 Comparison

Status: **PASS_PUBLISHABLE_NARROW_COMPARISON_PARTIAL_CERTIFICATE**

| Method | I/visits | GO | CC | LC | AC objective | LB | gap (%) | AC residual (MVA) | wall (s) | certificate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Jabr 2025 MISOCP-NLP OA reproduction | 2 | 0 | 2 | 0 | 243.993216593 | NA | NA | 3.943e-10 | 0.163819 | PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE |
| Factorized Kocuk method-M joint-root diagnostic | 12 | 0 | 2 | 0 | 243.993216593 | 243.698282158 | 0.120878 | 3.943e-10 | 28.738722 | PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT |

## Independent-AC consistency

| Method | Vm max/RMSE (pu) | P max/RMSE (MW) | Q max/RMSE (Mvar) | relative economic difference |
|---|---|---|---|---:|
| Jabr fixed NLP vs independent original AC | 1.989e-08 / 6.929e-09 | 8.937e-07 / 3.435e-07 | 8.403e-06 / 2.564e-06 | -3.088e-09 |
| Method-M fixed-config Kocuk SOCP vs independent original AC | 1.779e-03 / 6.322e-04 | 1.027e+01 / 4.925e+00 | 4.132e+00 / 1.519e+00 | -1.094e-03 |

## Conclusion

On the frozen public NESTA IEEE-14 discrete AC-OPF case, the independent Jabr MISOCP-NLP reproduction and the truth-isolated factorized Kocuk diagnostic select the same all-generators-on, two-capacitors-on, inductor-off configuration and reproduce the same independently verified original-AC objective 243.993216593. Jabr reaches this configuration in two OA iterations and is clearly more efficient on its native model. The method-M portability extension provides a dual-audited global joint-root lower bound 243.698282158 and a remaining 0.120878% interval, but its strict PST Luo/CGLP/parametric-OBBT certificate is not applicable and is therefore PARTIAL. The defensible result is independent agreement and certificate transparency, not a speed or economic advantage over Jabr.

Runtime is reported as fact only. Jabr uses IPOPT plus Gurobi 13.0.0;
the method-M diagnostic uses CVXPY/Clarabel plus Gurobi 13.0.2.
The method-M row is a no-PST portability diagnostic and remains PARTIAL.

JSON SHA-256: `4a6c389559b1beb1f57054cd0417bdc8917288c05c189ab313eb6364425b6a7f`
