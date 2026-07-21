# Case30 13-Position Original-AC Benefit Certificate

Status: `PREREGISTERED_AFTER_FINAL_M_BEFORE_INDEPENDENT_BENEFIT_CERTIFICATE`

## Main Question

The final V4 M run selected `(4,0)` and supplied an original-AC feasible robust
upper bound `6721.195815958052`, but a generic 900-second zero-tap audit retained
a weak lower bound. Full one-percent solution of the zero-tap optimum is not
mathematically necessary for the registered benefit inequality.

This validation-only experiment fixes zero tap in every frozen scenario and
adds the original-AC objective ceiling

```math
C = U_{(4,0)}^{AC}+100 = 6821.195815958052.
```

If the exact nonconvex solver proves every constrained scenario infeasible,
then every scenario optimum is strictly above `C`. Hence every probability
distribution in the frozen ambiguity set has zero-tap robust value above `C`,
and

```math
R_0^{AC}-U_{(4,0)}^{AC} > 100
  \gg U_M-L_M = 0.00019567153049138142.
```

## Frozen Execution

- same PGLib case30, two cycle PSTs, 13 positions, 2.5 degrees per step, zero
  tap cost, four scenarios, probabilities, and TV radius as final V4;
- fixed zero tap only; no tap search and no M rerun;
- Gurobi original nonconvex AC model with `objective_ceiling=C` and bound focus;
- 300 seconds per scenario, four workers, one solver thread each;
- required status in all scenarios:
  `OBJECTIVE_CEILING_SET_INFEASIBLE`.

The completed M and B2 artifacts are immutable validation inputs. They cannot
receive information from this run. A pass supports only the original-AC
benefit lower bound. It does not repair strict Luo, integrated Kocuk--Luo, B2,
or the original finalizer's six-gate label.
