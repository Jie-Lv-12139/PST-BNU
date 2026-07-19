#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from dataclasses import asdict, replace
from pathlib import Path

from pst_decomp.matpower_congestion_stress import (
    CongestionStressDistributionConfig,
    CongestionStressGeneratorConfig,
    build_congestion_stress_distribution_scenario_set,
    build_congestion_stress_scenario_set,
)
from pst_decomp.matpower_luo import (
    PARTITION_TRANSFER_MODES,
    solve_matpower_luo_decomposition,
)
from pst_decomp.matpower_network import PSTDevice
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


DEFAULT_REFERENCE = Path(
    "results/experiments/pglib_case30_pst2_comparators_pilot.json"
)
DEFAULT_SCREEN = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_ac_screen-s1710.json"
)
DEFAULT_DESIGN_SCREEN = Path(
    "results/experiments/"
    "pglib_case30_pst2_congestion_stress_oos_design_screen-"
    "cal12x20-s2026071811.json"
)
DEFAULT_DESIGN_SCREEN_SHA256 = (
    "76d201d81aaaeb371bcbf6018f01c5c5456bf9434effa48a3a08b461af9c44e4"
)
REQUIRED_ZERO_FIELDS = (
    "missing_dual_row_count",
    "cut_backing_missing_dual_leaf_count",
    "leaf_parametric_solver_failure_count",
    "leaf_parametric_certificate_failure_count",
    "leaf_parametric_time_limit_count",
    "leaf_parametric_refinement_solver_failure_count",
    "leaf_feasibility_cut_solver_failure_count",
    "leaf_feasibility_cut_certificate_failure_count",
    "leaf_feasibility_cut_time_limit_count",
    "leaf_feasibility_cut_refinement_solver_failure_count",
    "scenario_parallel_worker_failure_count",
    "perspective_obbt_solver_recovery_failure_count",
    "partition_reference_failure_count",
    "partition_reference_selection_failure_count",
    "partition_reference_selection_fallback_count",
    "partition_reanchor_solver_recovery_failure_count",
)
DEFAULT_WALL_SECONDS = 2600.0
DEFAULT_CERTIFICATE_RESERVE_SECONDS = 500.0


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run one solver-backed case30 congestion-stress M policy."
    )
    parser.add_argument("--radius", type=float, required=True)
    parser.add_argument("--reference", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--screen", type=Path, default=DEFAULT_SCREEN)
    parser.add_argument(
        "--design-screen",
        type=Path,
        default=DEFAULT_DESIGN_SCREEN,
    )
    parser.add_argument("--scale-screen", type=Path)
    parser.add_argument("--scale-screen-sha256")
    parser.add_argument("--distribution-scenario-count", type=int)
    parser.add_argument("--distribution-seed", type=int, default=2026071911)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--wall-seconds",
        type=float,
        default=DEFAULT_WALL_SECONDS,
    )
    parser.add_argument(
        "--certificate-reserve-seconds",
        type=float,
        default=DEFAULT_CERTIFICATE_RESERVE_SECONDS,
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--obbt-solver-name",
        choices=("CLARABEL", "GUROBI_NATIVE"),
        default="GUROBI_NATIVE",
    )
    parser.add_argument("--obbt-solver-threads", type=int, default=1)
    parser.add_argument(
        "--perspective-anchor-interaction-order",
        type=int,
        default=1,
    )
    parser.add_argument(
        "--perspective-obbt-wall-fraction",
        type=float,
        default=0.06,
    )
    parser.add_argument(
        "--fractional-reanchor-interaction-order",
        type=int,
    )
    parser.add_argument(
        "--partition-reference-max-rounds",
        type=int,
        default=0,
    )
    parser.add_argument(
        "--partition-transfer-mode",
        choices=PARTITION_TRANSFER_MODES,
        default="full",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        help="Optional outer-iteration cap for a preregistered diagnostic gate.",
    )
    return parser.parse_args()


def _radius_token(radius: float) -> str:
    return str(radius).replace(".", "p")


def _seconds_token(seconds: float) -> str:
    return (
        str(int(seconds))
        if seconds.is_integer()
        else str(seconds).replace(".", "p")
    )


def _default_output(
    radius: float,
    wall_seconds: float,
    certificate_reserve_seconds: float,
) -> Path:
    main_phase_seconds = wall_seconds - certificate_reserve_seconds
    return Path(
        "results/experiments/"
        "pglib_case30_pst2_congestion_stress_m_training-"
        f"rho{_radius_token(radius)}-"
        f"main{_seconds_token(main_phase_seconds)}-"
        f"certreserve{_seconds_token(certificate_reserve_seconds)}-s1710.json"
    )


def _default_distribution_output(
    radius: float,
    scenario_count: int,
    seed: int,
    wall_seconds: float,
    certificate_reserve_seconds: float,
) -> Path:
    main_phase_seconds = wall_seconds - certificate_reserve_seconds
    return Path(
        "results/experiments/"
        "pglib_case30_pst2_congestion_stress_distribution_m_training-"
        f"n{scenario_count}-s{seed}-rho{_radius_token(radius)}-"
        f"main{_seconds_token(main_phase_seconds)}-"
        f"certreserve{_seconds_token(certificate_reserve_seconds)}.json"
    )


def _load_and_validate_screen(path: Path, *, radius: float) -> dict[str, object]:
    path = Path(path)
    if not path.is_file():
        raise ValueError("congestion-stress AC screen artifact is missing")
    raw = path.read_bytes()
    screen = json.loads(raw.decode("utf-8"))
    required = {
        "status": "PARTIAL",
        "screen_result": "POSITIVE_CANDIDATE",
        "go_gate": "PASS_FOR_SOLVER_HEAVY_PILOT",
        "physical_complete": True,
        "formal_g4_authorized": False,
        "pst_branch_indices": [0, 17],
        "pst_step_degrees": [1.75, 1.75],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
    }
    for key, value in required.items():
        if screen.get(key) != value:
            raise ValueError(f"congestion-stress AC screen {key} mismatch")
    radius_row = next(
        (
            row
            for row in screen.get("radius_rows", [])
            if abs(float(row["radius"]) - radius) <= 1e-12
        ),
        None,
    )
    if radius_row is None:
        raise ValueError("requested radius is absent from the AC screen")
    if not any(int(tap) != 0 for tap in radius_row["best_tap_vector"]):
        raise ValueError("AC screen radius winner must be nonzero")
    return {
        "record": screen,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "expected_tap_vector": tuple(radius_row["best_tap_vector"]),
    }


def _load_and_validate_design_screen(
    path: Path,
    *,
    radius: float,
) -> dict[str, object]:
    path = Path(path)
    if not path.is_file():
        raise ValueError("congestion-stress OOS design screen is missing")
    raw = path.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    if sha256 != DEFAULT_DESIGN_SCREEN_SHA256:
        raise ValueError("congestion-stress OOS design screen hash mismatch")
    screen = json.loads(raw.decode("utf-8"))
    required = {
        "status": "PARTIAL",
        "go_gate": "PASS_FOR_FORMAL_PROTOCOL_REDESIGN",
        "formal_g4_authorized": False,
        "physical_complete": True,
        "global_cost_certification_complete": False,
        "pst_branch_indices": [0, 17],
        "pst_step_degrees": [1.75, 1.75],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
    }
    for key, value in required.items():
        if screen.get(key) != value:
            raise ValueError(
                f"congestion-stress OOS design screen {key} mismatch"
            )
    policy_key = "baseline_policy" if radius == 0.0 else "candidate_policy"
    expected_name = "saa_rho0" if radius == 0.0 else "dro_rho0p2"
    policy = screen.get(policy_key, {})
    if policy.get("name") != expected_name:
        raise ValueError("congestion-stress design policy name mismatch")
    tap = tuple(policy.get("tap_vector", ()))
    if len(tap) != 2 or not any(int(value) != 0 for value in tap):
        raise ValueError("congestion-stress design policy tap must be nonzero")
    return {
        "record": screen,
        "sha256": sha256,
        "expected_tap_vector": tap,
    }


def _load_and_validate_scale_screen(
    path: Path,
    *,
    expected_sha256: str,
    radius: float,
    scenario_count: int,
    seed: int,
) -> dict[str, object]:
    path = Path(path)
    if not path.is_file():
        raise ValueError("congestion-stress scale screen is missing")
    raw = path.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    if sha256 != expected_sha256:
        raise ValueError("congestion-stress scale screen hash mismatch")
    screen = json.loads(raw.decode("utf-8"))
    required = {
        "status": "PARTIAL",
        "screen_result": "POSITIVE_CANDIDATE",
        "go_gate": "PASS_FOR_SOLVER_HEAVY_TRAINING_SCALE",
        "physical_complete": True,
        "candidate_quality_refinement_complete": True,
        "training_scale_target_radius_separation": True,
        "training_scale_target_radius_margins_pass": True,
        "distribution_training_scale_preflight": True,
        "formal_g4_authorized": False,
        "pst_branch_indices": [0, 17],
        "pst_step_degrees": [1.75, 1.75],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
        "worker_failure_count": 0,
    }
    for key, value in required.items():
        if screen.get(key) != value:
            raise ValueError(
                f"congestion-stress scale screen {key} mismatch"
            )
    generator = screen.get("generator_configuration", {})
    if (
        generator.get("scenario_count") != scenario_count
        or generator.get("seed") != seed
    ):
        raise ValueError("congestion-stress scale screen distribution mismatch")
    radius_row = next(
        (
            row
            for row in screen.get("training_scale_target_radius_rows", ())
            if abs(float(row["radius"]) - radius) <= 1e-12
        ),
        None,
    )
    if radius_row is None:
        raise ValueError("requested radius is absent from the scale screen")
    tap = tuple(radius_row.get("best_tap_vector", ()))
    if len(tap) != 2 or not any(int(value) != 0 for value in tap):
        raise ValueError("scale-screen winner must be a nonzero two-PST tap")
    fingerprint = screen.get("scenario_set_fingerprint")
    if not isinstance(fingerprint, str) or not fingerprint:
        raise ValueError("scale-screen scenario fingerprint is missing")
    return {
        "record": screen,
        "sha256": sha256,
        "expected_tap_vector": tap,
        "training_scenario_set_fingerprint": fingerprint,
    }


def _validate_training_factors(training, screen) -> None:
    screen_scenarios = screen["record"]["scenario_set"]["scenarios"]
    screen_hashes = tuple(row["factor_sha256"] for row in screen_scenarios)
    training_hashes = tuple(
        scenario.factor_sha256 for scenario in training.scenarios
    )
    if training_hashes != screen_hashes:
        raise ValueError("training factors do not match the physical AC screen")


def _physical_best_tap_status(result, scenario_names) -> str:
    if result.best_tap_vector is None:
        return "PARTIAL"
    for name in scenario_names:
        matching = tuple(
            oracle
            for oracle in result.oracles
            if oracle.scenario_name == name
            and oracle.tap_vector == result.best_tap_vector
            and math.isfinite(oracle.upper_bound)
            and oracle.ac_balance_residual <= 1e-6
            and oracle.ac_limit_violation <= 1e-6
        )
        if not matching:
            return "PARTIAL"
    return "PASS"


def _git_commit() -> str:
    return subprocess.run(
        ("git", "rev-parse", "HEAD"),
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _json_safe(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def main() -> int:
    args = _parse_args()
    radius = float(args.radius)
    if radius not in {0.0, 0.2}:
        raise ValueError("pilot training radius must be exactly 0 or 0.2")
    if not math.isfinite(args.wall_seconds) or args.wall_seconds <= 0.0:
        raise ValueError("training wall limit must be finite and positive")
    certificate_reserve_seconds = float(args.certificate_reserve_seconds)
    if (
        not math.isfinite(certificate_reserve_seconds)
        or certificate_reserve_seconds < 0.0
        or certificate_reserve_seconds >= args.wall_seconds
    ):
        raise ValueError(
            "certificate reserve must be finite, nonnegative, and below the "
            "training wall limit"
        )
    if isinstance(args.workers, bool) or args.workers <= 0:
        raise ValueError("training workers must be positive")
    if args.max_iterations is not None and args.max_iterations <= 0:
        raise ValueError("training iteration cap must be positive")
    distribution_count = args.distribution_scenario_count
    if distribution_count is not None:
        distribution_config = CongestionStressDistributionConfig(
            scenario_count=distribution_count,
            seed=args.distribution_seed,
        )
        output = args.output or _default_distribution_output(
            radius,
            distribution_count,
            args.distribution_seed,
            args.wall_seconds,
            certificate_reserve_seconds,
        )
    else:
        distribution_config = None
        output = args.output or _default_output(
            radius,
            args.wall_seconds,
            certificate_reserve_seconds,
        )
    if output.exists():
        raise FileExistsError(f"refusing to overwrite training artifact: {output}")

    if distribution_config is None:
        screen_path = args.screen
        screen = _load_and_validate_screen(screen_path, radius=radius)
    elif args.scale_screen is not None:
        if not args.scale_screen_sha256:
            raise ValueError("scale screen requires its frozen SHA-256")
        screen_path = args.scale_screen
        screen = _load_and_validate_scale_screen(
            screen_path,
            expected_sha256=args.scale_screen_sha256,
            radius=radius,
            scenario_count=distribution_count,
            seed=args.distribution_seed,
        )
    else:
        if args.scale_screen_sha256 is not None:
            raise ValueError("scale-screen SHA-256 requires --scale-screen")
        screen_path = args.design_screen
        screen = _load_and_validate_design_screen(screen_path, radius=radius)
    named = build_named_publication_study(
        "case30",
        pst_count=2,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=args.reference,
    )
    study = replace(
        named.study,
        pst_devices=tuple(
            PSTDevice(device.branch_index, device.tap_values, 1.75)
            for device in named.study.pst_devices
        ),
    )
    if distribution_config is None:
        training = build_congestion_stress_scenario_set(
            study,
            role="TRAIN",
            config=CongestionStressGeneratorConfig(),
        )
        _validate_training_factors(training, screen)
    else:
        training = build_congestion_stress_distribution_scenario_set(
            study,
            role="TRAIN",
            config=distribution_config,
        )
        expected_fingerprint = screen.get(
            "training_scenario_set_fingerprint"
        )
        if (
            expected_fingerprint is not None
            and training.fingerprint != expected_fingerprint
        ):
            raise ValueError(
                "training set does not reproduce the frozen scale screen"
            )
    solver_configuration = {
        "method": "M",
        "max_iterations": args.max_iterations,
        "relative_gap_tolerance": 1e-4,
        "max_wall_seconds": args.wall_seconds,
        "oracle_ac_time_limit_seconds": 60.0,
        "scenario_parallel_workers": args.workers,
        "scenario_parallel_backend": "spawn_process",
        "ac_solver_threads_per_worker": 1,
        "obbt_solver_name": args.obbt_solver_name,
        "obbt_solver_threads": args.obbt_solver_threads,
        "main_oracle_relative_gap_tolerance": 1e-4,
        "perspective_obbt_wall_fraction": (
            args.perspective_obbt_wall_fraction
        ),
        "spatial_continuation_wall_fraction": 0.5,
        "perspective_prepass_max_rounds": 0,
        "perspective_prepass_wall_fraction": 0.25,
        "use_leaf_parametric_cuts": True,
        "leaf_parametric_wall_fraction": 0.35,
        "leaf_artificial_penalty": 1e6,
        "leaf_local_parametric_obbt_max_targets": 0,
        "leaf_local_parametric_obbt_wall_fraction": 0.4,
        "max_spatial_nodes": 7,
        "perspective_core_weight": 0.9,
        "perspective_anchor_interaction_order": (
            args.perspective_anchor_interaction_order
        ),
        "fractional_reanchor_interaction_order": (
            args.fractional_reanchor_interaction_order
        ),
        "parametric_obbt_variable_names": None,
        "partition_reference_max_rounds": (
            args.partition_reference_max_rounds
        ),
        "partition_transfer_mode": args.partition_transfer_mode,
        "require_branching_certificate": True,
        "branching_certificate_wall_fraction": (
            certificate_reserve_seconds / args.wall_seconds
        ),
        "initial_tap_vector": (0, 0),
    }
    result = solve_matpower_luo_decomposition(
        study,
        load_scenario_set=training,
        total_variation_radius=radius,
        **solver_configuration,
    )
    required_failures = {
        field: int(getattr(result, field)) for field in REQUIRED_ZERO_FIELDS
    }
    expected_tap = screen["expected_tap_vector"]
    physical_status = _physical_best_tap_status(
        result,
        training.scenario_names,
    )
    pilot_pass = (
        result.status == "PASS"
        and result.strict_luo_status == "PASS"
        and result.integrated_kocuk_luo_status == "PASS"
        and result.branching_certificate_status == "PASS"
        and result.best_tap_vector == expected_tap
        and result.best_tap_vector is not None
        and any(tap != 0 for tap in result.best_tap_vector)
        and physical_status == "PASS"
        and all(value == 0 for value in required_failures.values())
    )
    record = {
        "status": "PARTIAL",
        "publication_status": "PARTIAL_NOT_FORMAL_G4",
        "pilot_closure_gate": "PASS" if pilot_pass else "PARTIAL",
        "evidence_scope": (
            "SOLVER_BACKED_CONGESTION_STRESS_TRAINING_PILOT_"
            "NOT_FORMAL_G4_OR_HELD_OUT_EVIDENCE"
        ),
        "git_commit": _git_commit(),
        "screen_reference_path": str(screen_path),
        "screen_reference_sha256": screen["sha256"],
        "expected_screen_tap_vector": list(expected_tap),
        "tap_matches_screen_incumbent": result.best_tap_vector == expected_tap,
        "case_name": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": [device.branch_index for device in study.pst_devices],
        "pst_step_degrees": [device.step_deg for device in study.pst_devices],
        "tap_domains": [list(device.tap_values) for device in study.pst_devices],
        "tap_cost": 0.0,
        "pst_on_cycle": True,
        "total_variation_radius": radius,
        "full_l1_total_variation_convention": True,
        "training_scenario_set": training.to_record(),
        "training_scenario_set_fingerprint": training.fingerprint,
        "distribution_training_preflight": distribution_config is not None,
        "distribution_training_preflight_gate": (
            "PASS" if pilot_pass else "PARTIAL"
        ) if distribution_config is not None else None,
        "solver_configuration": _json_safe(solver_configuration),
        "wall_budget_schedule": {
            "outer_wall_seconds": args.wall_seconds,
            "main_phase_wall_seconds": (
                args.wall_seconds - certificate_reserve_seconds
            ),
            "branching_certificate_reserve_seconds": (
                certificate_reserve_seconds
            ),
        },
        "required_failure_counts": required_failures,
        "optional_strengthening_diagnostics": {
            "cycle_sdp_solver_error_count": result.cycle_sdp_solver_error_count,
            "cycle_sdp_skipped_cycle_count": result.cycle_sdp_skipped_cycle_count,
            "gate_semantics": (
                "REPORTED_NOT_REQUIRED_CYCLE_SDP_ROWS_RETAINED_ONLY_AFTER_PSD_AUDIT"
            ),
        },
        "nonbinding_oracle_diagnostics": {
            "all_oracle_missing_dual_leaf_count": (
                result.missing_dual_leaf_count
            ),
            "gate_semantics": (
                "RAW_GAPS_REPORTED_HARD_GATE_COUNTS_ONLY_CUT_BACKING_"
                "LEAVES_WITHOUT_COMPLETE_PARAMETRIC_BUNDLE_COVERAGE"
            ),
        },
        "selected_tap_physical_status": physical_status,
        "formal_g4_authorized": False,
        "result": _json_safe(asdict(result)),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(output)
    print(json.dumps({
        "output": str(output),
        "status": record["status"],
        "pilot_closure_gate": record["pilot_closure_gate"],
        "algorithm_status": result.status,
        "strict_luo_status": result.strict_luo_status,
        "integrated_kocuk_luo_status": result.integrated_kocuk_luo_status,
        "best_tap_vector": result.best_tap_vector,
        "expected_screen_tap_vector": expected_tap,
        "lower_bound": _json_safe(result.lower_bound),
        "upper_bound": _json_safe(result.upper_bound),
        "relative_gap": _json_safe(result.relative_gap),
        "termination_reason": result.termination_reason,
        "wall_seconds": result.wall_seconds,
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
