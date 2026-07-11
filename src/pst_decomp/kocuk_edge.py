from __future__ import annotations

import math


def edge_minor_ec_planes(
    cii_bounds: tuple[float, float],
    cjj_bounds: tuple[float, float],
    cij_bounds: tuple[float, float],
    sij_bounds: tuple[float, float],
) -> tuple[tuple[int, int, float, float, float, float, float, float], ...]:
    """Return valid Kocuk Proposition 3.5 edge-minor EC rows."""

    cii_lo, cii_hi = cii_bounds
    cjj_lo, cjj_hi = cjj_bounds
    cij_lo, cij_hi = cij_bounds
    sij_lo, sij_hi = sij_bounds
    if min(cii_lo, cjj_lo) <= 0.0:
        raise ValueError("Kocuk EC rows require positive voltage-square lower bounds")
    if cii_lo > cii_hi or cjj_lo > cjj_hi or cij_lo > cij_hi or sij_lo > sij_hi:
        raise ValueError("Kocuk EC rows require ordered c/s bounds")

    eta_1 = math.sqrt(cjj_lo) / (math.sqrt(cii_lo) + math.sqrt(cii_hi))
    delta_1 = math.sqrt(cii_lo) / (math.sqrt(cjj_lo) + math.sqrt(cjj_hi))
    v_1 = math.sqrt(cii_lo * cjj_lo) - eta_1 * cii_lo - delta_1 * cjj_lo
    eta_2 = math.sqrt(cjj_hi) / (math.sqrt(cii_lo) + math.sqrt(cii_hi))
    delta_2 = math.sqrt(cii_hi) / (math.sqrt(cjj_lo) + math.sqrt(cjj_hi))
    v_2 = math.sqrt(cii_hi * cjj_hi) - eta_2 * cii_hi - delta_2 * cjj_hi

    g_planes = ((1, v_1, eta_1, delta_1), (2, v_2, eta_2, delta_2))
    f_planes = _norm_upper_planes(cij_bounds, sij_bounds)
    return tuple(
        (m_idx, n_idx, f_v, f_eta, f_delta, g_v, g_eta, g_delta)
        for m_idx, g_v, g_eta, g_delta in g_planes
        for n_idx, f_v, f_eta, f_delta in f_planes
    )


def _norm_upper_planes(c_bounds, s_bounds):
    c_lo, c_hi = c_bounds
    s_lo, s_hi = s_bounds
    c_width = c_hi - c_lo
    s_width = s_hi - s_lo
    if c_width <= 1e-12 or s_width <= 1e-12:
        if c_width <= 1e-12 and s_width <= 1e-12:
            value = max(
                math.hypot(c_value, s_value)
                for c_value in (c_lo, c_hi)
                for s_value in (s_lo, s_hi)
            )
            return ((3, value, 0.0, 0.0),)
        if c_width <= 1e-12:
            c_value = c_hi
            low, high = math.hypot(c_value, s_lo), math.hypot(c_value, s_hi)
            slope = (high - low) / s_width
            return ((3, low - slope * s_lo, 0.0, slope),)
        s_value = max((s_lo, s_hi), key=abs)
        low, high = math.hypot(c_lo, s_value), math.hypot(c_hi, s_value)
        slope = (high - low) / c_width
        return ((3, low - slope * c_lo, slope, 0.0),)

    corner_ll = math.hypot(c_lo, s_lo)
    corner_lh = math.hypot(c_lo, s_hi)
    corner_hl = math.hypot(c_hi, s_lo)
    corner_hh = math.hypot(c_hi, s_hi)
    omega_total = corner_hh + corner_ll - corner_hl - corner_lh
    omega = (corner_hl - corner_ll) / c_width
    omega_prime = (corner_hh - corner_lh) / c_width
    eta_3 = omega if omega_total < 0.0 else omega_prime
    delta_3 = (corner_lh - corner_ll) / s_width
    eta_4 = omega_prime if omega_total < 0.0 else omega
    delta_4 = (corner_hh - corner_hl) / s_width
    return (
        (3, corner_ll - eta_3 * c_lo - delta_3 * s_lo, eta_3, delta_3),
        (4, corner_hh - eta_4 * c_hi - delta_4 * s_hi, eta_4, delta_4),
    )
