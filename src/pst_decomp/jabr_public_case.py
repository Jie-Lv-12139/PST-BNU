"""Jabr public discrete-control case mapping and independent AC audit helpers."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Sequence

from .matpower_acopf import (
    MatpowerACOPFResult,
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from .matpower_case import MatpowerCase, load_pglib_case
from .matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    PSTSelectorLayout,
    branch_admittance,
    cycle_branch_indices,
)


@dataclass(frozen=True)
class JabrDiscreteConfiguration:
    """Discrete generator/shunt decisions in physical, not one-hot, units."""

    generator_on: tuple[int, ...]
    capacitor_mvar_at_1pu: tuple[float, ...]
    inductor_mvar_at_1pu: tuple[float, ...]

    def __post_init__(self) -> None:
        if any(value not in (0, 1) for value in self.generator_on):
            raise ValueError("Jabr generator decisions must be binary")
        values = self.capacitor_mvar_at_1pu + self.inductor_mvar_at_1pu
        if any(not math.isfinite(float(value)) for value in values):
            raise ValueError("Jabr shunt levels must be finite")


@dataclass(frozen=True)
class JabrControlData:
    capacitor_bus_ids: tuple[int, ...]
    capacitor_domains_mvar: tuple[tuple[float, ...], ...]
    inductor_bus_ids: tuple[int, ...]
    inductor_domains_mvar: tuple[tuple[float, ...], ...]
    source_sha256: str


@dataclass(frozen=True)
class JabrSelectorStudy:
    """Minimal factorized-master study for non-PST Jabr binary controls."""

    selector_layout: PSTSelectorLayout

    @property
    def tap_vector_count(self) -> int:
        return self.selector_layout.cartesian_point_count

    def validate_tap_vector(self, tap_vector: Sequence[int]) -> tuple[int, ...]:
        values = tuple(int(value) for value in tap_vector)
        self.selector_layout.encode(values)
        return values


@dataclass(frozen=True)
class JabrACModelVariant:
    """Explicit thermal-limit semantics for cross-implementation comparison."""

    name: str
    thermal_limit_model: str
    independent_ac_role: str


JABR_ACTIVE_FLOW_VARIANT = JabrACModelVariant(
    name="JABR_EQ17_EQ18_ACTIVE_FLOW_LIMITS",
    thermal_limit_model="ABS_ACTIVE_POWER_BOTH_ENDS_LE_RATE_A",
    independent_ac_role="MODEL_MATCHED_ORIGINAL_AC",
)
MATPOWER_APPARENT_FLOW_VARIANT = JabrACModelVariant(
    name="MATPOWER_APPARENT_POWER_LIMITS",
    thermal_limit_model="APPARENT_POWER_BOTH_ENDS_LE_RATE_A",
    independent_ac_role="ROBUSTNESS_CHECK_STRONGER_THERMAL_SEMANTICS",
)


def build_jabr_selector_study(
    network: MatpowerCase,
    controls: JabrControlData,
) -> JabrSelectorStudy:
    """Build one two-state one-hot block per generator and shunt device."""
    blocks = (
        ((0, 1),) * len(network.generators)
        + tuple(tuple(range(len(domain))) for domain in controls.capacitor_domains_mvar)
        + tuple(tuple(range(len(domain))) for domain in controls.inductor_domains_mvar)
    )
    return JabrSelectorStudy(PSTSelectorLayout(blocks))


def configuration_from_selector_tap(
    tap_vector: Sequence[int],
    network: MatpowerCase,
    controls: JabrControlData,
) -> JabrDiscreteConfiguration:
    selector_study = build_jabr_selector_study(network, controls)
    values = selector_study.validate_tap_vector(tap_vector)
    generator_count = len(network.generators)
    capacitor_count = len(controls.capacitor_domains_mvar)
    generator_on = values[:generator_count]
    capacitor_indices = values[
        generator_count:generator_count + capacitor_count
    ]
    inductor_indices = values[generator_count + capacitor_count:]
    return JabrDiscreteConfiguration(
        generator_on=generator_on,
        capacitor_mvar_at_1pu=tuple(
            controls.capacitor_domains_mvar[index][state]
            for index, state in enumerate(capacitor_indices)
        ),
        inductor_mvar_at_1pu=tuple(
            controls.inductor_domains_mvar[index][state]
            for index, state in enumerate(inductor_indices)
        ),
    )


def selector_tap_from_configuration(
    configuration: JabrDiscreteConfiguration,
    controls: JabrControlData,
) -> tuple[int, ...]:
    return (
        configuration.generator_on
        + tuple(
            _domain_index(value, domain)
            for value, domain in zip(
                configuration.capacitor_mvar_at_1pu,
                controls.capacitor_domains_mvar,
            )
        )
        + tuple(
            _domain_index(value, domain)
            for value, domain in zip(
                configuration.inductor_mvar_at_1pu,
                controls.inductor_domains_mvar,
            )
        )
    )


def load_jabr_inputs(
    network_path: str | Path,
    control_path: str | Path,
    companion_manifest_path: str | Path,
    *,
    case_key: str,
    companion_name: str | None = None,
) -> tuple[MatpowerCase, JabrControlData]:
    """Load frozen NESTA/Jabr inputs and cross-check their physical mapping."""
    network = load_pglib_case(network_path)
    control_file = Path(control_path)
    manifest_file = Path(companion_manifest_path)
    controls_raw = json.loads(control_file.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    case_controls = controls_raw[case_key]
    companion_name = companion_name or f"{case_key}_lc"
    companion = manifest["files"][companion_name]
    companion_file = manifest_file.parent / companion_name
    companion_digest = hashlib.sha256(companion_file.read_bytes()).hexdigest()
    if companion_digest != companion["sha256"]:
        raise ValueError("Jabr companion SHA-256 mismatch")

    capacitor_buses = tuple(int(row["bus"]) for row in case_controls["capacitors"])
    capacitor_domains = tuple(
        (0.0,) + tuple(float(value) for value in row["levels"])
        for row in case_controls["capacitors"]
    )
    inductor_buses = tuple(int(row["bus"]) for row in case_controls["inductors"])
    inductor_domains = tuple(
        tuple(float(value) for value in row["levels"]) + (0.0,)
        for row in case_controls["inductors"]
    )
    parsed_capacitors, parsed_inductors = _parse_jabr_companion_rows(
        companion_file.read_text(encoding="utf-8")
    )
    manifest_capacitors = tuple(
        (
            int(row["bus"]),
            float(row["min_mvar_at_1pu"]),
            float(row["max_mvar_at_1pu"]),
        )
        for row in companion.get("capacitor_banks", ())
    )
    manifest_inductors = tuple(
        (
            int(row["bus"]),
            float(row["min_mvar_at_1pu"]),
            float(row["max_mvar_at_1pu"]),
        )
        for row in companion.get("inductor_banks", ())
    )
    if manifest_capacitors and manifest_capacitors != parsed_capacitors:
        raise ValueError("capacitor companion rows disagree with the manifest")
    if manifest_inductors and manifest_inductors != parsed_inductors:
        raise ValueError("inductor companion rows disagree with the manifest")
    companion_capacitors = manifest_capacitors or parsed_capacitors
    companion_inductors = manifest_inductors or parsed_inductors
    if tuple(
        (bus, min(domain), max(domain))
        for bus, domain in zip(capacitor_buses, capacitor_domains)
    ) != companion_capacitors:
        raise ValueError("capacitor control JSON disagrees with the companion manifest")
    if tuple(
        (bus, min(domain), max(domain))
        for bus, domain in zip(inductor_buses, inductor_domains)
    ) != companion_inductors:
        raise ValueError("inductor control JSON disagrees with the companion manifest")
    known_buses = frozenset(bus.bus_id for bus in network.buses)
    if any(bus not in known_buses for bus in capacitor_buses + inductor_buses):
        raise ValueError("Jabr shunt data reference an unknown network bus")
    return network, JabrControlData(
        capacitor_bus_ids=capacitor_buses,
        capacitor_domains_mvar=capacitor_domains,
        inductor_bus_ids=inductor_buses,
        inductor_domains_mvar=inductor_domains,
        source_sha256=companion_digest,
    )


def load_jabr_case14_inputs(
    network_path: str | Path,
    control_path: str | Path,
    companion_manifest_path: str | Path,
    *,
    case_key: str = "nesta_case14_ieee",
) -> tuple[MatpowerCase, JabrControlData]:
    """Backward-compatible IEEE-14 wrapper around the generic frozen loader."""
    return load_jabr_inputs(
        network_path,
        control_path,
        companion_manifest_path,
        case_key=case_key,
    )


def configuration_from_oa_record(
    oa_record: dict,
    network: MatpowerCase,
    controls: JabrControlData,
    *,
    tolerance: float = 1e-6,
) -> JabrDiscreteConfiguration:
    switching = oa_record["oa_result"]["switching"]
    alpha = tuple(float(value) for value in switching["alpha"])
    if len(alpha) != len(network.generators):
        raise ValueError("OA generator decision width does not match the network")
    if any(abs(value - round(value)) > tolerance for value in alpha):
        raise ValueError("OA generator decisions are not integral")
    capacitors = tuple(float(value) for value in switching["capacitor_levels"])
    inductors = tuple(float(value) for value in switching["inductor_levels"])
    if len(capacitors) != len(controls.capacitor_domains_mvar):
        raise ValueError("OA capacitor decision width does not match the companion")
    if len(inductors) != len(controls.inductor_domains_mvar):
        raise ValueError("OA inductor decision width does not match the companion")
    _require_domain_membership(capacitors, controls.capacitor_domains_mvar, tolerance)
    _require_domain_membership(inductors, controls.inductor_domains_mvar, tolerance)
    return JabrDiscreteConfiguration(
        generator_on=tuple(int(round(value)) for value in alpha),
        capacitor_mvar_at_1pu=capacitors,
        inductor_mvar_at_1pu=inductors,
    )


def apply_jabr_configuration(
    network: MatpowerCase,
    controls: JabrControlData,
    configuration: JabrDiscreteConfiguration,
    *,
    pmin_fraction: float = 0.2,
) -> MatpowerCase:
    """Create the fixed-discrete original-AC case used for independent audit."""
    if len(configuration.generator_on) != len(network.generators):
        raise ValueError("generator configuration width does not match the network")
    if len(configuration.capacitor_mvar_at_1pu) != len(controls.capacitor_bus_ids):
        raise ValueError("capacitor configuration width does not match the companion")
    if len(configuration.inductor_mvar_at_1pu) != len(controls.inductor_bus_ids):
        raise ValueError("inductor configuration width does not match the companion")
    if not math.isfinite(pmin_fraction) or not 0.0 <= pmin_fraction <= 1.0:
        raise ValueError("Pmin fraction must lie in [0, 1]")
    _require_domain_membership(
        configuration.capacitor_mvar_at_1pu,
        controls.capacitor_domains_mvar,
        1e-9,
    )
    _require_domain_membership(
        configuration.inductor_mvar_at_1pu,
        controls.inductor_domains_mvar,
        1e-9,
    )

    additions = {bus.bus_id: 0.0 for bus in network.buses}
    for bus_id, level in zip(
        controls.capacitor_bus_ids,
        configuration.capacitor_mvar_at_1pu,
    ):
        additions[bus_id] += level
    for bus_id, level in zip(
        controls.inductor_bus_ids,
        configuration.inductor_mvar_at_1pu,
    ):
        additions[bus_id] += level
    buses = tuple(
        replace(
            bus,
            bs_mvar_at_1pu=bus.bs_mvar_at_1pu + additions[bus.bus_id],
        )
        for bus in network.buses
    )
    generators = ()
    for generator, on in zip(network.generators, configuration.generator_on):
        if on:
            pmin = pmin_fraction * generator.pmax_mw
            generators += (replace(
                generator,
                status=1,
                pmin_mw=pmin,
                pg_mw=min(generator.pmax_mw, max(pmin, generator.pg_mw)),
                qg_mvar=min(
                    generator.qmax_mvar,
                    max(generator.qmin_mvar, generator.qg_mvar),
                ),
            ),)
        else:
            generators += (replace(
                generator,
                status=0,
                pmin_mw=0.0,
                pg_mw=0.0,
                qg_mvar=0.0,
            ),)
    return replace(
        network,
        name=f"{network.name}_jabr_fixed",
        buses=buses,
        generators=generators,
    )


def build_zero_pst_study(network: MatpowerCase) -> MatpowerPSTCase:
    """Wrap a no-PST network for reuse of the independently developed AC solver."""
    cycle_branches = cycle_branch_indices(network)
    if not cycle_branches:
        raise ValueError("independent AC audit requires a meshed network")
    return MatpowerPSTCase(
        network,
        (PSTDevice(cycle_branches[0], (0,), 1.0),),
    )


def solve_jabr_configuration_original_ac(
    network: MatpowerCase,
    controls: JabrControlData,
    configuration: JabrDiscreteConfiguration,
    *,
    time_limit_seconds: float,
    relative_gap_tolerance: float = 1e-8,
    threads: int = 1,
    warm_start_state: dict | None = None,
    model_variant: JabrACModelVariant = JABR_ACTIVE_FLOW_VARIANT,
) -> tuple[MatpowerPSTCase, MatpowerACOPFResult]:
    fixed = apply_jabr_configuration(network, controls, configuration)
    study = build_zero_pst_study(fixed)
    warm_start = None
    if warm_start_state is not None:
        raw_angles = tuple(
            float(value) for value in warm_start_state["voltage_angle_deg"]
        )
        reference_position = tuple(
            bus.bus_id for bus in fixed.buses
        ).index(fixed.reference_bus_id)
        reference_angle = raw_angles[reference_position]
        warm_start = MatpowerACOPFWarmStart(
            pg_mw=tuple(float(value) for value in warm_start_state["generator_active_power_mw"]),
            qg_mvar=tuple(float(value) for value in warm_start_state["generator_reactive_power_mvar"]),
            vm=tuple(float(value) for value in warm_start_state["voltage_magnitude_pu"]),
            va_deg=tuple(value - reference_angle for value in raw_angles),
        )
    if model_variant == JABR_ACTIVE_FLOW_VARIANT:
        result = solve_fixed_tap_acopf(
            study,
            (0,),
            time_limit_seconds=time_limit_seconds,
            relative_gap_tolerance=relative_gap_tolerance,
            solve_options=MatpowerACOPFSolveOptions(
                threads=threads,
                thermal_limit_model="active_power",
            ),
            warm_start=warm_start,
        )
    elif model_variant == MATPOWER_APPARENT_FLOW_VARIANT:
        result = solve_fixed_tap_acopf(
            study,
            (0,),
            time_limit_seconds=time_limit_seconds,
            relative_gap_tolerance=relative_gap_tolerance,
            solve_options=MatpowerACOPFSolveOptions(threads=threads),
            warm_start=warm_start,
        )
    else:
        raise ValueError(f"unknown Jabr AC model variant: {model_variant}")
    return study, result


def audit_oa_state_against_original_ac(
    study: MatpowerPSTCase,
    oa_record: dict,
    independent_ac: MatpowerACOPFResult,
) -> dict:
    state = oa_record["oa_result"]["fixed_nlp_state"]
    predicted_vm = tuple(float(value) for value in state["voltage_magnitude_pu"])
    predicted_va = tuple(float(value) for value in state["voltage_angle_deg"])
    predicted_flows = _phasor_branch_flows(
        study,
        (0,),
        predicted_vm,
        predicted_va,
    )
    comparison = _independent_ac_comparison(
        study,
        predicted_vm,
        predicted_flows,
        independent_ac,
    )
    jabr_cost = float(oa_record["oa_result"]["diagnostics"]["quadratic_cost"])
    comparison["jabr_fixed_nlp_quadratic_cost"] = jabr_cost
    comparison["relative_economic_difference"] = (
        (jabr_cost - independent_ac.objective)
        / max(abs(independent_ac.objective), 1.0)
    )
    comparison["predicted_flow_definition"] = (
        "complex branch flows reconstructed from the Jabr fixed-NLP voltage phasors"
    )
    return comparison


def audit_relaxation_state_against_original_ac(
    study: MatpowerPSTCase,
    predicted_voltage_magnitudes: Sequence[float],
    predicted_branch_flows_mw_mvar: Sequence[Sequence[float]],
    independent_ac: MatpowerACOPFResult,
) -> dict:
    """Compare a recorded lifted relaxation state with the same fixed AC case."""
    if len(predicted_branch_flows_mw_mvar) != len(study.network.branches):
        raise ValueError("predicted branch-flow count does not match the network")
    if any(len(row) != 4 for row in predicted_branch_flows_mw_mvar):
        raise ValueError("predicted branch flow must contain from/to P/Q")
    flows = tuple(
        (
            complex(float(row[0]), float(row[1])),
            complex(float(row[2]), float(row[3])),
        )
        for row in predicted_branch_flows_mw_mvar
    )
    comparison = _independent_ac_comparison(
        study,
        predicted_voltage_magnitudes,
        flows,
        independent_ac,
    )
    comparison["predicted_flow_definition"] = (
        "lifted MISOCP branch expressions (from-P, from-Q, to-P, to-Q)"
    )
    return comparison


def audit_miqcp_state_against_original_ac(
    study: MatpowerPSTCase,
    predicted_voltage_magnitudes: Sequence[float],
    predicted_branch_flows_mw_mvar: Sequence[Sequence[float]],
    independent_ac: MatpowerACOPFResult,
) -> dict:
    """Compare an exact MIQCP incumbent state with a fresh fixed-control AC solve."""
    if len(predicted_branch_flows_mw_mvar) != len(study.network.branches):
        raise ValueError("predicted branch-flow count does not match the network")
    if any(len(row) != 4 for row in predicted_branch_flows_mw_mvar):
        raise ValueError("predicted branch flow must contain from/to P/Q")
    flows = tuple(
        (
            complex(float(row[0]), float(row[1])),
            complex(float(row[2]), float(row[3])),
        )
        for row in predicted_branch_flows_mw_mvar
    )
    comparison = _independent_ac_comparison(
        study,
        predicted_voltage_magnitudes,
        flows,
        independent_ac,
    )
    comparison["predicted_flow_definition"] = (
        "exact rectangular AC-MIQCP branch expressions (from-P, from-Q, to-P, to-Q)"
    )
    return comparison


def configuration_record(configuration: JabrDiscreteConfiguration) -> dict:
    return asdict(configuration)


def _parse_jabr_companion_rows(
    source: str,
) -> tuple[
    tuple[tuple[int, float, float], ...],
    tuple[tuple[int, float, float], ...],
]:
    """Parse author-supplied min/max rows without interpreting prose counts."""
    rows = []
    for line in source.splitlines():
        fields = line.split()
        if len(fields) != 3:
            continue
        try:
            bus = int(fields[0])
            lower = float(fields[1])
            upper = float(fields[2])
        except ValueError:
            continue
        if bus <= 0 or lower > upper:
            raise ValueError("invalid Jabr companion shunt row")
        rows.append((bus, lower, upper))
    if len({bus for bus, _lower, _upper in rows}) != len(rows):
        raise ValueError("Jabr companion repeats a shunt bus")
    capacitors = tuple(
        row for row in rows
        if abs(row[1]) <= 1e-12 and row[2] > 0.0
    )
    inductors = tuple(
        row for row in rows
        if row[1] < 0.0 and abs(row[2]) <= 1e-12
    )
    if len(capacitors) + len(inductors) != len(rows):
        raise ValueError("Jabr companion row is neither capacitor nor inductor")
    return capacitors, inductors


def _require_domain_membership(
    values: Sequence[float],
    domains: Sequence[Sequence[float]],
    tolerance: float,
) -> None:
    if len(values) != len(domains):
        raise ValueError("discrete value/domain widths disagree")
    for value, domain in zip(values, domains):
        if not any(abs(float(value) - float(candidate)) <= tolerance for candidate in domain):
            raise ValueError(f"discrete shunt level {value} is outside {tuple(domain)}")


def _domain_index(value: float, domain: Sequence[float]) -> int:
    matches = tuple(
        index
        for index, candidate in enumerate(domain)
        if abs(float(value) - float(candidate)) <= 1e-9
    )
    if len(matches) != 1:
        raise ValueError(f"discrete shunt level {value} is ambiguous or outside {tuple(domain)}")
    return matches[0]


def _phasor_branch_flows(
    study: MatpowerPSTCase,
    tap_vector: Sequence[int],
    vm: Sequence[float],
    va_deg: Sequence[float],
) -> tuple[tuple[complex, complex], ...]:
    taps = study.validate_tap_vector(tap_vector)
    case = study.network
    if len(vm) != len(case.buses) or len(va_deg) != len(case.buses):
        raise ValueError("voltage vectors do not match the network")
    positions = {bus.bus_id: index for index, bus in enumerate(case.buses)}
    voltage = tuple(
        float(magnitude) * complex(
            math.cos(math.radians(float(angle))),
            math.sin(math.radians(float(angle))),
        )
        for magnitude, angle in zip(vm, va_deg)
    )
    rows = []
    for branch_index, branch in enumerate(case.branches):
        if branch.status <= 0:
            rows.append((0.0j, 0.0j))
            continue
        vi = voltage[positions[branch.from_bus]]
        vj = voltage[positions[branch.to_bus]]
        admittance = branch_admittance(
            branch,
            shift_deg=study.branch_shift_deg(branch_index, taps),
        )
        current_from = admittance.yff * vi + admittance.yft * vj
        current_to = admittance.ytf * vi + admittance.ytt * vj
        rows.append((
            case.base_mva * vi * current_from.conjugate(),
            case.base_mva * vj * current_to.conjugate(),
        ))
    return tuple(rows)


def _independent_ac_comparison(
    study: MatpowerPSTCase,
    predicted_voltage_magnitudes: Sequence[float],
    predicted_branch_flows: Sequence[Sequence[complex]],
    independent_ac: MatpowerACOPFResult,
) -> dict:
    reference_flows = _phasor_branch_flows(
        study,
        independent_ac.tap_vector,
        independent_ac.vm,
        independent_ac.va_deg,
    )
    predicted_p = tuple(flow.real for pair in predicted_branch_flows for flow in pair)
    predicted_q = tuple(flow.imag for pair in predicted_branch_flows for flow in pair)
    reference_p = tuple(flow.real for pair in reference_flows for flow in pair)
    reference_q = tuple(flow.imag for pair in reference_flows for flow in pair)
    voltage_errors = _error_summary(
        predicted_voltage_magnitudes,
        independent_ac.vm,
    )
    return {
        "voltage_magnitude_max_abs_error_pu": voltage_errors["max_abs"],
        "voltage_magnitude_rmse_pu": voltage_errors["rmse"],
        "branch_active_flow_max_abs_error_mw": _error_summary(
            predicted_p,
            reference_p,
        )["max_abs"],
        "branch_active_flow_rmse_mw": _error_summary(
            predicted_p,
            reference_p,
        )["rmse"],
        "branch_reactive_flow_max_abs_error_mvar": _error_summary(
            predicted_q,
            reference_q,
        )["max_abs"],
        "branch_reactive_flow_rmse_mvar": _error_summary(
            predicted_q,
            reference_q,
        )["rmse"],
        "independent_ac_status": independent_ac.status,
        "independent_ac_objective": independent_ac.objective,
        "independent_ac_lower_bound": independent_ac.lower_bound,
        "independent_ac_relative_gap": independent_ac.relative_gap,
        "independent_ac_balance_residual_mva": (
            independent_ac.max_power_balance_residual_mva
        ),
        "independent_ac_max_limit_violation": independent_ac.max_limit_violation,
        "independent_ac_runtime_seconds": independent_ac.runtime_seconds,
    }


def _error_summary(left: Sequence[float], right: Sequence[float]) -> dict:
    left_values = tuple(float(value) for value in left)
    right_values = tuple(float(value) for value in right)
    if len(left_values) != len(right_values) or not left_values:
        raise ValueError("error vectors must have equal nonzero width")
    errors = tuple(a - b for a, b in zip(left_values, right_values))
    return {
        "max_abs": max(abs(value) for value in errors),
        "rmse": math.sqrt(sum(value * value for value in errors) / len(errors)),
    }
