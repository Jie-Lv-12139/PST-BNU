# PST 13-Position Physical Execution Log

## M attempt M-0

- Status: `INTERRUPTED_NO_RESULT`.
- Configuration commit: `0c7d1c4`.
- The external conversation interruption terminated the M parent process and
  its four spawned scenario workers before the runner wrote its M artifact.
- No selected tap, objective, bound, AC point, cut, comparator output, or
  certificate result was emitted or used.
- The next M attempt must rerun the unchanged preregistered configuration and
  remain subject to the same firewall and acceptance gates.

This incident log is operational provenance only. It is not optimization
evidence and does not alter the preregistration.

## M attempt M-1

- Status: `PARTIAL_M_PHYSICAL`. The unchanged preregistered M runner completed
  naturally and wrote `pst_13tap_physical_m_v1.json/.md`; it was not interrupted
  and no result was discarded.
- M selected the far zero-cost tap `(4,3)` (maximum absolute index `4`, hence
  `10` degrees on one PST). Its independent selected-tap original-AC audit
  passes all four scenarios with maximum balance residual `3.2745e-11` and zero
  limit violation. The explicit spatial-branching certificate also passes with
  three solved branching nodes.
- This is not physical closure. The solver-backed M interval is
  `[6061.622813745491, 6832.6777518021]`, so its `11.284813%` gap misses the
  preregistered one-percent gate. Strict Luo and integrated Kocuk--Luo are both
  `PARTIAL` after wall-time termination. The run records one perspective-OBBT
  solver failure, five leaf-parametric time limits, five leaf-feasibility-cut
  time limits, and seven hard-recourse-strengthening time limits.
- The active M path touches `100/169 = 59.1716%` distinct full tap vectors. It
  therefore exceeds the preregistered near-enumeration hard limit of fewer than
  `84/169` touches. This fails independently of the valid AC point and passing
  branching certificate.
- The independent B2 comparator and finalizer were deliberately **not run**:
  they cannot repair M's failed strict, gap, or nonenumeration gates, and the
  preregistration authorizes no post-hoc tuning or retry under this protocol.
  The evidence is frozen as `PARTIAL / NOT COMPLETE`; it makes no realistic
  far-tap value or nonenumerative-closure claim.
