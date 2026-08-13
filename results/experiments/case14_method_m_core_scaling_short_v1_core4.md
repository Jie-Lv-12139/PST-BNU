# IEEE-14 Method-M Core Scaling v1: 4 cores

Status: **PARTIAL_CRASHED_SOLVER_ERROR**

The real solver run reached a Kocuk cycle-cut SOCP resolve and raised
`cvxpy.error.SolverError: Solver 'CLARABEL' failed`. The frozen v1 runner
terminated before it could emit treatment metrics.

Wall time, completed iterations, tap, objective, lower bound, gap, and
independent original-AC metrics are **PARTIAL / missing**. No scaling claim is
made from this run. It was not restarted or overwritten; the recovery rule was
evaluated only in the separately preregistered v2 experiment.
