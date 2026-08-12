# Jabr/NESTA IEEE-14 Method-M Non-PST Diagnostic

Status: **PASS_DIAGNOSTIC_PARTIAL_CERTIFICATE**
Strict Luo: **PARTIAL_DEVICE_SEMANTICS_NOT_PST**
Integrated Kocuk--Luo: **PARTIAL_NO_CROSS_CONFIGURATION_CGLP_OBBT**
Visited configurations: `8 / 256 metadata only`
Analytic feasibility cuts: `2`
Point-support cuts: `1`
Certified-infeasible no-goods: `7`
Incumbent selector: `(1, 1, 1, 1, 1, 0, 0, 1)`
Incumbent original-AC objective: `244.05249905579885`
Master lower bound: `231.41316099999997`
Relative gap: `5.178942278689424%`
Termination: `MAXIMUM_MASTER_ITERATIONS`
Wall time: `15.622108875002596 s`

This is a portability diagnosis, not the PST method's native problem class.
The fixed-configuration Kocuk lower bounds are solver-backed, but only
point-support cuts transfer them across generator/shunt configurations.
Accordingly, the strict and integrated statuses remain PARTIAL.

JSON SHA-256: `0860d4e8c22d4b5661afefd573597abf0a1f0fc358ae93fbb1a461e702798c8d`
