# Case30 Congestion-Stress Formal Protocol

- Status: `PASS`
- Plan fingerprint: `c7589a343e7ffb87c3558659ff51528bccd99d3f1a941423ba7da820e3592435`
- PST branches: `(0,17)`, both on cycles
- Tap domains: `(-1,0,1)^2`, step `1.75 deg`, direct cost `0`
- SAA policy: `(1,-1)`
- DRO policy: `(1,0)`
- Deterministic policy: `(1,0)` (policy identity with DRO)

## Calibration

Status `PASS` over 20 by 20 scenarios; candidate-minus-SAA CVaR mean `-0.0898829494`, 95% CI `[-0.0949739732, -0.0847919256]`; mean-cost change fraction `3.4590013e-06`.

## Held-Out Test

Status `PASS` over 36 by 20 scenarios; candidate-minus-SAA CVaR mean `-0.0850166578`, 95% CI `[-0.0884271497, -0.0816061659]`; mean-cost change fraction `3.52751722e-06`.

## Scope

All reported rows are physically feasible fixed-tap AC incumbents under common random numbers and the frozen symmetric tail-quality protocol. They are not claimed as globally optimal solutions of the nonconvex ACOPF.
