# Independent Jabr OA reproduction snapshot

This directory vendors the solver-backed implementation used for the
Jabr-style discrete AC-OPF comparison.  It is an independent reproduction,
not author-supplied source code.

The snapshot was copied from the local project `16 OA复现` at Git commit
`db609ae04a707e37092f9dae32380bec773fa536`, including the audited working-tree
fixes that were present when the IEEE 14 preflight was reproduced.  The source
snapshot is intentionally isolated as a subprocess package named `src`, so it
cannot shadow the main repository's `pst_decomp` package.

Only the MISOCP strategy is used in the comparison requested here.  The MILP
strategy remains in the snapshot because the common Gurobi adapter imports
both strategies; it is not run or reported as a comparator.

Model/reproduction boundary:

- NESTA v0.7.0 network data are frozen under `data/nesta/v0.7.0`.
- Jabr companion shunt data are frozen under `data/jabr/2024`.
- all online generators are switchable and use `Pmin = 0.2 Pmax`;
- the MISOCP master uses five perspective sample points, Gurobi MIP gap
  `1e-5` (0.001%), and multiplier-scaled OA penalties;
- fixed integer configurations are solved by IPOPT with the original
  quadratic generation cost in (6); the relaxed NLP and MISOCP master retain
  the paper's five-point perspective outer approximation in (36)--(37);
- Algorithm 1 stops at the first non-improving feasible fixed-integer NLP and
  therefore does not provide a global discrete optimality certificate.

`run_json.py` adds machine-readable instrumentation only.  It records the
continuous NLP relaxation separately and does not count that audit solve in
the OA algorithm runtime.

The exact Python package versions used for the recorded run are frozen in
`requirements.txt`; IPOPT itself is a required system library.  Reproducing
the solve also requires a valid Gurobi license.
