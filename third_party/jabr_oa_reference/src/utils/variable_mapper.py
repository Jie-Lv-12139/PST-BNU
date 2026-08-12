"""Variable index mapper for the extended conic quadratic OPF formulation.

Continuous variable x layout (following paper Table I):
  u_i        — squared-voltage / sqrt(2)     [N]
  R_ij       — branch voltage product real    [E]
  T_ij       — branch voltage product imag    [E]
  theta_i    — voltage angle                  [N]
  P_Gi       — generator active power         [G]
  Q_Gi       — generator reactive power       [G]
  P_i        — nodal active injection         [N]
  Q_i        — nodal reactive injection       [N]
  Q_Ci       — capacitor reactive injection   [C]
  Q_Li       — inductor reactive injection    [L]
  c_i        — generator cost upper bound     [G]  (for perspective cuts)

Discrete variable y layout:
  alpha_i    — generator on/off               [G]
  beta_i^k   — capacitor level indicators     [sum of m_j for j in C]
  gamma_i^k  — inductor level indicators      [sum of n_j for j in L]
"""

from __future__ import annotations

from dataclasses import dataclass

from src.power_system_model import PowerSystemCase


@dataclass(frozen=True)
class VariableMapper:
    """Provides offset and size for every variable block.

    All offsets refer to positions in a flat numpy array.
    """

    # Sizes
    N: int   # number of buses
    E: int   # number of branches
    G: int   # number of generators
    C: int   # number of capacitor banks
    L: int   # number of inductor banks

    # Total binary counts for switched shunts
    num_beta: int   # sum of m_j for all capacitor banks
    num_gamma: int  # sum of n_j for all inductor banks

    # --- Continuous variable offsets ---
    u_offset: int
    R_offset: int
    T_offset: int
    theta_offset: int
    Pg_offset: int
    Qg_offset: int
    Pi_offset: int
    Qi_offset: int
    Qc_offset: int
    Ql_offset: int
    ci_offset: int
    num_x: int

    # --- Discrete variable offsets ---
    alpha_offset: int
    beta_offset: int
    gamma_offset: int
    num_y: int

    @classmethod
    def from_case(cls, case: PowerSystemCase) -> "VariableMapper":
        """Create a mapper from a :class:`PowerSystemCase`."""
        N = len(case.buses)
        E = len(case.branches)
        G = len(case.generators)
        C = len(case.capacitors)
        L_count = len(case.inductors)

        num_beta = sum(cap.num_levels for cap in case.capacitors)
        num_gamma = sum(ind.num_levels for ind in case.inductors)

        # Continuous offsets (cumulative)
        u_off = 0
        R_off = u_off + N
        T_off = R_off + E
        theta_off = T_off + E
        Pg_off = theta_off + N
        Qg_off = Pg_off + G
        Pi_off = Qg_off + G
        Qi_off = Pi_off + N
        Qc_off = Qi_off + N
        Ql_off = Qc_off + C
        ci_off = Ql_off + L_count
        num_x = ci_off + G

        # Discrete offsets
        alpha_off = 0
        beta_off = alpha_off + G
        gamma_off = beta_off + num_beta
        num_y = gamma_off + num_gamma

        return cls(
            N=N, E=E, G=G, C=C, L=L_count,
            num_beta=num_beta, num_gamma=num_gamma,
            u_offset=u_off, R_offset=R_off, T_offset=T_off,
            theta_offset=theta_off, Pg_offset=Pg_off, Qg_offset=Qg_off,
            Pi_offset=Pi_off, Qi_offset=Qi_off, Qc_offset=Qc_off,
            Ql_offset=Ql_off, ci_offset=ci_off, num_x=num_x,
            alpha_offset=alpha_off, beta_offset=beta_off,
            gamma_offset=gamma_off, num_y=num_y,
        )

    # --- convenience index accessors ---

    def u_idx(self, bus_idx: int) -> int:
        return self.u_offset + bus_idx

    def R_idx(self, branch_idx: int) -> int:
        return self.R_offset + branch_idx

    def T_idx(self, branch_idx: int) -> int:
        return self.T_offset + branch_idx

    def theta_idx(self, bus_idx: int) -> int:
        return self.theta_offset + bus_idx

    def Pg_idx(self, gen_idx: int) -> int:
        return self.Pg_offset + gen_idx

    def Qg_idx(self, gen_idx: int) -> int:
        return self.Qg_offset + gen_idx

    def Pi_idx(self, bus_idx: int) -> int:
        return self.Pi_offset + bus_idx

    def Qi_idx(self, bus_idx: int) -> int:
        return self.Qi_offset + bus_idx

    def Qc_idx(self, cap_idx: int) -> int:
        return self.Qc_offset + cap_idx

    def Ql_idx(self, ind_idx: int) -> int:
        return self.Ql_offset + ind_idx

    def ci_idx(self, gen_idx: int) -> int:
        return self.ci_offset + gen_idx

    def alpha_idx(self, gen_idx: int) -> int:
        return self.alpha_offset + gen_idx
