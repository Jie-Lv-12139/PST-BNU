# Jabr/NESTA IEEE-14 Short End-to-End Preflight

Status: **PASS_PIPELINE_PARTIAL_GLOBALITY**
Jabr reproduction: `optimal`; globality `PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE`
OA iterations: `2`
Switching: GO=`0`, CC=`2`, LC=`0`
Physical levels (Mvar): capacitors `[10.0, 12.0]`, inductors `[0.0]`
Jabr fixed-NLP quadratic cost: `243.9932158397`
Independent original-AC cost: `243.99321659326046`
Independent original-AC status/gap: `TIME_LIMIT_WITH_SOLUTION` / `0.016524330367322346%`
Independent original-AC residual: `3.9428229871242034e-10 MVA`
Voltage max/RMSE: `1.9888455105032676e-08` / `6.928762038040642e-09 pu`
Branch P max/RMSE: `8.936508208989835e-07` / `3.4345950349548063e-07 MW`
Branch Q max/RMSE: `8.403241941401518e-06` / `2.5644192602983554e-06 Mvar`

The fixed integer Jabr NLP and the independently implemented original-AC model
agree to numerical tolerance. The 120-second original-AC run retains a nonzero
global interval, so global discrete optimality remains PARTIAL. This preflight is
a pipeline/semantics gate, not a publishable timing result.

JSON SHA-256: `9ce6cb4c0c66be89ed13ffd13c337d010d930b7b8851bf270e0c85c733926e12`
