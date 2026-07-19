# Case30 Two-PST Frozen Pilot Closure

- Algorithm and pilot gate: `PASS`; publication scope remains
  `PARTIAL_NOT_FORMAL_G4`.
- Frozen set: 12 scenarios, seed `2026080111`, TV radius `0.2`.
- Best and sealed screen tap: `(1,0)`; tap cost is zero.
- LB/UB: `7879.6704708795405 / 7879.672569590254`; relative gap
  `2.663449140961642e-7`.
- Strict Luo, integrated Kocuk-Luo, branching certificate, and AC physics:
  `PASS`; all required failure counters are zero.
- Fractional transfer: seven exact re-anchor cuts plus one partition baseline;
  zero refinement or recovery failure.
- Full oracle/reference coverage: `4/9 = 44.44%`, down from `9/9`; master
  iterations fall from eight to four.
- Native ordinary OBBT: 10,648 re-optimizations over 86 persistent models.
- Wall time: `929.246 s`.
- Raw JSON: 92,816,313 bytes, SHA-256
  `f2025a29da0cc6e517bdc772c70e9ff3d1605b0fbc086946ad02363ce8bf1241`.

Verdict: complete two-PST pilot closure, but not the preregistered four-PST
non-enumerative scale claim because `44.44% > 30%`.
