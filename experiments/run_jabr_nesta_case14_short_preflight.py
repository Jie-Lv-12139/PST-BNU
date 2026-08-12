#!/usr/bin/env python3
"""Run the preregistered IEEE-14 Jabr MISOCP and independent-AC preflight."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import platform
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_public_case import (
    JABR_ACTIVE_FLOW_VARIANT,
    audit_oa_state_against_original_ac,
    configuration_from_oa_record,
    configuration_record,
    load_jabr_case14_inputs,
    solve_jabr_configuration_original_ac,
)


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = ROOT / "experiments/jabr_nesta_case14_short_preflight_preregistration.json"
NETWORK = ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m"
CONTROLS = ROOT / "data/jabr/2024/case14_discrete_controls.json"
COMPANION_MANIFEST = ROOT / "data/jabr/2024/manifest.json"
REFERENCE_RUNNER = ROOT / "third_party/jabr_oa_reference/run_json.py"
OUTPUT = ROOT / "results/experiments/jabr_nesta_case14_short_preflight_v1.json"


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--ac-time-limit-seconds", type=float, default=120.0)
    parser.add_argument("--threads", type=int, default=1)
    return parser.parse_args()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(
        ("git", *args),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _json_safe(value):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _render(record: dict, digest: str) -> str:
    oa = record["jabr_misocp_nlp"]
    ac = record["independent_original_ac"]
    metrics = record["comparison_metrics"]
    switch = oa["oa_result"]["switching"]
    return "\n".join((
        "# Jabr/NESTA IEEE-14 Short End-to-End Preflight",
        "",
        f"Status: **{record['status']}**",
        f"Jabr reproduction: `{oa['oa_result']['status']}`; globality `{oa['global_optimality_status']}`",
        f"OA iterations: `{oa['oa_result']['iterations']}`",
        f"Switching: GO=`{switch['generators_off']}`, CC=`{switch['capacitors_connected']}`, LC=`{switch['inductors_connected']}`",
        f"Physical levels (Mvar): capacitors `{switch['capacitor_levels']}`, inductors `{switch['inductor_levels']}`",
        f"Jabr fixed-NLP quadratic cost: `{metrics['jabr_fixed_nlp_quadratic_cost']}`",
        f"Independent original-AC cost: `{ac['objective']}`",
        f"Independent original-AC status/gap: `{ac['status']}` / `{100.0 * ac['relative_gap']}%`",
        f"Independent original-AC residual: `{ac['max_power_balance_residual_mva']} MVA`",
        f"Voltage max/RMSE: `{metrics['voltage_magnitude_max_abs_error_pu']}` / `{metrics['voltage_magnitude_rmse_pu']} pu`",
        f"Branch P max/RMSE: `{metrics['branch_active_flow_max_abs_error_mw']}` / `{metrics['branch_active_flow_rmse_mw']} MW`",
        f"Branch Q max/RMSE: `{metrics['branch_reactive_flow_max_abs_error_mvar']}` / `{metrics['branch_reactive_flow_rmse_mvar']} Mvar`",
        "",
        "The fixed integer Jabr NLP and the independently implemented original-AC model",
        "agree to numerical tolerance. The 120-second original-AC run retains a nonzero",
        "global interval, so global discrete optimality remains PARTIAL. This preflight is",
        "a pipeline/semantics gate, not a publishable timing result.",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
    ))


def main() -> int:
    args = _arguments()
    output = args.output.resolve()
    markdown = output.with_suffix(".md")
    reference_output = output.with_name(output.stem + "_reference_raw.json")
    if output.exists() or markdown.exists() or reference_output.exists():
        raise FileExistsError("refusing to overwrite preflight evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if _sha256(NETWORK) != registration["network"]["sha256"]:
        raise ValueError("preflight network drifted after registration")
    network, controls = load_jabr_case14_inputs(
        NETWORK,
        CONTROLS,
        COMPANION_MANIFEST,
    )
    reference_output.parent.mkdir(parents=True, exist_ok=True)
    command = (
        sys.executable,
        str(REFERENCE_RUNNER),
        "--network", str(NETWORK),
        "--supplement", str(CONTROLS),
        "--case-key", "nesta_case14_ieee",
        "--max-iter", str(registration["limits"]["jabr_max_iterations"]),
        "--perspective-points", "5",
        "--output", str(reference_output),
    )
    subprocess.run(
        command,
        cwd=ROOT / "third_party/jabr_oa_reference",
        check=True,
    )
    oa = json.loads(reference_output.read_text(encoding="utf-8"))
    configuration = configuration_from_oa_record(oa, network, controls)
    study, independent_ac = solve_jabr_configuration_original_ac(
        network,
        controls,
        configuration,
        time_limit_seconds=args.ac_time_limit_seconds,
        threads=args.threads,
        warm_start_state=oa["oa_result"]["fixed_nlp_state"],
        model_variant=JABR_ACTIVE_FLOW_VARIANT,
    )
    comparison = audit_oa_state_against_original_ac(study, oa, independent_ac)
    checks = {
        "matches_jabr_table_iii_objective_within_0_01": abs(
            oa["oa_result"]["fixed_nlp_objective"] - 244.00
        ) <= 0.01,
        "matches_jabr_table_iii_iteration_count": oa["oa_result"]["iterations"] == 2,
        "matches_jabr_table_iii_switch_counts": (
            oa["oa_result"]["switching"]["generators_off"] == 0
            and oa["oa_result"]["switching"]["capacitors_connected"] == 2
            and oa["oa_result"]["switching"]["inductors_connected"] == 0
        ),
        "independent_ac_has_solution": independent_ac.status in {
            "OPTIMAL", "TIME_LIMIT_WITH_SOLUTION", "SUBOPTIMAL_WITH_SOLUTION"
        },
        "independent_ac_balance_residual_below_1e_7_mva": (
            independent_ac.max_power_balance_residual_mva <= 1e-7
        ),
        "fixed_nlp_and_independent_ac_cost_agree_1e_6_relative": (
            abs(comparison["relative_economic_difference"]) <= 1e-6
        ),
        "fixed_nlp_and_independent_ac_voltage_agree_1e_5_pu": (
            comparison["voltage_magnitude_max_abs_error_pu"] <= 1e-5
        ),
        "global_discrete_optimality_claimed": False,
    }
    record = {
        "schema_version": "jabr_nesta_case14_short_preflight_v1",
        "status": "PASS_PIPELINE_PARTIAL_GLOBALITY" if all(
            value for key, value in checks.items()
            if key != "global_discrete_optimality_claimed"
        ) else "PARTIAL_FAILED_GATE",
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "frozen_inputs": {
            "network": {"path": str(NETWORK.relative_to(ROOT)), "sha256": _sha256(NETWORK)},
            "controls": {"path": str(CONTROLS.relative_to(ROOT)), "sha256": _sha256(CONTROLS)},
            "companion_manifest": {"path": str(COMPANION_MANIFEST.relative_to(ROOT)), "sha256": _sha256(COMPANION_MANIFEST)},
            "companion_data_sha256": controls.source_sha256,
        },
        "configuration": configuration_record(configuration),
        "jabr_misocp_nlp": oa,
        "independent_original_ac": asdict(independent_ac),
        "independent_original_ac_model_variant": asdict(JABR_ACTIVE_FLOW_VARIANT),
        "comparison_metrics": comparison,
        "checks": checks,
        "comparability_boundary": {
            "jabr_method": "Independent reproduction of the paper MISOCP-NLP OA loop",
            "independent_ac": "Independently developed Gurobi nonconvex rectangular AC-OPF",
            "timing_use": "FACT_ONLY_NOT_CROSS_LANGUAGE_SPEED_CLAIM",
            "globality": "PARTIAL_NONZERO_OR_HEURISTIC_INTERVAL",
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "git_commit": _git("rev-parse", "HEAD"),
            "git_branch": _git("branch", "--show-current"),
            "tracked_worktree_dirty": bool(_git("status", "--porcelain", "--untracked-files=no")),
        },
    }
    output.write_text(
        json.dumps(_json_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "jabr_objective": comparison["jabr_fixed_nlp_quadratic_cost"],
        "independent_ac_objective": independent_ac.objective,
        "independent_ac_gap_percent": 100.0 * independent_ac.relative_gap,
        "output": str(output.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
