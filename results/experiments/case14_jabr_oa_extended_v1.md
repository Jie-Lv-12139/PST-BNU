# Case14 Jabr 2025 OA PST Adaptation

Status: **PARTIAL_NO_OA_INCUMBENT**
Globality: **PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE**
Tap: `()`
Original-AC objective: `None`
OAG: `None%`
Outer iterations: `20`
Distinct returned tap vectors: `20`
Termination: `maximum_iterations`

This is a structural PST adaptation, not a verbatim reproduction: the paper
switches generators and shunt banks, uses IPOPT, and weights penalty rows by
nonlinear-program multipliers. The present nonconvex Gurobi QCP exposes no
such multipliers, so the preregistered fixed penalty is reported PARTIAL.

JSON SHA-256: `3f524052cb32757f3f2fdd6bbf5a13bae4c02cde03637465a7d1f1d668c940a7`
