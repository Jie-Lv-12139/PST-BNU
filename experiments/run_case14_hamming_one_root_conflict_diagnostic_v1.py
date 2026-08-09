#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import json
import math
import platform
import subprocess
import time
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    ROOT,
    build_case14_study,
    case14_cycle_branches,
    non_load_case_fingerprint,
)
from pst_decomp.matpower_conflict_cuts import (
    solve_matpower_hamming_one_root_conflict_cut,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_hamming_one_root_conflict_diagnostic_v1_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_hamming_one_root_conflict_diagnostic_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _json_number(value):
    number = float(value)
    return number if math.isfinite(number) else None


def _load_inputs():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DIAGNOSTIC_RUN":
        raise ValueError("diagnostic preregistration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(f"registered source drifted: {source['path']}")
    scenario_spec = registration["frozen_scenario"]
    scenario_path = ROOT / scenario_spec["path"]
    if _sha256(scenario_path) != scenario_spec["sha256"]:
        raise ValueError("frozen scenario drifted")
    anchor_source = registration["anchor"]
    if _sha256(ROOT / anchor_source["source_path"]) != anchor_source["source_sha256"]:
        raise ValueError("registered anchor source drifted")
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    branches = tuple(registration["pst"]["branch_indices"])
    study = build_case14_study(branches)
    if (
        study.network.source_sha256 != registration["network"]["sha256"]
        or non_load_case_fingerprint(study.network)
        != registration["network"]["non_load_fingerprint"]
        or study.selector_layout.block_sizes != (13, 13, 13, 13)
        or study.tap_vector_count != 28561
        or study.tap_cost((0, 0, 0, 0)) != 0.0
        or any(
            device.branch_index not in frozenset(case14_cycle_branches())
            for device in study.pst_devices
        )
    ):
        raise ValueError("case14 4x13 physical identity drifted")
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="INTEGRATION",
        scenario_names=(scenario["scenario_name"],),
        bus_load_multiplier_rows=(scenario["bus_load_multipliers"],),
        nominal_probabilities=(1.0,),
        generator_name="case14_zero_infeasible_restoration_formal_v1",
        generator_configuration={
            "source_factor_sha256": scenario["factor_sha256"],
            "seed": int(scenario["generator"]["seed"]),
            "relative_log_sigma": float(
                scenario["generator"]["relative_log_sigma"]
            ),
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "non_load_network_data": "unchanged",
        },
    )
    if scenario_set.fingerprint != scenario_spec["scenario_set_fingerprint"]:
        raise ValueError("frozen scenario fingerprint drifted")
    return registration, scenario_set.studies[0]


def _certificate_record(certificate):
    return {
        "tap_vector": list(certificate.tap_vector),
        "status": certificate.status,
        "solver_status": certificate.solver_status,
        "lower_bound": _json_number(certificate.lower_bound),
        "wall_seconds": certificate.wall_seconds,
        "wall_time_limit_seconds": certificate.wall_time_limit_seconds,
        "time_limit_reached": certificate.time_limit_reached,
        "obbt_problem_count": certificate.obbt_problem_count,
        "obbt_improved_bound_count": certificate.obbt_improved_bound_count,
        "dual_obbt_improved_bound_count": (
            certificate.dual_obbt_improved_bound_count
        ),
        "obbt_solver_failure_count": certificate.obbt_solver_failure_count,
        "cycle_mccormick_cut_count": certificate.cycle_mccormick_cut_count,
        "cycle_discretized_mccormick_cut_count": (
            certificate.cycle_discretized_mccormick_cut_count
        ),
        "cycle_sdp_cut_count": certificate.cycle_sdp_cut_count,
        "cycle_sdp_solver_error_count": (
            certificate.cycle_sdp_solver_error_count
        ),
        "cycle_sdp_skipped_cycle_count": (
            certificate.cycle_sdp_skipped_cycle_count
        ),
        "edge_minor_cut_count": certificate.edge_minor_cut_count,
        "angle_envelope_count": certificate.angle_envelope_count,
    }


def _selector_geometry(study, cut):
    if cut is None:
        return {
            "cartesian_vectors_checked_post_run": 0,
            "excluded_pure_selector_count": 0,
            "audit_status": "NOT_APPLICABLE_NO_ACCEPTED_CUT",
        }
    excluded = 0
    max_feasible_value = float("-inf")
    for tap in itertools.product(*study.selector_layout.tap_values_by_device):
        value = cut.value(study.selector_layout.encode(tap))
        excluded += int(value > 1e-9)
        if value <= 1e-9:
            max_feasible_value = max(max_feasible_value, value)
    return {
        "scope": "post_run_geometry_only_never_passed_to_master_or_oracle",
        "cartesian_vectors_checked_post_run": study.tap_vector_count,
        "excluded_pure_selector_count": excluded,
        "expected_excluded_pure_selector_count": (
            cut.excluded_pure_selector_count
        ),
        "max_nonexcluded_cut_value": max_feasible_value,
        "audit_status": (
            "PASS"
            if excluded == cut.excluded_pure_selector_count
            and max_feasible_value <= 1e-9
            else "FAIL"
        ),
    }


def _render(record):
    attempt = record["attempt"]
    checks = record["checks"]
    rows = [
        "# Case14 4x13 Hamming-One Root Conflict Diagnostic",
        "",
        f"Status: `{record['status']}`",
        f"Role: `{record['role']}` (not a paper effect comparison)",
        f"Anchor / dropped PST: `{tuple(attempt['anchor_tap_vector'])}` / "
        f"`{attempt['dropped_device_index']}`",
        f"Root-infeasible completions: "
        f"`{attempt['certified_infeasible_completion_count']} / "
        f"{attempt['required_completion_count']}`",
        f"Attempt wall time: `{attempt['wall_seconds']:.3f} s`",
        f"Generalized cut accepted: `{checks['generalized_cut_accepted']}`",
        f"Exact pure selectors excluded: "
        f"`{checks['selector_geometry']['excluded_pure_selector_count']}`",
        "",
        "| Varying PST tap | Root status | Solver status | Wall (s) |",
        "|---:|---|---|---:|",
    ]
    for certificate in record["completion_certificates"]:
        rows.append(
            f"| {certificate['tap_vector'][attempt['dropped_device_index']]} "
            f"| {certificate['status']} | {certificate['solver_status']} "
            f"| {certificate['wall_seconds']:.3f} |"
        )
    rows.extend((
        "",
        "The gate is deliberately one-sided: only 13/13 strict fixed-tap root",
        "infeasibility certificates create the cut. A feasible relaxation, time",
        "limit, solver failure, or tap mismatch rejects it and preserves no-good",
        "fallback. No original-AC solution, objective, B1 truth, or Cartesian",
        "optimum was used by this diagnostic.",
    ))
    return "\n".join(rows) + "\n"


def main() -> int:
    report = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or report.exists():
        raise FileExistsError("refusing to overwrite conflict diagnostic")
    registration, scenario_study = _load_inputs()
    config = registration["configuration"]
    started_at = _utc_now()
    attempt = solve_matpower_hamming_one_root_conflict_cut(
        scenario_study,
        registration["anchor"]["tap_vector"],
        scenario_name=registration["frozen_scenario"]["path"],
        dropped_device_index=int(
            registration["anchor"]["dropped_device_index"]
        ),
        completion_wall_seconds=float(config["completion_wall_seconds"]),
        total_wall_seconds=float(config["total_wall_seconds"]),
        stop_on_first_noncertificate=bool(
            config["stop_on_first_noncertificate"]
        ),
        allow_certified_subset=bool(
            config.get("allow_certified_subset", False)
        ),
        minimum_certified_completion_count=int(
            config.get("minimum_certified_completion_count", 2)
        ),
        certificate_solver_kwargs={
            "use_kocuk_callback_policy": bool(
                config["kocuk_callback_policy"]
            ),
            "max_cut_rounds": int(config["max_cut_rounds"]),
            "cut_tolerance": float(config["cut_tolerance"]),
            "solver_name": str(config["root_solver"]),
            "obbt_solver_name": str(config["obbt_solver"]),
            "obbt_solver_threads": int(config["obbt_threads"]),
        },
    )
    geometry = _selector_geometry(scenario_study, attempt.cut)
    accepted = attempt.cut is not None and geometry["audit_status"] == "PASS"
    status = (
        "PASS_CONFLICT_CUT_CERTIFIED"
        if accepted
        else "PARTIAL_CONFLICT_CUT_NOT_CERTIFIED"
    )
    cut_record = None
    if attempt.cut is not None:
        cut_record = {
            "source": attempt.cut.source,
            "constant": attempt.cut.constant,
            "nonzero_coefficient_indices": [
                index
                for index, coefficient in enumerate(attempt.cut.coefficients)
                if coefficient != 0.0
            ],
            "nonzero_coefficients": [
                coefficient
                for coefficient in attempt.cut.coefficients
                if coefficient != 0.0
            ],
            "anchor_margin": attempt.cut.anchor_margin,
            "certificate_kind": attempt.cut.certificate_kind,
            "certified_completion_count": (
                attempt.cut.certified_completion_count
            ),
            "excluded_pure_selector_count": (
                attempt.cut.excluded_pure_selector_count
            ),
        }
    record = {
        "schema_version": registration["output_schema_version"],
        "status": status,
        "role": registration["role"],
        "started_at_utc": started_at,
        "finished_at_utc": _utc_now(),
        "preregistration_path": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": _sha256(PREREGISTRATION),
        "configuration": config,
        "attempt": {
            "status": attempt.status,
            "failure_reason": attempt.failure_reason,
            "scenario_name": attempt.scenario_name,
            "anchor_tap_vector": list(attempt.anchor_tap_vector),
            "dropped_device_index": attempt.dropped_device_index,
            "fixed_device_indices": list(attempt.fixed_device_indices),
            "required_completion_count": attempt.required_completion_count,
            "attempted_completion_count": attempt.attempted_completion_count,
            "certified_infeasible_completion_count": (
                attempt.certified_infeasible_completion_count
            ),
            "wall_seconds": attempt.wall_seconds,
        },
        "completion_certificates": [
            _certificate_record(certificate)
            for certificate in attempt.completion_certificates
        ],
        "cut": cut_record,
        "checks": {
            "all_13_completions_attempted": (
                attempt.attempted_completion_count == 13
            ),
            "all_13_completions_certified_infeasible": (
                attempt.certified_infeasible_completion_count == 13
            ),
            "generalized_cut_accepted": accepted,
            "original_ac_called": False,
            "master_called": False,
            "b1_or_cartesian_optimum_used": False,
            "selector_geometry": geometry,
        },
        "material_passport": {
            "data_sources": [
                registration["network"]["path"],
                registration["frozen_scenario"]["path"],
                registration["anchor"]["source_path"],
            ],
            "transformations": [
                "same frozen active/reactive bus multipliers",
                "13 fixed-tap strong Kocuk root-relaxation solves",
                "strict all-completions certificate gate",
                "post-run selector-geometry audit only if accepted",
            ],
            "solver_backed": True,
            "manual_edits_to_results": False,
            "paper_effect_claim_ready": False,
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "git_head": subprocess.check_output(
                ("git", "rev-parse", "HEAD"),
                cwd=ROOT,
                text=True,
            ).strip(),
        },
        "conclusion": (
            "The strict fixed-tap root certificates support a single-coordinate "
            f"conflict covering {attempt.cut.excluded_pure_selector_count} "
            "discrete selector vectors. Formal matched master evidence is still "
            "required."
            if accepted
            else "PARTIAL: this anchor/configuration did not provide all 13 "
            "strict root-infeasibility certificates, so no generalized cut "
            "is valid and exact no-good fallback remains required."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    report.write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "certified": attempt.certified_infeasible_completion_count,
        "required": attempt.required_completion_count,
        "wall_seconds": attempt.wall_seconds,
        "output": str(OUTPUT),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
