# Jabr/NESTA IEEE-14 Method-M Joint-Root Diagnostic v2

Status: **PASS_DIAGNOSTIC_PARTIAL_CERTIFICATE**
Joint root: **PASS_CERTIFIED_JOINT_ROOT**
Joint-root certified lower bound: `243.69828215842958`
Joint-root suggested selector: `(1, 1, 1, 1, 1, 1, 1, 1)`
Joint-root maximum selector fractionality: `0.40789056269514484`
Visited configurations: `12 / 256 metadata only`
Independent-AC incumbent selector: `(1, 1, 1, 1, 1, 1, 1, 1)`
Independent-AC incumbent objective: `243.99321659326046`
Final global lower bound: `243.69828215842958`
Final relative gap: `0.12087812888771313%`
Strict Luo: **PARTIAL_DEVICE_SEMANTICS_NOT_PST**
Integrated Kocuk--Luo: **PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT**
Termination: `MAXIMUM_MASTER_ITERATIONS`
Wall time: `28.54958350000379 s`

The joint root is globally valid for all eight binary control blocks and
uses exact one-hot--voltage-square disaggregation for switched shunts.
It supplies a certified global relaxation bound and a truth-independent
candidate. Iterative cross-configuration CGLP/OBBT cuts are still absent,
so this remains a PARTIAL non-PST portability result rather than a strict
PST Kocuk--Luo certificate.

JSON SHA-256: `822e50df928b6e4193c10623bcab8896310fe7cec7fae7db45ed7baa21dd9b52`
