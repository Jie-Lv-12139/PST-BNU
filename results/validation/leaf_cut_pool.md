# Leaf Relaxation Cut Pool

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `leaf_relaxation_cut_pool`
- limitation: `not attached to an optimization solver`

## Summary

- leaf_count: `2`
- branch_box_count: `10`
- at_cut_count: `40`
- edge_soc_cut_count: `43`
- total_cut_count: `83`

## Interpretation

This export converts validated AT envelope planes and strengthened
Edge-SOC support cuts into solver-neutral affine descriptors. It is a
bridge artifact for future solver integration and is not attached to
an optimization solver or branch-and-cut callback yet.
