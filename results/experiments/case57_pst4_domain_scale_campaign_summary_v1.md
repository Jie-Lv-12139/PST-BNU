# Case57 Four-PST Domain-Scale Evidence

Status: `PARTIAL_CORE_RISK_REDUCED_NOT_ELIMINATED`

The campaign holds the official case57 network, base load, four full-rank cycle PST
placement, zero tap cost, and pure V4 Kocuk-Luo architecture fixed. Only the number
of positions per PST changes.

| Positions/PST | Analytical vectors | Gap | Full/reference taps | Strict | Integrated | Branch | Missing dual leaves | Status |
|---:|---:|---:|---:|---|---|---|---:|---|
| 3 | 81 | 0.557% | 3 (3.70%) | PASS | PASS | legacy | 0 | PASS anchor |
| 5 | 625 | 1.149% | 21 (3.36%) | PASS | PASS | PASS | 0 | PASS at preregistered 2% gate; artifact PARTIAL at 1% |
| 7 | 2,401 | 1.610% | 24 (1.00%) | PASS | PASS | PASS | 1 | PARTIAL |
| 9 | 6,561 | not run | not run | - | - | - | - | stopped by preregistration |
| 13 | 28,561 | 2.995% | 42 (0.147%) | PASS | PASS | PASS | 1 | PARTIAL anchor |

From five to thirteen positions, the analytical Cartesian domain grows 45.7x,
while full/reference tap access grows only 2x. No M row materializes the tap
product. The gap increases gradually rather than collapsing, and the access
fraction falls sharply. This directly weakens the objection that the 3- and
13-position endpoints were isolated demonstrations.

The seven-position gap passes the fixed 2% threshold, but one historical oracle
leaf lacks a dual row. The preregistered zero-missing-dual gate therefore stops
the nine-position run. Seven positions and thirteen positions remain `PARTIAL`.

The broader evidence suite is complementary: case30 proves a 10-degree,
zero-cost, 13-position physical PST value with near-zero robust gap; case14 proves
four active 2.5-degree controls with AC and complete Kocuk-Luo certificates but a
wide gap; case57 now supplies the matched large-network combinatorial trajectory.

The residual core risk is unchanged in kind but smaller in scope: no single
four-PST by thirteen-position row yet combines standard physical settings,
material nonzero value, complete leaf-dual coverage, and a sub-2% certificate.
