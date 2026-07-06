# Edge SOC Conic Support Sweep

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `edge_soc_conic_support_sweep`
- limitation: `not a full network SOCP solve`

## Summary

- box_count: `10`
- closed_box_count: `10`
- max_strengthened_gap: `1.055513e-08`
- min_gap_reduction: `2.783347e-02`

## Per-Box Trace

| box | init_vertices | strong_vertices | init_gap | strong_gap | gap_reduction |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 1 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 2 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 3 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 4 | 21 | 95 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 5 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 6 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 7 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 8 | 26 | 120 | 2.787e-02 | 1.056e-08 | 2.787e-02 |
| 9 | 21 | 49 | 2.783e-02 | 1.042e-08 | 2.783e-02 |

## Interpretation

Each row derives a local Edge-SOC support objective from that box's
worst initial LP vertex, then compares the strengthened LP minimum
with the analytic local conic support lower bound. PASS means every
case54 leaf-edge box closes to the requested tolerance, without
claiming a full network SOCP solve.
