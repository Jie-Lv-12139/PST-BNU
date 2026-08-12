#!/usr/bin/env python3
"""Build a paper-usable Table-V-style public NESTA IEEE-14 comparison."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from pathlib import Path

from pst_decomp.jabr_public_case import (
    JabrDiscreteConfiguration,
    apply_jabr_configuration,
    build_zero_pst_study,
    load_jabr_case14_inputs,
)
from pst_decomp.literature_comparison import (
    independent_ac_comparison,
    lifted_branch_flows,
)
from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_node


ROOT = Path(__file__).resolve().parents[1]
JABR = ROOT / "results/experiments/jabr_nesta_case14_short_preflight_v1.json"
METHOD = ROOT / "results/experiments/jabr_nesta_case14_method_m_joint_root_v2.json"
AUDIT = ROOT / "docs/reviews/2026-08-13-jabr-public-nesta-case14-model-audit.md"
OUTPUT = ROOT / "results/experiments/jabr_nesta_case14_table_v_style_v1.json"
NETWORK = ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m"
CONTROLS = ROOT / "data/jabr/2024/case14_discrete_controls.json"
COMPANION_MANIFEST = ROOT / "data/jabr/2024/manifest.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _render(record: dict, digest: str) -> str:
    rows = record["paper_ready_rows"]
    lines = [
        "# Table-V-Style Public NESTA IEEE-14 Comparison",
        "",
        f"Status: **{record['status']}**",
        "",
        "| Method | I/visits | GO | CC | LC | AC objective | LB | gap (%) | AC residual (MVA) | wall (s) | certificate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        display = dict(row)
        display["lower_bound"] = (
            "NA" if row["lower_bound"] is None else f"{row['lower_bound']:.9f}"
        )
        display["gap_percent"] = (
            "NA" if row["gap_percent"] is None else f"{row['gap_percent']:.6f}"
        )
        lines.append(
            "| {method} | {iterations_or_visits} | {generators_off} | {capacitors_connected} | {inductors_connected} | {independent_ac_objective:.9f} | {lower_bound} | {gap_percent} | {ac_residual:.3e} | {wall_seconds:.6f} | {certificate_status} |".format(
                **display,
            )
        )
    lines.extend((
        "",
        "## Independent-AC consistency",
        "",
        "| Method | Vm max/RMSE (pu) | P max/RMSE (MW) | Q max/RMSE (Mvar) | relative economic difference |",
        "|---|---|---|---|---:|",
    ))
    for row in record["ac_consistency_rows"]:
        lines.append(
            f"| {row['method']} | {row['vm_max']:.3e} / {row['vm_rmse']:.3e} | "
            f"{row['p_max']:.3e} / {row['p_rmse']:.3e} | "
            f"{row['q_max']:.3e} / {row['q_rmse']:.3e} | "
            f"{row['relative_economic_difference']:.3e} |"
        )
    lines.extend((
        "",
        "## Conclusion",
        "",
        record["paper_ready_conclusion"],
        "",
        "Runtime is reported as fact only. Jabr uses IPOPT plus Gurobi 13.0.0;",
        "the method-M diagnostic uses CVXPY/Clarabel plus Gurobi 13.0.2.",
        "The method-M row is a no-PST portability diagnostic and remains PARTIAL.",
        "",
        f"JSON SHA-256: `{digest}`",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    markdown = OUTPUT.with_suffix(".md")
    if OUTPUT.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite final comparison")
    jabr = _read(JABR)
    method = _read(METHOD)
    if jabr["status"] != "PASS_PIPELINE_PARTIAL_GLOBALITY":
        raise ValueError("Jabr source evidence did not pass")
    if method["status"] != "PASS_DIAGNOSTIC_PARTIAL_CERTIFICATE":
        raise ValueError("method-M diagnostic did not pass")
    jabr_oa = jabr["jabr_misocp_nlp"]["oa_result"]
    jabr_ac = jabr["independent_original_ac"]
    jabr_switch = jabr_oa["switching"]
    m_result = method["result"]
    m_inc = m_result["incumbent"]
    m_ac = m_inc["original_ac"]
    m_config = m_inc["configuration"]
    method_registration = _read(ROOT / method["preregistration"]["path"])
    same_configuration = (
        tuple(jabr["configuration"]["generator_on"]) == tuple(m_config["generator_on"])
        and tuple(jabr["configuration"]["capacitor_mvar_at_1pu"]) == tuple(m_config["capacitor_mvar_at_1pu"])
        and tuple(jabr["configuration"]["inductor_mvar_at_1pu"]) == tuple(m_config["inductor_mvar_at_1pu"])
    )
    same_ac_objective = math.isclose(
        jabr_ac["objective"], m_ac["objective"], rel_tol=1e-12, abs_tol=1e-8
    )
    rows = [
        {
            "method": "Jabr 2025 MISOCP-NLP OA reproduction",
            "iterations_or_visits": jabr_oa["iterations"],
            "generators_off": jabr_switch["generators_off"],
            "capacitors_connected": jabr_switch["capacitors_connected"],
            "inductors_connected": jabr_switch["inductors_connected"],
            "independent_ac_objective": jabr_ac["objective"],
            "lower_bound": None,
            "gap_percent": None,
            "ac_residual": jabr_ac["max_power_balance_residual_mva"],
            "wall_seconds": jabr_oa["runtime_seconds_excluding_relaxation_audit"],
            "certificate_status": "PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE",
            "runtime_scope": "OA only; separate relaxation audit excluded",
        },
        {
            "method": "Factorized Kocuk method-M joint-root diagnostic",
            "iterations_or_visits": m_result["visited_configuration_count"],
            "generators_off": sum(1 for value in m_config["generator_on"] if not value),
            "capacitors_connected": sum(abs(value) > 1e-9 for value in m_config["capacitor_mvar_at_1pu"]),
            "inductors_connected": sum(abs(value) > 1e-9 for value in m_config["inductor_mvar_at_1pu"]),
            "independent_ac_objective": m_ac["objective"],
            "lower_bound": m_result["final_master_lower_bound"],
            "gap_percent": 100.0 * m_result["relative_gap"],
            "ac_residual": m_ac["max_power_balance_residual_mva"],
            "wall_seconds": (
                m_result["wall_seconds"] + m_result["joint_root"]["wall_seconds"]
            ),
            "certificate_status": m_result["master"]["integrated_kocuk_luo_status"],
            "runtime_scope": "joint root plus master/fixed Kocuk and AC calls; two separate validation roots excluded",
        },
    ]
    metrics = jabr["comparison_metrics"]
    network, controls = load_jabr_case14_inputs(
        NETWORK,
        CONTROLS,
        COMPANION_MANIFEST,
    )
    incumbent_configuration = JabrDiscreteConfiguration(
        generator_on=tuple(m_config["generator_on"]),
        capacitor_mvar_at_1pu=tuple(m_config["capacitor_mvar_at_1pu"]),
        inductor_mvar_at_1pu=tuple(m_config["inductor_mvar_at_1pu"]),
    )
    incumbent_study = build_zero_pst_study(
        apply_jabr_configuration(network, controls, incumbent_configuration)
    )
    incumbent_node = solve_matpower_kocuk_node(
        incumbent_study,
        (0,),
        build_matpower_root_bounds(incumbent_study),
        use_edge_minor_cuts=True,
        use_angle_envelopes=True,
        solver_name="CLARABEL",
        time_limit_seconds=5.0,
        thermal_limit_model="active_power",
    )
    independent_ac = MatpowerACOPFResult(**m_ac)
    relaxed_vm = tuple(math.sqrt(max(0.0, value)) for value in incumbent_node.v_sq)
    relaxed_flows = lifted_branch_flows(
        incumbent_study,
        (0,),
        incumbent_node.v_sq,
        incumbent_node.c_values,
        incumbent_node.s_values,
    )
    method_consistency = independent_ac_comparison(
        incumbent_study,
        relaxed_vm,
        relaxed_flows,
        independent_ac,
    )
    consistency = [
        {
            "method": "Jabr fixed NLP vs independent original AC",
            "vm_max": metrics["voltage_magnitude_max_abs_error_pu"],
            "vm_rmse": metrics["voltage_magnitude_rmse_pu"],
            "p_max": metrics["branch_active_flow_max_abs_error_mw"],
            "p_rmse": metrics["branch_active_flow_rmse_mw"],
            "q_max": metrics["branch_reactive_flow_max_abs_error_mvar"],
            "q_rmse": metrics["branch_reactive_flow_rmse_mvar"],
            "relative_economic_difference": metrics["relative_economic_difference"],
        },
        {
            "method": "Method-M fixed-config Kocuk SOCP vs independent original AC",
            "vm_max": method_consistency["voltage_magnitude_max_abs_error_pu"],
            "vm_rmse": method_consistency["voltage_magnitude_rmse_pu"],
            "p_max": method_consistency["branch_active_flow_max_abs_error_mw"],
            "p_rmse": method_consistency["branch_active_flow_rmse_mw"],
            "q_max": method_consistency["branch_reactive_flow_max_abs_error_mvar"],
            "q_rmse": method_consistency["branch_reactive_flow_rmse_mvar"],
            "relative_economic_difference": (
                incumbent_node.primal_objective_value - independent_ac.objective
            ) / max(abs(independent_ac.objective), 1.0),
            "definition": "fixed-selector Kocuk lifted state and flows compared with the independent original-AC recovery at the same configuration",
            "kocuk_node": {
                "certified_lower_bound": incumbent_node.lower_bound,
                "primal_relaxation_objective": incumbent_node.primal_objective_value,
                "maximum_angle_residual_rad": incumbent_node.max_angle_residual,
                "maximum_rank_residual": incumbent_node.max_rank_residual,
            },
        },
    ]
    conclusion = (
        "On the frozen public NESTA IEEE-14 discrete AC-OPF case, the independent "
        "Jabr MISOCP-NLP reproduction and the truth-isolated factorized Kocuk "
        "diagnostic select the same all-generators-on, two-capacitors-on, "
        "inductor-off configuration and reproduce the same independently verified "
        f"original-AC objective {jabr_ac['objective']:.9f}. Jabr reaches this "
        "configuration in two OA iterations and is clearly more efficient on its "
        "native model. The method-M portability extension provides a dual-audited "
        f"global joint-root lower bound {m_result['final_master_lower_bound']:.9f} "
        f"and a remaining {100.0 * m_result['relative_gap']:.6f}% interval, but its "
        "strict PST Luo/CGLP/parametric-OBBT certificate is not applicable and is "
        "therefore PARTIAL. The defensible result is independent agreement and "
        "certificate transparency, not a speed or economic advantage over Jabr."
    )
    checks = {
        "same_frozen_network_hash": (
            jabr["frozen_inputs"]["network"]["sha256"]
            == method_registration["frozen_inputs"]["network_sha256"]
        ),
        "same_returned_physical_configuration": same_configuration,
        "same_independent_ac_objective": same_ac_objective,
        "jabr_original_ac_verified": jabr_ac["max_power_balance_residual_mva"] <= 1e-7,
        "method_original_ac_verified": m_ac["max_power_balance_residual_mva"] <= 1e-7,
        "method_joint_root_certified": method["checks"]["joint_root_certified"],
        "method_strict_luo_complete": False,
    }
    record = {
        "schema_version": "jabr_nesta_case14_table_v_style_v1",
        "status": (
            "PASS_PUBLISHABLE_NARROW_COMPARISON_PARTIAL_CERTIFICATE"
            if all(value for key, value in checks.items() if key != "method_strict_luo_complete")
            else "PARTIAL_FAILED_GATE"
        ),
        "finalized_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source_artifacts": {
            "jabr": {"path": str(JABR.relative_to(ROOT)), "sha256": _sha(JABR)},
            "method_m": {"path": str(METHOD.relative_to(ROOT)), "sha256": _sha(METHOD)},
            "model_audit": {"path": str(AUDIT.relative_to(ROOT)), "sha256": _sha(AUDIT)},
        },
        "checks": checks,
        "reporting_boundary": {
            "table_v_style_not_verbatim_table_v_methods": True,
            "milp_comparator_included": False,
            "runtime_claim": "FACT_ONLY_NO_SPEED_CLAIM",
            "method_m_classification": "NON_PST_PORTABILITY_DIAGNOSTIC",
            "global_discrete_optimality": "PARTIAL_FOR_BOTH_METHODS",
        },
        "paper_ready_rows": rows,
        "ac_consistency_rows": consistency,
        "paper_ready_conclusion": conclusion,
        "partial_items": [
            {
                "item": "Jabr global optimality",
                "status": "PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE",
            },
            {
                "item": "Method-M strict Luo/Kocuk certificate",
                "status": m_result["master"]["integrated_kocuk_luo_status"],
            },
            {
                "item": "Cross-implementation speed comparison",
                "status": "PARTIAL_FACT_ONLY",
            },
        ],
    }
    OUTPUT.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha(OUTPUT)
    markdown.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "status": record["status"],
        "same_configuration": same_configuration,
        "same_ac_objective": same_ac_objective,
        "jabr_objective": jabr_ac["objective"],
        "method_lower_bound": m_result["final_master_lower_bound"],
        "method_gap_percent": 100.0 * m_result["relative_gap"],
        "output": str(OUTPUT.relative_to(ROOT)),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
