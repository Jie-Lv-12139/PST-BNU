# Case30 Profile-Ladder Run: PARTIAL

- Frozen set: 12 scenarios, seed `2026080111`, TV radius `0.2`.
- Best and screened tap: `(1,0)`; tap cost is zero.
- LB/UB: `7879.6704708795405 / 7879.672569590254`.
- Relative gap: `2.663449140961642e-7`; wall: `1230.741 s`.
- Strict Luo: `PASS`; AC physics: `PASS`.
- pOBBT: 13,776 re-optimizations, 49 builds, zero terminal failures and zero
  time limits after 37 recovery attempts recovered 34 rows.
- Remaining partition failure: draw 10 dual-gap certificate after 14 reused
  profile refinements; zero fractional re-anchor master cuts.
- Final branching certificate: `PARTIAL`; one draw-9 conic LB/AC UB inversion
  of about `6.09e-4`, later traced to using a primal SOCP value as a lower bound.
- Full oracles visit 8/9 taps and one pure reference supplies the ninth. This is
  enumeration-like, not non-enumerative scale evidence.
- Raw JSON is local and untracked, 166,365,175 bytes, SHA-256
  `80585489805d52e18030dbef444b6e95886b1f4c7761c4c8597272bf03087bd3`.

Verdict: `PARTIAL / NOT COMPLETE / NOT READY FOR TRANS`.
