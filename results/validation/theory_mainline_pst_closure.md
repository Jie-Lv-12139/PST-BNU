# Theory Mainline PST Closure

Status: PASS

## Material Passport

- artifact_type: `validation_report`
- scope: `literature_theory_mainline_with_pst_patch`
- terminal_case: `small_ring_ac_pst_nonzero_tap`

## Theory Checklist

| requirement | status | theory_source | evidence |
| --- | --- | --- | --- |
| First-stage master contains only discrete y and eta | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/toy_validation.md` |
| Second-stage AC recourse receives fixed first-stage choices | PASS | `literature/phase_shifter_DistFlow.md` | `results/validation/pst_bridge_validation.md` |
| Master cuts are valid recourse lower bounds | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/toy_validation.md` |
| Luo-Mehrotra node dual rows pass strong-duality gates | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/luo_mehrotra_decomposition.md` |
| Leaf CGLP and worst-case aggregation are validated | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/luo_mehrotra_decomposition.md` |
| Parametric OBBT signs are validated | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/parametric_obbt_validation.md` |
| Fixed-incumbent OBBT constants are rejected globally | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/parametric_obbt_validation.md` |
| Kocuk lifted minor/SOCP local relaxation evidence passes | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md` | `results/validation/leaf_relaxation_bundle.md` |
| Kocuk spatial BNB closes the ring PST demo with solver-backed nodes | PASS | `literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md` | `results/validation/ring_solver_backed_spatial_bnb.md` |
| Spatial leaf boxes cover the branch domain | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/spatial_tree_coverage.md` |
| Strict two-stage AC decomposition selects the nonzero PST tap | PASS | `literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md` | `results/validation/ring_solver_backed_spatial_bnb.md` |
| Finite-convergence and partial-tree claims stay scoped | PASS | `literature/codex_implementation_plan_parametric_obbt_acopf.md` | `results/validation/claim_integrity_audit.md` |
| PST one-stage discrete decision and second-stage AC inclusion | PASS | `literature/phase_shifter_DistFlow.md` | `literature/phase_shifter_DistFlow.md` |
| Demo ring network with PST on ring and nonzero best tap | PASS | `literature/phase_shifter_DistFlow.md` | `results/validation/ring_ac_pst_validation.md` |

## Demo Summary

- best_tap: `-1`
- best_objective: `0.0143323229`
- zero_tap_objective: `0.0147059503`
- max_residual: `1.591e-12`
- has_ring_network: `True`
- pst_on_ring: `True`

## Interpretation

The user-goal terminal condition is narrower than Transactions readiness:
the ring demo now includes an integrated solver-backed spatial BNB
oracle plus strict finite-tap/two-stage AC split, and the only
physical patch is the PST tap entering AC recourse as a first-stage
discrete decision.
