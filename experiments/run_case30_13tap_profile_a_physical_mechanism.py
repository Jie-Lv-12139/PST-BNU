#!/usr/bin/env python3
from __future__ import annotations

import dataclasses
import hashlib
import json
import math
from pathlib import Path

from pst_decomp.matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_network import branch_admittance, cycle_branch_indices
from pst_decomp.matpower_physical_interpretation import (
    build_fixed_tap_physical_snapshot,
    compare_fixed_tap_physical_snapshots,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_physical_mechanism_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results/experiments/case30_13tap_profile_a_physical_mechanism_v1.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = REGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_EXECUTION":
        raise ValueError("case30 physical-mechanism registration is not frozen")
    for item in registration["frozen_inputs"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case30 physical-mechanism input drifted: {path}")
    expected_runner = registration["runner"]["sha256"]
    if _sha256(Path(__file__)) != expected_runner:
        raise ValueError("case30 physical-mechanism runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _branch_complex_flows(study, result: MatpowerACOPFResult):
    network = study.network
    positions = {
        bus.bus_id: index for index, bus in enumerate(network.buses)
    }
    voltages = tuple(
        magnitude
        * complex(
            math.cos(math.radians(angle_deg)),
            math.sin(math.radians(angle_deg)),
        )
        for magnitude, angle_deg in zip(result.vm, result.va_deg)
    )
    rows = []
    for index, branch in enumerate(network.branches):
        if branch.status <= 0:
            rows.append((0.0j, 0.0j))
            continue
        from_voltage = voltages[positions[branch.from_bus]]
        to_voltage = voltages[positions[branch.to_bus]]
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(index, result.tap_vector),
        )
        from_current = (
            admittance.yff * from_voltage + admittance.yft * to_voltage
        )
        to_current = (
            admittance.ytf * from_voltage + admittance.ytt * to_voltage
        )
        rows.append((
            network.base_mva * from_voltage * from_current.conjugate(),
            network.base_mva * to_voltage * to_current.conjugate(),
        ))
    return tuple(rows)


def _generator_redispatch(network, baseline, selected):
    generator_count = len(network.generators)
    costs = network.generator_costs[:generator_count]
    rows = []
    for index, (generator, cost, base_pg, selected_pg) in enumerate(zip(
        network.generators,
        costs,
        baseline.pg_mw,
        selected.pg_mw,
    )):
        change = float(selected_pg) - float(base_pg)
        rows.append({
            "generator_index": index,
            "bus_id": generator.bus_id,
            "baseline_pg_mw": float(base_pg),
            "selected_pg_mw": float(selected_pg),
            "change_mw": change,
            "pmin_mw": generator.pmin_mw,
            "pmax_mw": generator.pmax_mw,
            "cost_model": cost.model,
            "cost_coefficients": list(cost.coefficients),
        })
    return tuple(sorted(rows, key=lambda row: -abs(row["change_mw"])))


def _branch_redispatch(study, baseline, selected):
    network = study.network
    baseline_flows = _branch_complex_flows(study, baseline)
    selected_flows = _branch_complex_flows(study, selected)
    pst_indices = frozenset(
        device.branch_index for device in study.pst_devices
    )
    rows = []
    for index, (branch, base_flow, selected_flow) in enumerate(zip(
        network.branches,
        baseline_flows,
        selected_flows,
    )):
        base_magnitude = max(abs(base_flow[0]), abs(base_flow[1]))
        selected_magnitude = max(abs(selected_flow[0]), abs(selected_flow[1]))
        rate = float(branch.rate_a_mva)
        rows.append({
            "branch_index": index,
            "from_bus": branch.from_bus,
            "to_bus": branch.to_bus,
            "is_pst_branch": index in pst_indices,
            "rate_a_mva": rate,
            "baseline_max_mva": float(base_magnitude),
            "selected_max_mva": float(selected_magnitude),
            "max_mva_change": float(selected_magnitude - base_magnitude),
            "baseline_from_p_mw": float(base_flow[0].real),
            "selected_from_p_mw": float(selected_flow[0].real),
            "from_p_change_mw": float(
                selected_flow[0].real - base_flow[0].real
            ),
            "baseline_loading_ratio": (
                None if rate <= 0.0 else float(base_magnitude / rate)
            ),
            "selected_loading_ratio": (
                None if rate <= 0.0 else float(selected_magnitude / rate)
            ),
        })
    return tuple(sorted(
        rows,
        key=lambda row: -max(
            abs(row["max_mva_change"]),
            abs(row["from_p_change_mw"]),
        ),
    ))


def _physical_result_ok(result, tolerance):
    return (
        bool(result.pg_mw)
        and math.isfinite(result.objective)
        and result.max_power_balance_residual_mva <= tolerance
        and result.max_limit_violation <= tolerance
    )


def _render(record):
    comparison = record["comparison"]
    lines = [
        "# Case30 Profile-A Fixed-Tap Physical Mechanism",
        "",
        f"Status: `{record['status']}`",
        "",
        "| Metric | Zero tap | Selected `(4,0)` | Change |",
        "| --- | ---: | ---: | ---: |",
        (
            f"| AC-feasible objective | {record['baseline']['objective']:.6f} | "
            f"{record['selected']['objective']:.6f} | "
            f"{comparison['objective_change']:.6f} |"
        ),
        (
            f"| Active loss (MW) | "
            f"{record['baseline']['branch_active_loss_mw']:.6f} | "
            f"{record['selected']['branch_active_loss_mw']:.6f} | "
            f"{comparison['branch_active_loss_change_mw']:.6f} |"
        ),
        (
            f"| Maximum loading | "
            f"{100.0 * record['baseline']['maximum_loading_ratio']:.3f}% | "
            f"{100.0 * record['selected']['maximum_loading_ratio']:.3f}% | "
            f"{100.0 * comparison['maximum_loading_change']:.3f} pp |"
        ),
        (
            f"| Minimum voltage (p.u.) | "
            f"{record['baseline']['minimum_voltage_pu']:.6f} | "
            f"{record['selected']['minimum_voltage_pu']:.6f} | "
            f"{record['selected']['minimum_voltage_pu'] - record['baseline']['minimum_voltage_pu']:.6f} |"
        ),
        "",
        "The objective benefit remains certified by the independent post-M",
        "objective-ceiling artifact. This record explains the AC-feasible",
        "flow and dispatch mechanism only; it does not search taps or create",
        "a new lower bound, master cut, or optimality claim.",
        "",
        "## Largest Generator Redispatch",
        "",
        "| Gen | Bus | Zero MW | Selected MW | Change MW |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in record["generator_redispatch"][:8]:
        lines.append(
            f"| {row['generator_index']} | {row['bus_id']} | "
            f"{row['baseline_pg_mw']:.3f} | {row['selected_pg_mw']:.3f} | "
            f"{row['change_mw']:.3f} |"
        )
    lines.extend((
        "",
        "## Largest Branch-Flow Changes",
        "",
        "| Branch | Buses | PST | Zero MVA | Selected MVA | Change MVA | From-P change MW |",
        "| ---: | --- | :---: | ---: | ---: | ---: | ---: |",
    ))
    for row in record["branch_redispatch"][:10]:
        lines.append(
            f"| {row['branch_index']} | {row['from_bus']}-{row['to_bus']} | "
            f"{'yes' if row['is_pst_branch'] else 'no'} | "
            f"{row['baseline_max_mva']:.3f} | "
            f"{row['selected_max_mva']:.3f} | "
            f"{row['max_mva_change']:.3f} | "
            f"{row['from_p_change_mw']:.3f} |"
        )
    lines.extend((
        "",
        f"Preregistration SHA-256: `{record['preregistration_sha256']}`",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            "refusing to overwrite case30 physical-mechanism result"
        )
    registration, registration_sha = _load_registration()
    physical = build_preregistered_physical_bundle(
        ROOT / registration["physical_protocol"]["path"]
    )
    scenario_index = int(registration["scenario"]["source_index"])
    scenario = physical.scenarios.scenarios[scenario_index]
    if scenario.name != registration["scenario"]["name"]:
        raise ValueError("case30 physical-mechanism scenario name drifted")
    if scenario.factor_sha256 != registration["scenario"]["factor_sha256"]:
        raise ValueError("case30 physical-mechanism factor drifted")
    study = scenario.study
    if tuple(device.branch_index for device in study.pst_devices) != tuple(
        registration["pst"]["branch_indices"]
    ):
        raise ValueError("case30 physical-mechanism PST placement drifted")
    baseline_tap = tuple(registration["pst"]["baseline_tap"])
    selected_tap = tuple(registration["pst"]["selected_tap"])
    solver = registration["solver"]
    options = MatpowerACOPFSolveOptions(
        feasibility_focus=True,
        threads=int(solver["threads"]),
    )
    baseline_result = solve_fixed_tap_acopf(
        study,
        baseline_tap,
        time_limit_seconds=float(solver["time_limit_seconds_per_tap"]),
        relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
        solve_options=options,
    )
    selected_result = solve_fixed_tap_acopf(
        study,
        selected_tap,
        time_limit_seconds=float(solver["time_limit_seconds_per_tap"]),
        relative_gap_tolerance=float(solver["relative_gap_tolerance"]),
        solve_options=options,
    )
    baseline = build_fixed_tap_physical_snapshot(study, baseline_result)
    selected = build_fixed_tap_physical_snapshot(study, selected_result)
    comparison = compare_fixed_tap_physical_snapshots(baseline, selected)
    generator_rows = _generator_redispatch(
        study.network,
        baseline_result,
        selected_result,
    )
    branch_rows = _branch_redispatch(
        study,
        baseline_result,
        selected_result,
    )
    tolerance = float(registration["gates"]["physical_tolerance"])
    material_generation = max(
        (abs(row["change_mw"]) for row in generator_rows),
        default=0.0,
    )
    material_branch = max(
        (
            max(abs(row["max_mva_change"]), abs(row["from_p_change_mw"]))
            for row in branch_rows
        ),
        default=0.0,
    )
    checks = {
        "case_and_scenario_identity": (
            study.network.name == registration["case"]["name"]
            and scenario.factor_sha256
            == registration["scenario"]["factor_sha256"]
        ),
        "two_registered_taps_only": (
            baseline_result.tap_vector == baseline_tap
            and selected_result.tap_vector == selected_tap
        ),
        "both_original_ac_physical": (
            _physical_result_ok(baseline_result, tolerance)
            and _physical_result_ok(selected_result, tolerance)
        ),
        "registered_gap_achieved": (
            math.isfinite(baseline_result.relative_gap)
            and math.isfinite(selected_result.relative_gap)
            and baseline_result.relative_gap
            <= float(solver["relative_gap_tolerance"]) + 1e-12
            and selected_result.relative_gap
            <= float(solver["relative_gap_tolerance"]) + 1e-12
        ),
        "selected_far_zero_cost_tap": (
            max(abs(value) for value in selected_tap) >= 4
            and study.tap_cost(selected_tap) == 0.0
        ),
        "both_psts_on_cycles": all(
            device.branch_index
            in frozenset(cycle_branch_indices(study.network))
            for device in study.pst_devices
        ),
        "generation_loss_identity": (
            abs(
                baseline.generation_minus_load_mw
                - baseline.branch_active_loss_mw
            )
            <= tolerance
            and abs(
                selected.generation_minus_load_mw
                - selected.branch_active_loss_mw
            )
            <= tolerance
        ),
        "selected_objective_below_zero_feasible_point": (
            selected.objective < baseline.objective
        ),
        "material_generator_redispatch": (
            material_generation
            >= float(registration["gates"]["minimum_generator_change_mw"])
        ),
        "material_branch_flow_change": (
            material_branch
            >= float(registration["gates"]["minimum_branch_flow_change_mva"])
        ),
        "selected_limits_remain_feasible": (
            selected.maximum_loading_ratio <= 1.0 + tolerance
        ),
    }
    status = (
        "PASS_CASE30_PROFILE_A_PHYSICAL_MECHANISM"
        if all(checks.values())
        else "PARTIAL_CASE30_PROFILE_A_PHYSICAL_MECHANISM"
    )
    record = {
        "schema_version": "case30_13tap_profile_a_physical_mechanism_v1",
        "status": status,
        "claim_scope": (
            "POST_M_FIXED_TAP_ORIGINAL_AC_PHYSICAL_INTERPRETATION_ONLY"
        ),
        "preregistration_path": str(REGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "scenario": registration["scenario"],
        "pst": registration["pst"],
        "information_firewall": registration["information_firewall"],
        "solver": solver,
        "baseline_solver": {
            "status": baseline_result.status,
            "objective": baseline_result.objective,
            "lower_bound": baseline_result.lower_bound,
            "relative_gap": baseline_result.relative_gap,
            "runtime_seconds": baseline_result.runtime_seconds,
        },
        "selected_solver": {
            "status": selected_result.status,
            "objective": selected_result.objective,
            "lower_bound": selected_result.lower_bound,
            "relative_gap": selected_result.relative_gap,
            "runtime_seconds": selected_result.runtime_seconds,
        },
        "baseline": dataclasses.asdict(baseline),
        "selected": dataclasses.asdict(selected),
        "comparison": dataclasses.asdict(comparison),
        "generator_redispatch": list(generator_rows),
        "branch_redispatch": list(branch_rows),
        "mechanism_summary": {
            "maximum_generator_change_mw": material_generation,
            "maximum_branch_flow_change_mva": material_branch,
            "objective_benefit_authority": (
                registration["objective_benefit_authority"]
            ),
            "interpretation_only": True,
        },
        "checks": checks,
        "project_complete": False,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT.with_suffix(".md").write_text(_render(record), encoding="utf-8")
    print(json.dumps({
        "status": status,
        "baseline_objective": baseline.objective,
        "selected_objective": selected.objective,
        "active_loss_change_mw": comparison.branch_active_loss_change_mw,
        "maximum_loading_change": comparison.maximum_loading_change,
        "maximum_generator_change_mw": material_generation,
        "maximum_branch_flow_change_mva": material_branch,
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2, sort_keys=True))
    return 0 if all(checks.values()) else 2


if __name__ == "__main__":
    raise SystemExit(main())
