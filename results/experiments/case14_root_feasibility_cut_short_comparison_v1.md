## Material Passport

- Origin Skill: academic-research-suite/experiment-agent
- Origin Mode: post-run evidence synthesis
- Origin Date: 2026-08-09T13:26:51.434890+00:00
- Verification Status: VERIFIED_INPUTS_PARTIAL_CLAIM
- Version Label: case14_root_feasibility_cut_short_comparison_v1

# Case14 4×13 Root-Feasibility-Cut Short Comparison

Status: `PARTIAL_ROOT_FEASIBILITY_CUT_NOT_EFFECTIVE`

| Run | Tap | UB | LB | Gap (%) | Unique taps | Root attempts | Accepted | Root work (s) | Original AC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Root cut, cap 5 s, 1800 s | (1, -6, 5, 1) | 3314.131051 | 2373.603380 | 28.379314 | 13 | 5 | 0 | 94.250 | PASS |
| Root cut, cap 30 s, 600 s | (0, -6, 6, 1) | 3460.589468 | 2373.560520 | 31.411670 | 7 | 4 | 0 | 76.191 | PASS |
| No root cut, 600 s | (0, -6, 6, 1) | 3460.589468 | 2373.569913 | 31.411399 | 7 | 0 | 0 | 0.000 | PASS |

The two 600-second rows differ only in the root-feasibility-cut switch.
The no-root row changed LB by `0.009393231` and gap by `-0.000271434` percentage points relative to the cap-30 enabled row; both retained the same tap and UB.
Runtime is recorded as fact only, not as a speed claim.

## Failure mechanism

The 30-second probe produced `{'CERTIFICATE_FAILURE': 3, 'TIME_LIMIT': 1}` and failure reasons `{'anchor_not_excluded': 3, 'root_feasibility_cut_wall_time_limit': 1}`.
Completed primal slacks were `[0.0, 0.0, 0.0]`; completed certified anchor values were `[-2.0002710081710966e-08, -2.0045671638733352e-08, -2.2895767353502331e-07]`.
The required anchor margin was `1e-7`, so none excluded its anchor.

The fixed-tap root infeasibility is being proved by a tighter constraint system than the globally transferable perspective feasibility model. Once the latter is solved, its zero artificial slack shows that it is feasible at the anchor, so no valid separating selector cut exists in that relaxation. The principal blocker is therefore missing globally parameterized conflict information, not merely insufficient wall time or an overly strict dual-gap test.

## Recommended direction

Keep exact no-good fallback and leave the experimental root cut disabled for this frozen case14 setting; do not weaken the positive anchor-margin gate.

- Expose the tap dependence of the fixed-tap OBBT and McCormick tightening explicitly in selector variables, then derive a Farkas or perspective certificate from that fully parameterized model.
- Alternatively derive a solver-backed conflict cut over a proven subset of tap choices; use a generalized no-good only when an IIS or conflict certificate proves that the subset alone is infeasible.
- Validate every proposed generalized cut over independent feasible taps and retain no-good fallback whenever the certificate is absent or numerically weak.

Do not increase the cap again or relax the anchor gate without changing
the globally parameterized certificate model.

## Paper-usable conclusion

PARTIAL: On the frozen meshed IEEE 14-bus case with four zero-cost 13-position PSTs, the solver-backed root-feasibility extension accepted no globally valid cut. Raising the per-attempt cap from 5 s to 30 s converted three timeouts into completed certificate checks, but each had zero artificial slack and a nonpositive anchor margin. A matched 600 s no-root control chose the same AC-feasible tap and incumbent and achieved a marginally stronger lower bound. Thus the present globally transferable root model lacks the tap-dependent conflict information used to prove fixed-tap infeasibility; exact no-good fallback remains necessary, and no root-cut advantage is claimed.
