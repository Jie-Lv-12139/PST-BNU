"""Constraint indexer for the canonical OPF form.

Counts and provides offsets for the three constraint families used in the
OA algorithm:

- **LC** (Linear Constraints): power balance equalities (4)-(5),
  injection definitions (12)-(13), flow limits (17)-(18), generator
  limits (19)-(20), capacitor/inductor switching (22)-(27),
  perspective cuts (36)-(37), SOS-1 sums (24)/(27).
- **QC** (Quadratic Conic): branch quadratic equality (14),
  one per branch.
- **AC** (Arctangent): branch angle-spread equality (15),
  one per branch.
"""

from __future__ import annotations

from dataclasses import dataclass

from src.power_system_model import PowerSystemCase


@dataclass(frozen=True)
class ConstraintIndexer:
    """Constraint counts and offsets for the NLP / master problem.

    Equality vs. inequality breakdown within LC is tracked separately
    so that the NLP and master solvers can set correct bounds.
    """

    # --- LC detail ---
    # Equalities
    num_power_balance_p: int    # (4) and (12): 2 * |N| equations
    num_power_balance_q: int    # (5) and (13): 2 * |N| equations
    num_cap_sos1: int           # (24) sum constraints: |C|
    num_ind_sos1: int           # (27) sum constraints: |L|
    # Inequalities
    num_flow_from: int          # (17): one per branch with rate_a > 0
    num_flow_to: int            # (18): same count
    num_gen_p_bounds: int       # (19): 2 * |G| (upper + lower)
    num_gen_q_bounds: int       # (20): 2 * |G|
    num_perspective: int        # (36)-(37): ell cuts per generator
    num_cap_switch: int         # (22)-(23): sum of 2*m_j for j in C
    num_ind_switch: int         # (25)-(26): sum of 2*n_j for j in L

    # --- QC and AC ---
    num_qc: int   # (14): one per branch
    num_ac: int   # (15): one per branch

    # --- Aggregates ---
    num_lc_eq: int
    num_lc_ineq: int
    num_lc: int

    # --- Offsets inside the combined constraint vector ---
    # (used by the NLP solver to locate QC/AC Lagrange multipliers)
    qc_offset: int   # position of first QC constraint
    ac_offset: int   # position of first AC constraint

    @classmethod
    def from_case(
        cls, case: PowerSystemCase, perspective_points: int = 5
    ) -> "ConstraintIndexer":
        N = len(case.buses)
        E = len(case.branches)
        G = len(case.generators)
        C = len(case.capacitors)
        L_count = len(case.inductors)

        # LC equalities
        # Table I lists (4), (5), (12), and (13) as LC equalities.  Keep
        # P_i/Q_i as real variables with their own definition rows instead of
        # silently eliminating them, so every canonical x block has semantics.
        pb_p = 2 * N
        pb_q = 2 * N
        cap_sos1 = C
        ind_sos1 = L_count
        lc_eq = pb_p + pb_q + cap_sos1 + ind_sos1

        # LC inequalities
        branches_with_limit = sum(1 for br in case.branches if br.rate_a > 0)
        flow_from = branches_with_limit
        flow_to = branches_with_limit
        gen_p = 2 * G
        gen_q = 2 * G
        # Perspective cuts are part of the static LC block in the paper's
        # canonical problem (39)-(44). They are not OA cuts; they define the
        # linear objective variable c_i used by the NLP and master problems.
        perspective = perspective_points * G
        cap_sw = sum(2 * cap.num_levels for cap in case.capacitors)
        ind_sw = sum(2 * ind.num_levels for ind in case.inductors)
        lc_ineq = (
            flow_from + flow_to + gen_p + gen_q
            + perspective + cap_sw + ind_sw
        )

        num_lc = lc_eq + lc_ineq
        num_qc = E
        num_ac = E

        # Offsets: NLP constraint vector layout is
        #   [LC_eq | LC_ineq | QC | AC]
        qc_off = num_lc
        ac_off = qc_off + num_qc

        return cls(
            num_power_balance_p=pb_p,
            num_power_balance_q=pb_q,
            num_cap_sos1=cap_sos1,
            num_ind_sos1=ind_sos1,
            num_flow_from=flow_from,
            num_flow_to=flow_to,
            num_gen_p_bounds=gen_p,
            num_gen_q_bounds=gen_q,
            num_perspective=perspective,
            num_cap_switch=cap_sw,
            num_ind_switch=ind_sw,
            num_qc=num_qc,
            num_ac=num_ac,
            num_lc_eq=lc_eq,
            num_lc_ineq=lc_ineq,
            num_lc=num_lc,
            qc_offset=qc_off,
            ac_offset=ac_off,
        )
