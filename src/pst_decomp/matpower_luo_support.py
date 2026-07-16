from __future__ import annotations

import math
from dataclasses import replace
from math import inf

from .luo_mehrotra_decomposition import TOLERANCE


def scale_matpower_loads(study, multiplier):
    return replace(
        study,
        network=replace(
            study.network,
            buses=tuple(
                replace(
                    bus,
                    pd_mw=bus.pd_mw * multiplier,
                    qd_mvar=bus.qd_mvar * multiplier,
                )
                for bus in study.network.buses
            ),
        ),
    )


def normalise_load_multipliers(values):
    multipliers = tuple(float(value) for value in values)
    if not multipliers or any(
        not math.isfinite(value) or value <= 0.0
        for value in multipliers
    ):
        raise ValueError("scenario load multipliers must be positive and finite")
    return multipliers


def normalise_probabilities(values, count):
    probabilities = (
        tuple(float(value) for value in values)
        if values is not None
        else tuple(1.0 / count for _ in range(count))
    )
    if len(probabilities) != count or any(
        not math.isfinite(value) or value < 0.0
        for value in probabilities
    ):
        raise ValueError("nominal probability width or sign is invalid")
    if abs(sum(probabilities) - 1.0) > 1e-9:
        raise ValueError("nominal probabilities must sum to one")
    return probabilities


def normalise_total_variation_radius(value):
    if isinstance(value, bool):
        raise ValueError("total variation radius must be finite and nonnegative")
    try:
        radius = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            "total variation radius must be finite and nonnegative"
        ) from exc
    if not math.isfinite(radius) or radius < -TOLERANCE:
        raise ValueError("total variation radius must be finite and nonnegative")
    return 0.0 if radius <= TOLERANCE else radius


def ambiguity_support_indices(probabilities, total_variation_radius):
    radius = normalise_total_variation_radius(total_variation_radius)
    if radius > TOLERANCE:
        return tuple(range(len(probabilities)))
    indices = tuple(
        index
        for index, probability in enumerate(probabilities)
        if probability > TOLERANCE
    )
    if not indices:
        raise ValueError("ambiguity set has no active scenario support")
    return indices


def network_independent_cost_floor(study):
    case = study.network
    count = len(case.generators)
    active_costs = case.generator_costs[:count]
    reactive_costs = case.generator_costs[count:]
    floor = 0.0
    for index, generator in enumerate(case.generators):
        if generator.status <= 0:
            continue
        floor += minimum_polynomial_cost(
            active_costs[index],
            generator.pmin_mw,
            generator.pmax_mw,
        )
        if index < len(reactive_costs):
            floor += minimum_polynomial_cost(
                reactive_costs[index],
                generator.qmin_mvar,
                generator.qmax_mvar,
            )
    return float(floor)


def minimum_polynomial_cost(cost, lower, upper):
    if cost.model != 2 or len(cost.coefficients) > 3:
        raise ValueError("decomposition requires quadratic polynomial costs")
    quadratic, linear, _constant = (
        (0.0,) * (3 - len(cost.coefficients)) + cost.coefficients
    )
    candidates = (lower, upper)
    if quadratic > 1e-12:
        stationary = min(max(-linear / (2.0 * quadratic), lower), upper)
        candidates += (stationary,)
    return min(cost.evaluate(value) for value in candidates)


def relative_optimality_gap(upper_bound, lower_bound):
    if not math.isfinite(upper_bound) or not math.isfinite(lower_bound):
        return inf
    return max(0.0, upper_bound - lower_bound) / max(abs(upper_bound), 1.0)


def strict_luo_status(cuts, oracles, final_master):
    cglp = tuple(cut for cut in cuts if cut.source.startswith("luo_bnu_cglp"))
    if not cglp or final_master.status != "optimal" or final_master.max_cut_violation > 1e-7:
        return "PARTIAL"
    if any(cut.cglp_certificate_count <= 0 for cut in cglp):
        return "PARTIAL"
    if max(cut.max_cglp_certificate_residual for cut in cglp) > 1e-7:
        return "PARTIAL"
    if any(cut.missing_dual_row_count != 0 for cut in cglp):
        return "PARTIAL"
    if any(oracle.coverage_status != "PASS" for oracle in oracles):
        return "PARTIAL"
    if any(not _oracle_has_complete_leaf_certificate(oracle) for oracle in oracles):
        return "PARTIAL"
    if any(
        (
            getattr(oracle, "leaf_parametric_status", None) != "PASS"
            and oracle.raw_dual_row_count <= 0
        )
        or oracle.missing_dual_row_count != 0
        for oracle in oracles
    ):
        return "PARTIAL"
    return "PASS"


def _oracle_has_complete_leaf_certificate(oracle):
    bundle = getattr(oracle, "leaf_parametric_bundle", None)
    leaf_status = getattr(oracle, "leaf_parametric_status", None)
    if bundle is not None or leaf_status not in {
        None,
        "NOT_ATTEMPTED",
        "NOT_APPLICABLE_ROOT_VIEW",
        "NOT_APPLICABLE_RAW_CGLP_FALLBACK",
        "INFEASIBLE",
    }:
        return (
            leaf_status == "PASS"
            and bundle is not None
            and getattr(bundle, "complete", False)
            and oracle.frontier_leaf_count > 0
            and bundle.frontier_leaf_count == oracle.frontier_leaf_count
            and len(bundle.cuts) == oracle.frontier_leaf_count
        )
    return (
        oracle.frontier_leaf_count > 0
        and oracle.missing_dual_leaf_count == 0
        and oracle.leaf_count + oracle.certified_infeasible_leaf_count
        == oracle.frontier_leaf_count
    )


def integrated_kocuk_luo_status(
    method,
    strict_luo,
    oracles,
    branching_certificate_status,
    require_branching_certificate,
):
    if method == "B3":
        return "NOT_APPLICABLE"
    if strict_luo != "PASS" or not oracles:
        return "PARTIAL"
    if (
        require_branching_certificate
        and method in {"B4", "M"}
        and branching_certificate_status != "PASS"
    ):
        return "PARTIAL"
    if sum(oracle.cycle_cut_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if sum(oracle.obbt_problem_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if sum(oracle.edge_minor_cut_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if sum(oracle.angle_envelope_count for oracle in oracles) <= 0:
        return "PARTIAL"
    if method in {"B5", "M"} and any(
        oracle.parametric_obbt_cut_count <= 0 for oracle in oracles
    ):
        return "PARTIAL"
    if method == "B5" and any(
        oracle.spatial_nodes != 1 or oracle.spatial_branch_count != 0
        for oracle in oracles
    ):
        return "PARTIAL"
    return "PASS"
