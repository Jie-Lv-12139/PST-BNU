"""Bus admittance matrix (Y_bus) construction.

Handles standard π-model lines and off-nominal-tap transformers.
"""

from __future__ import annotations

import numpy as np
from scipy.sparse import csr_matrix

from src.power_system_model import PowerSystemCase


def build_ybus(case: PowerSystemCase) -> csr_matrix:
    """Build the complex bus admittance matrix Y_bus.

    Parameters
    ----------
    case : PowerSystemCase
        Parsed power system data.

    Returns
    -------
    scipy.sparse.csr_matrix
        Complex-valued N×N admittance matrix.
    """
    n = len(case.buses)
    Y = np.zeros((n, n), dtype=complex)

    for br in case.branches:
        i = br.from_bus
        j = br.to_bus

        # Series admittance
        z_s = complex(br.r, br.x)
        if abs(z_s) < 1e-20:
            raise ValueError(
                f"Branch {br.idx} has near-zero impedance and cannot be modeled"
            )
        else:
            y_s = 1.0 / z_s

        # Shunt charging admittance (half at each end)
        b_ch = complex(0.0, br.b_charge / 2.0)

        # Transformer tap ratio (tap=0 means no transformer → treat as 1)
        tap = br.tap if br.tap != 0.0 else 1.0
        shift_rad = np.deg2rad(br.shift)
        tau = tap * np.exp(1j * shift_rad)  # complex tap ratio

        # π-model with tap:
        #   Y_ii += y_s / |tau|^2 + b_ch
        #   Y_jj += y_s + b_ch
        #   Y_ij -= y_s / conj(tau)
        #   Y_ji -= y_s / tau
        tau_sq = abs(tau) ** 2

        Y[i, i] += y_s / tau_sq + b_ch
        Y[j, j] += y_s + b_ch
        Y[i, j] -= y_s / np.conj(tau)
        Y[j, i] -= y_s / tau

    # Bus shunt admittance (Gs + jBs) — in MW/MVar at V=1 p.u.
    # Convert to p.u. admittance: y_sh = (Gs + jBs) / baseMVA
    for bus in case.buses:
        y_sh = complex(bus.Gs, bus.Bs) / case.base_mva
        Y[bus.idx, bus.idx] += y_sh

    return csr_matrix(Y)
