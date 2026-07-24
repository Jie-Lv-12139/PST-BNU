#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path

from experiments.run_case30_13tap_b2_global_lb_diagnostic import (
    _build_scenario,
)
from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_perspective import (
    solve_matpower_perspective_reference_cuts,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments/case30_common_core_sstar_bracketing_"
    "preregistration.json"
)
PROTOCOL_HASH = PROTOCOL.with_suffix(".sha256")
OUTPUT = (
    ROOT
    / "results/experiments/case30_common_core_sstar_"
    "bracketing_v1.json"
)
CHECKPOINT = OUTPUT.with_suffix(".checkpoint.json")
SOLVED_STATUSES = frozenset({"optimal", "optimal_inaccurate"})


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(
            payload,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _load_protocol() -> tuple[dict, str]:
    raw = PROTOCOL.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    actual = hashlib.sha256(raw).hexdigest()
    recorded = PROTOCOL_HASH.read_text(encoding="utf-8").split()[0]
    if actual != recorded:
        raise ValueError("case30 common-core protocol hash mismatch")
    if payload["status"] != "FROZEN_BEFORE_COMMON_CORE_BRACKETING_RUN":
        raise ValueError("case30 common-core protocol is not frozen")
    if _sha256(Path(__file__)) != payload["runner"]["sha256"]:
        raise ValueError("case30 common-core runner drifted")
    for item in payload["frozen_inputs"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(
                f"case30 common-core frozen input drifted: {item['path']}"
            )
    return payload, actual


def _checkpoint(
    *,
    protocol_sha256: str,
    status: str,
    started: float,
    detail: str,
    output_sha256: str | None = None,
) -> dict:
    return {
        "schema_version": "case30-common-core-sstar-checkpoint-v1",
        "status": status,
        "detail": detail,
        "protocol_sha256": protocol_sha256,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_wall_seconds": time.perf_counter() - started,
        "output_sha256": output_sha256,
        "fixed_y_kocuk_rerun_launched": False,
        "inherited_partition_reconstruction_launched": False,
        "cglp_launched": False,
        "tap_cartesian_product_materialized": False,
    }


def _finite(value) -> bool:
    return value is not None and math.isfinite(float(value))


def _run(protocol: dict, protocol_sha256: str, started: float) -> dict:
    _atomic_write(
        CHECKPOINT,
        _checkpoint(
            protocol_sha256=protocol_sha256,
            status="RUNNING",
            started=started,
            detail="COMMON_CORE_CONIC_DUAL_SELECTION",
        ),
    )
    _unused_base_study, scenario_set = _build_scenario(protocol)
    study = scenario_set.studies[0]
    source = protocol["consumed_development_factor"]
    frozen = protocol["frozen_point"]
    scenario = scenario_set.scenarios[0]
    identity = {
        "factor_sha256_matches": (
            scenario.factor_sha256 == source["factor_sha256"]
        ),
        "scenario_fingerprint_matches": (
            scenario_set.fingerprint
            == source["optimizer_scenario_set_fingerprint"]
        ),
        "pst_branch_indices_match": (
            [device.branch_index for device in study.pst_devices]
            == source["pst_branch_indices"]
        ),
        "tap_values_match": (
            all(
                list(device.tap_values) == source["tap_values"]
                for device in study.pst_devices
            )
        ),
        "degrees_per_tap_match": (
            all(
                device.step_deg == source["degrees_per_tap"]
                for device in study.pst_devices
            )
        ),
        "selector_width_is_26": study.selector_layout.width == 26,
        "analytical_cardinality_is_169": study.tap_vector_count == 169,
    }
    if not all(identity.values()):
        raise ValueError(f"case30 common-core identity failed: {identity}")

    taps = tuple(int(value) for value in frozen["challenger_tap_vector"])
    challenger = study.selector_layout.encode(taps)
    numerical = protocol["numerical_protocol"]
    reference_bundle = solve_matpower_perspective_reference_cuts(
        study,
        challenger,
        (("common_core_at_frozen_challenger", challenger),),
        bounds=build_matpower_root_bounds(study),
        parametric_obbt_cuts=(),
        cycle_mccormick_cuts=(),
        cycle_sdp_cuts=(),
        objective_tolerance=float(numerical["objective_tolerance"]),
        feasibility_tolerance=float(numerical["feasibility_tolerance"]),
        reference_linf_weight=0.0,
        selection_order="reference_dual_feasible",
        artificial_penalty=float(numerical["artificial_penalty"]),
        use_edge_minor_cuts=False,
        use_angle_envelopes=False,
        time_limit_seconds=float(numerical["wall_seconds"]),
        numerical_profile="default",
    )[0]
    baseline = reference_bundle.baseline_cut
    selection = reference_bundle.selection
    selected = reference_bundle.selected_cut
    if selected is None:
        raise ValueError(
            "common-core reference-first selector returned no certified row"
        )

    selected_support = float(selected.value(challenger))
    common_upper = selection.reference_first_support_upper_bound
    stationarity = selection.stationarity_residual
    cone = selection.cone_residual
    raw_support = selection.raw_reference_support
    certified_support = selection.certified_reference_support
    weak_duality_residual = max(
        0.0,
        selected_support - float(baseline.primal_objective),
    )
    row_identity_residual = (
        math.inf
        if certified_support is None
        else abs(selected_support - float(certified_support))
    )
    fallback_or_recovery = bool(
        selection.secondary_objective_fallback
        or selection.fallback_recovery_attempted
        or selection.fallback_recovery_succeeded
    )
    certificate_values = (
        common_upper,
        stationarity,
        cone,
        raw_support,
        certified_support,
        selection.reference_first_support_solver_gap,
        selection.reference_first_primal_residual,
        selection.reference_first_dual_residual,
    )
    residual_gate = {
        "baseline_solver_status_pass": (
            baseline.solver_status in SOLVED_STATUSES
        ),
        "selection_status_pass": (
            selection.success
            and selection.selection_order == "reference_dual_feasible"
        ),
        "all_required_certificate_values_finite": all(
            _finite(value) for value in certificate_values
        ),
        "no_fallback_or_recovery": not fallback_or_recovery,
        "stationarity_scaled_residual_pass": (
            _finite(stationarity)
            and float(stationarity)
            <= float(numerical["scaled_residual_tolerance"])
        ),
        "cone_scaled_residual_pass": (
            _finite(cone)
            and float(cone)
            <= float(numerical["scaled_residual_tolerance"])
        ),
        "weak_duality_residual_pass": (
            weak_duality_residual
            <= float(numerical["weak_duality_tolerance"])
        ),
        "row_value_identity_pass": (
            row_identity_residual
            <= float(numerical["row_value_identity_tolerance"])
        ),
        "common_core_lower_not_above_upper": (
            _finite(common_upper)
            and selected_support
            <= float(common_upper)
            + float(numerical["row_value_identity_tolerance"])
        ),
    }
    certificate_pass = all(residual_gate.values())

    current_envelope = float(frozen["current_master_envelope_e"])
    target = float(frozen["five_percent_required_threshold_t"])
    spatial_lower = float(frozen["fixed_y_spatial_lower_bound_l_sp"])
    s_star_lower = selected_support if certificate_pass else None
    s_star_upper = spatial_lower if certificate_pass else None
    if not certificate_pass:
        status = "PARTIAL_NUMERICAL_BLOCKER_COMMON_CORE_CERTIFICATE"
    elif s_star_lower >= target:
        status = "PASS_EXISTING_FAMILY_SUPPORTS_TARGET_BY_LOWER_BOUND"
    elif s_star_upper < target:
        status = "PASS_EXISTING_FAMILY_STRUCTURALLY_BELOW_TARGET"
    else:
        status = (
            "PARTIAL_NUMERICAL_BLOCKER_S_STAR_INTERVAL_STRADDLES_TARGET"
        )

    master_lift_lower = (
        None if s_star_lower is None else s_star_lower - current_envelope
    )
    master_lift_upper = (
        None if s_star_upper is None else s_star_upper - current_envelope
    )
    post_row_envelope = (
        None
        if s_star_lower is None
        else max(current_envelope, s_star_lower)
    )
    s_star_gap = (
        None
        if s_star_lower is None or s_star_upper is None
        else s_star_upper - s_star_lower
    )
    s_star_relative_gap = (
        None
        if s_star_gap is None
        else s_star_gap / max(1.0, abs(s_star_upper))
    )
    common_gap = (
        None
        if common_upper is None
        else float(common_upper) - selected_support
    )
    common_relative_gap = (
        None
        if common_gap is None
        else common_gap / max(1.0, abs(float(common_upper)))
    )

    return {
        "schema_version": "case30-common-core-sstar-bracketing-result-v1",
        "status": status,
        "claim_scope": (
            "partition-independent certified lower and upper bracket on "
            "pointwise S-star at the frozen challenger; not an exact "
            "optimal-separation result"
        ),
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_wall_seconds": time.perf_counter() - started,
        "protocol": {
            "path": str(PROTOCOL.relative_to(ROOT)),
            "sha256": protocol_sha256,
        },
        "identity_checks": identity,
        "frozen_point": frozen,
        "common_core_definition": protocol["common_core_definition"],
        "dominance_theorem": protocol["dominance_theorem"],
        "solver_execution": {
            "common_core_complete_recourse_solve_launched": True,
            "reference_first_conic_dual_selection_launched": True,
            "fixed_y_kocuk_rerun_launched": False,
            "inherited_partition_reconstruction_launched": False,
            "ordinary_inherited_partition_cglp_launched": False,
            "b2_launched": False,
            "new_case_launched": False,
            "tap_cartesian_product_materialized": False,
        },
        "common_core_certificate": {
            "baseline_solver_status": baseline.solver_status,
            "baseline_primal_objective": baseline.primal_objective,
            "baseline_dual_objective": baseline.dual_objective,
            "baseline_dual_objective_gap": baseline.dual_objective_gap,
            "baseline_dual_relative_gap": baseline.dual_relative_gap,
            "baseline_certified_support": baseline.value(challenger),
            "artificial_slack": baseline.artificial_slack,
            "artificial_penalty": baseline.artificial_penalty,
            "softened_constraint_count": (
                baseline.softened_constraint_count
            ),
            "selection_status": selection.status,
            "selection_order": selection.selection_order,
            "selected_certified_support_lower_bound": selected_support,
            "reference_first_support_upper_bound": common_upper,
            "common_core_optimality_gap": common_gap,
            "common_core_relative_optimality_gap": common_relative_gap,
            "reference_first_support_solver_gap": (
                selection.reference_first_support_solver_gap
            ),
            "reference_first_primal_residual": (
                selection.reference_first_primal_residual
            ),
            "reference_first_dual_residual": (
                selection.reference_first_dual_residual
            ),
            "stationarity_scaled_residual": stationarity,
            "stationarity_absolute_residual": (
                selection.stationarity_absolute_residual
            ),
            "cone_scaled_residual": cone,
            "cone_absolute_residual": selection.cone_absolute_residual,
            "source_weak_duality_residual": weak_duality_residual,
            "row_value_identity_residual": row_identity_residual,
            "raw_anchor_support": selection.raw_anchor_support,
            "certified_anchor_support": (
                selection.certified_anchor_support
            ),
            "raw_reference_support": raw_support,
            "certified_reference_support": certified_support,
            "original_dual_gap": selection.original_dual_gap,
            "certification_margin": selection.certification_margin,
            "secondary_objective_fallback": (
                selection.secondary_objective_fallback
            ),
            "fallback_recovery_attempted": (
                selection.fallback_recovery_attempted
            ),
            "fallback_recovery_succeeded": (
                selection.fallback_recovery_succeeded
            ),
            "failure_reason": selection.failure_reason,
            "globally_valid_all_y": certificate_pass,
            "coefficients": list(selected.coefficients),
            "constant": selected.constant,
            "anchor": list(selected.anchor),
            "residual_gate": residual_gate,
            "certificate_pass": certificate_pass,
        },
        "required_ablation": {
            "production_partition_cglp_support_s_old": None,
            "s_old_unavailable_reason": (
                "the exact historical production leaf rows and inherited "
                "partition snapshot were not persisted"
            ),
            "s_star_lower_bound": s_star_lower,
            "s_star_upper_bound": s_star_upper,
            "s_star_absolute_optimality_gap": s_star_gap,
            "s_star_relative_optimality_gap": s_star_relative_gap,
            "certified_lift_vs_s_old_lower_bound": None,
            "certified_lift_vs_s_old_upper_bound": None,
            "current_master_envelope_e": current_envelope,
            "certified_master_lift_lower_bound": master_lift_lower,
            "certified_master_lift_upper_bound": master_lift_upper,
            "post_row_envelope_lower_bound_at_challenger": (
                post_row_envelope
            ),
            "master_envelope_non_decrease_at_challenger": (
                None
                if post_row_envelope is None
                else post_row_envelope >= current_envelope
            ),
            "master_reoptimization_executed": False,
            "production_ablation_complete": False,
            "implemented_optimal_separator_strength_increased": None,
            "certified_family_support_above_current_envelope": (
                None
                if s_star_lower is None
                else s_star_lower > current_envelope
            ),
        },
        "required_certificates": {
            "stationarity_residual": stationarity,
            "cone_residual": cone,
            "source_weak_duality_residual": weak_duality_residual,
            "ordinary_inherited_partition_cglp_residual": None,
            "cglp_not_run_reason": (
                "the exact inherited partition remains unavailable"
            ),
            "common_core_row_globally_valid_all_y": certificate_pass,
            "s_star_optimality_certified": False,
            "expressivity_loss_interval": (
                None
                if s_star_lower is None
                else [0.0, spatial_lower - s_star_lower]
            ),
            "implementation_separation_loss_interval": (
                None
                if master_lift_lower is None
                else [master_lift_lower, master_lift_upper]
            ),
        },
        "classification": {
            "family_sufficient_at_challenger": (
                None
                if s_star_lower is None or s_star_lower < target
                else True
            ),
            "family_structurally_insufficient_at_challenger": (
                None
                if s_star_upper is None or s_star_upper >= target
                else True
            ),
            "interval_straddles_target": (
                certificate_pass
                and s_star_lower < target <= s_star_upper
            ),
            "exact_s_star_available": False,
            "theory_family_change_authorized": False,
            "optimal_separator_integration_authorized": (
                certificate_pass and s_star_lower >= target
            ),
            "new_case_computation_authorized": False,
            "case_complete": False,
            "project_complete": False,
        },
        "next_authorized_action": (
            "recover an already-existing exact inherited partition snapshot; "
            "otherwise retain PARTIAL and do not integrate, change the cut "
            "family, or launch a new case"
        ),
    }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case30 common-core result"
        )
    started = time.perf_counter()
    protocol, protocol_sha256 = _load_protocol()
    try:
        result = _run(protocol, protocol_sha256, started)
    except BaseException as exc:
        failure = {
            "schema_version": (
                "case30-common-core-sstar-bracketing-result-v1"
            ),
            "status": "PARTIAL_NUMERICAL_BLOCKER_RUNTIME_FAILURE",
            "observed_at_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_wall_seconds": time.perf_counter() - started,
            "protocol": {
                "path": str(PROTOCOL.relative_to(ROOT)),
                "sha256": protocol_sha256,
            },
            "error_type": type(exc).__name__,
            "error": str(exc),
            "fixed_y_kocuk_rerun_launched": False,
            "tap_cartesian_product_materialized": False,
            "case_complete": False,
            "project_complete": False,
        }
        _atomic_write(OUTPUT, failure)
        output_sha256 = _sha256(OUTPUT)
        _atomic_write(
            CHECKPOINT,
            _checkpoint(
                protocol_sha256=protocol_sha256,
                status="FAILED",
                started=started,
                detail=f"{type(exc).__name__}: {exc}",
                output_sha256=output_sha256,
            ),
        )
        raise

    _atomic_write(OUTPUT, result)
    output_sha256 = _sha256(OUTPUT)
    _atomic_write(
        CHECKPOINT,
        _checkpoint(
            protocol_sha256=protocol_sha256,
            status="FINISHED",
            started=started,
            detail=result["status"],
            output_sha256=output_sha256,
        ),
    )
    print(json.dumps({
        "status": result["status"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "s_star_lower_bound": (
            result["required_ablation"]["s_star_lower_bound"]
        ),
        "s_star_upper_bound": (
            result["required_ablation"]["s_star_upper_bound"]
        ),
        "s_old": (
            result["required_ablation"][
                "production_partition_cglp_support_s_old"
            ]
        ),
        "fixed_y_kocuk_rerun_launched": False,
        "tap_cartesian_product_materialized": False,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
