# Kocuk Migration Audit

Status: PASS

## Material Passport

- artifact_type: `migration_audit`
- verdict: `partial_migration_map_only`
- source_scope: `../17 分支定界+移相变压器/src/kocuk_bim`

## Component Matrix

| component | upstream_file | upstream_token | current_status | blocking |
| --- | --- | --- | --- | --- |
| tap_endogenous_selector | `tap_endogenous.py` | `tap_exact_one:found` | concept_ported | False |
| solver_dependency | `tap_endogenous.py` | `gurobipy:found` | not_ported | True |
| bim_socp_relaxation | `socp_model.py` | `BIMSOCPModel:found` | not_ported | True |
| spatial_branching | `spatial_bc.py` | `SpatialBranchAndCut:found` | not_ported | True |
| strong_cut_semantics | `spatial_bc.py` | `kocuk_spatial_branch_and_cut_best_lower_bound:found` | not_ported | True |

## Overclaim Guard

The current finite no-good cuts are not strong SOCP/Benders cuts.
They certify only the evaluated finite candidate domain. A Transactions
claim still needs the BIM SOCP relaxation, spatial branching, and solver
backed lower-bound semantics to be ported or replaced by an equivalent.
