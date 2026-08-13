# Jabr Table-V long-wall hard B&B campaign v1

Status: **PASS_TEN_HOUR_EVIDENCE_CAMPAIGN**
Cumulative evidenced experiment wall: 38651.4 s (10.7365 h)
New long-campaign group wall: 20849 s

The prior 4-PST case14 probe appears only in the non-overlapping runtime ledger; it is not pooled into the Jabr method comparison.

| Group | Case | Method | Group wall (s) | 1-core LB | 4-core LB | 8-core LB | 1/4/8 certified AC gap (%) | Status |
|---|---|---|---:|---:|---:|---:|---|---|
| case24_method_m | case24_ieee_rts | Method M MISOCP | 709.618 | 54938.25629194399 | 54938.25623442756 | 54938.25624485574 | 0.0050129/0.00062876/0.0050129 | PASS_VALID_HARD_BNB_GROUP |
| case24_exact_miqcp | case24_ieee_rts | Exact AC-MIQCP | 3060.97 | 54411.52270902269 | 54841.65985037763 | 54856.09788984376 | 1.2219/0.18083/0.15455 | PASS_VALID_HARD_BNB_GROUP |
| case29_method_m | case29_edin | Method M MISOCP | 2855.64 | 29881.315020880284 | None | 29881.31521169051 | --/--/-- | PASS_VALID_HARD_BNB_GROUP |
| case29_exact_miqcp | case29_edin | Exact AC-MIQCP | 2940.35 | 29795.535399926157 | 29843.942211581365 | 29818.871491560425 | 0.34295/0.18225/0.2649 | PASS_VALID_HARD_BNB_GROUP |
| case30_as_exact_miqcp | case30_as | Exact AC-MIQCP | 2820.64 | 552.8402546622227 | 793.0760945302488 | 798.1428007793065 | 31.158/1.2425/0.61161 | PASS_VALID_HARD_BNB_GROUP |
| case30_fsr_exact_miqcp | case30_fsr | Exact AC-MIQCP | 2820.62 | 567.214617020979 | 569.5644731988298 | 571.3760025020972 | 1.228/0.81885/0.5034 | PASS_VALID_HARD_BNB_GROUP |
| case30_ieee_exact_miqcp | case30_ieee | Exact AC-MIQCP | 2821.11 | 203.04279645133767 | 202.94521412442955 | 203.40778920474995 | 0.70227/0.74999/0.52377 | PASS_VALID_HARD_BNB_GROUP |
| case39_exact_miqcp | case39_epri | Exact AC-MIQCP | 2820.08 | 96102.78390800087 | 96282.19031884421 | 96280.85770048136 | 0.41031/0.2244/0.22578 | PASS_VALID_HARD_BNB_GROUP |

## Claim boundary

The long campaign is a deterministic, one-host, one-replicate certificate/robustness probe. It supports factual statements about returned bounds, gaps, selectors, AC residuals and runtimes; it does not establish statistical parallel speedup or merge the no-PST Jabr scope with the 4-PST case14 scope.

JSON SHA-256: a4fb575a3fbc08074742082e6245fffc8cad76daa93fc66da0e554ee25bfec9a
