from __future__ import annotations

from pst_decomp.case14_congestion_protocol import Case14PressureProfile


def build_qv_directed_profiles(
    network,
    anchor_factors,
    *,
    bus14_reductions,
    bus4_reductions,
    bus6_targets,
):
    anchor = tuple(float(value) for value in anchor_factors)
    positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
    required = (4, 6, 9, 13, 14)
    if any(bus_id not in positions for bus_id in required):
        raise ValueError("Q/V direction requires case14 target buses")
    p4 = network.bus_by_id(4).pd_mw
    p6 = network.bus_by_id(6).pd_mw
    p9 = network.bus_by_id(9).pd_mw
    p13 = network.bus_by_id(13).pd_mw
    p14 = network.bus_by_id(14).pd_mw
    base_total = sum(
        bus.pd_mw * factor for bus, factor in zip(network.buses, anchor)
    )
    records = []
    for reduction14 in bus14_reductions:
        for reduction4 in bus4_reductions:
            for target6 in bus6_targets:
                row = list(anchor)
                row[positions[14]] -= float(reduction14)
                row[positions[4]] -= float(reduction4)
                added6 = p6 * (float(target6) - anchor[positions[6]])
                residual = (
                    p14 * float(reduction14)
                    + p4 * float(reduction4)
                    - added6
                )
                if residual <= 0.0:
                    raise ValueError("Q/V direction has no residual transfer load")
                row[positions[6]] = float(target6)
                row[positions[9]] += (2.0 / 3.0) * residual / p9
                row[positions[13]] += (1.0 / 3.0) * residual / p13
                if min(row) <= 0.0:
                    raise ValueError("Q/V direction produced a nonpositive factor")
                total = sum(
                    bus.pd_mw * factor
                    for bus, factor in zip(network.buses, row)
                )
                if abs(total - base_total) > 1e-9:
                    raise ValueError("Q/V direction failed total-load preservation")
                profile = Case14PressureProfile(
                    name=(
                        f"qv_r14_{float(reduction14):.2f}_"
                        f"r4_{float(reduction4):.2f}_"
                        f"f6_{float(target6):.2f}"
                    ),
                    load_scale=base_total / network.total_load_mw,
                    bus_load_multipliers=tuple(row),
                    source="qv_sensitivity_directed_total_preserving_transfer",
                )
                records.append((
                    profile,
                    {
                        "bus14_reduction": float(reduction14),
                        "bus4_reduction": float(reduction4),
                        "bus6_target": float(target6),
                        "bus9_residual_share": 2.0 / 3.0,
                        "bus13_residual_share": 1.0 / 3.0,
                    },
                ))
    return tuple(records)
