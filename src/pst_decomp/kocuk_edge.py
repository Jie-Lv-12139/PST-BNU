from __future__ import annotations

import math


def edge_minor_ec_planes(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
) -> tuple[tuple[int, int, float, float, float, float, float, float], ...]:
    """Return the four Kocuk Proposition 3.5 edge-minor EC rows."""

    cii_lo, cii_hi = cii_bounds
    cjj_lo, cjj_hi = cjj_bounds
    cij_lo, cij_hi = cij_bounds
    sij_lo, sij_hi = sij_bounds
    if min(cii_lo, cjj_lo) <= 0.0:
        raise ValueError("Kocuk EC rows require positive voltage-square lower bounds")
    if cii_lo > cii_hi or cjj_lo > cjj_hi or cij_lo >= cij_hi or sij_lo >= sij_hi:
        raise ValueError("Kocuk EC rows require ordered nondegenerate c/s bounds")

    eta_1 = math.sqrt(cjj_lo) / (math.sqrt(cii_lo) + math.sqrt(cii_hi))
    delta_1 = math.sqrt(cii_lo) / (math.sqrt(cjj_lo) + math.sqrt(cjj_hi))
    v_1 = math.sqrt(cii_lo * cjj_lo) - eta_1 * cii_lo - delta_1 * cjj_lo
    eta_2 = math.sqrt(cjj_hi) / (math.sqrt(cii_lo) + math.sqrt(cii_hi))
    delta_2 = math.sqrt(cii_hi) / (math.sqrt(cjj_lo) + math.sqrt(cjj_hi))
    v_2 = math.sqrt(cii_hi * cjj_hi) - eta_2 * cii_hi - delta_2 * cjj_hi

    corner_ll = math.hypot(cij_lo, sij_lo)
    corner_lh = math.hypot(cij_lo, sij_hi)
    corner_hl = math.hypot(cij_hi, sij_lo)
    corner_hh = math.hypot(cij_hi, sij_hi)
    omega_total = corner_hh + corner_ll - corner_hl - corner_lh
    omega = (corner_hl - corner_ll) / (cij_hi - cij_lo)
    omega_prime = (corner_hh - corner_lh) / (cij_hi - cij_lo)
    eta_3 = omega if omega_total < 0.0 else omega_prime
    delta_3 = (corner_lh - corner_ll) / (sij_hi - sij_lo)
    v_3 = corner_ll - eta_3 * cij_lo - delta_3 * sij_lo
    eta_4 = omega_prime if omega_total < 0.0 else omega
    delta_4 = (corner_hh - corner_hl) / (sij_hi - sij_lo)
    v_4 = corner_hh - eta_4 * cij_hi - delta_4 * sij_hi

    g_planes = ((1, v_1, eta_1, delta_1), (2, v_2, eta_2, delta_2))
    f_planes = ((3, v_3, eta_3, delta_3), (4, v_4, eta_4, delta_4))
    return tuple(
        (m_idx, n_idx, f_v, f_eta, f_delta, g_v, g_eta, g_delta)
        for m_idx, g_v, g_eta, g_delta in g_planes
        for n_idx, f_v, f_eta, f_delta in f_planes
    )
