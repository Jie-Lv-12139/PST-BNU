from __future__ import annotations

import json
from dataclasses import dataclass
from time import perf_counter

from .ring_ac_pst import (
    RingACCase,
    RingACPSTOptimizationResult,
    RingBranch,
    optimize_ring_pst_tap,
)
from .ring_benders_decomposition import RingBendersPSTResult, solve_ring_benders_pst
from .ring_cycle_topology import find_ring_cycle_basis, find_ring_sdp_cycles

GAP_TOLERANCE = 5e-7
ANGLE_TOLERANCE = 1e-8
PERSPECTIVE_CORE_WEIGHT = 0.99


@dataclass(frozen=True)
class MeshedTopologyGateResult:
    case: RingACCase
    ac_truth: RingACPSTOptimizationResult
    benders: RingBendersPSTResult
    active_path_status: str
    relative_gap_status: str
    topology_gate_status: str
    trans_readiness_status: str
    elapsed_seconds: float
    cycle_basis_count: int
    all_simple_cycle_count: int
    relative_benders_gap_percent: float

    def to_record(self) -> dict[str, object]:
        return {
            "schema_version": 1,
            "experiment": "meshed_kocuk_luo_topology_gate",
            "case": {
                "bus_count": self.case.bus_count,
                "branch_count": self.case.branch_count,
                "tap_values": list(self.case.tap_values),
                "step_deg": self.case.step_deg,
                "tap_weight": self.case.tap_weight,
                "cycle_family_mode": self.case.cycle_family_mode,
                "cycle_basis_count": self.cycle_basis_count,
                "all_simple_cycle_count": self.all_simple_cycle_count,
            },
            "method": {
                "outer_framework": "Luo-Mehrotra master-scenario CGLP aggregation",
                "scenario_oracle": "Kocuk solver-backed spatial branch-and-cut",
                "scenario_count": 2,
                "scenario_load_multipliers": [0.999, 1.001],
                "total_variation_radius": 0.4,
                "gap_tolerance": GAP_TOLERANCE,
                "angle_tolerance": ANGLE_TOLERANCE,
                "max_nodes_per_tap": 3,
                "minimum_scenario_oracle_nodes": 1,
                "minimum_branching_certificate_nodes": 3,
                "perspective_core_weight": PERSPECTIVE_CORE_WEIGHT,
            },
            "result": {
                "active_path_status": self.active_path_status,
                "relative_gap_status": self.relative_gap_status,
                "topology_gate_status": self.topology_gate_status,
                "trans_readiness_status": self.trans_readiness_status,
                "ac_truth_status": self.ac_truth.status,
                "best_tap": self.benders.best_tap,
                "ac_truth_best_tap": self.ac_truth.best_tap,
                "objective": self.benders.objective_value,
                "zero_tap_objective": self.ac_truth.zero_tap_objective,
                "ac_max_residual": self.ac_truth.max_residual,
                "lower_bound": self.benders.lower_bound,
                "upper_bound": self.benders.upper_bound,
                "absolute_gap": self.benders.gap,
                "relative_gap_percent": self.relative_benders_gap_percent,
                "parametric_perspective_floor": (
                    self.benders.parametric_perspective_floor_value
                ),
                "parametric_perspective_floor_status": (
                    self.benders.parametric_perspective_floor_status
                ),
                "parametric_perspective_obbt_status": (
                    self.benders.parametric_perspective_obbt_status
                ),
                "parametric_perspective_obbt_cut_count": (
                    self.benders.parametric_perspective_obbt_cut_count
                ),
                "evaluated_taps": list(self.benders.evaluated_taps),
                "absolute_tolerance_benders_gap_closed": (
                    self.benders.benders_gap_closed
                ),
                "strict_luo_chain_status_at_absolute_tolerance": (
                    self.benders.strict_luo_decomposition_status
                ),
                "integrated_kocuk_luo_chain_status_at_absolute_tolerance": (
                    self.benders.integrated_benders_kocuk_luo_status
                ),
                "active_solver_backed_status_at_absolute_tolerance": (
                    self.benders.active_ring_kocuk_luo_solver_backed_closure_status
                ),
                "second_stage_scenario_kocuk_status": (
                    self.benders.second_stage_scenario_kocuk_status
                ),
                "elapsed_seconds": self.elapsed_seconds,
            },
        }

    def to_json(self) -> str:
        return json.dumps(self.to_record(), indent=2, sort_keys=True) + "\n"


def build_chorded_mesh_case() -> RingACCase:
    return RingACCase(
        branches=(
            RingBranch(0, 1, 0.01, 0.10),
            RingBranch(1, 2, 0.015, 0.12, True),
            RingBranch(2, 3, 0.02, 0.18),
            RingBranch(3, 0, 0.012, 0.11),
            RingBranch(0, 2, 0.018, 0.16),
        ),
        pq_loads=((0.0, 0.0), (0.086, 0.022), (0.013, 0.005), (0.025, 0.004)),
        tap_values=(-1, 0, 1),
        step_deg=0.1,
        tap_weight=0.0,
        loss_weight=1.0,
        angle_weight=0.0,
        voltage_weight=0.2,
        initial_values=(-0.01, -0.01, -0.01, 0.999, 0.999, 0.999),
        cycle_family_mode="cycle_basis",
    )


def _topology_gate_passes(
    case: RingACCase,
    ac_truth: RingACPSTOptimizationResult,
    benders: RingBendersPSTResult,
) -> bool:
    return (
        case.tap_weight == 0.0
        and ac_truth.status == "optimal"
        and ac_truth.best_tap is not None
        and ac_truth.best_tap != 0
        and ac_truth.max_residual <= 1e-8
        and benders.status == "COMPLETE"
        and benders.best_tap == ac_truth.best_tap
        and benders.benders_gap_closed
        and benders.strict_luo_decomposition_status == "PASS"
        and benders.integrated_benders_kocuk_luo_status == "PASS"
        and benders.active_ring_kocuk_luo_solver_backed_closure_status == "PASS"
        and benders.second_stage_scenario_kocuk_status == "PASS"
        and all(
            oracle.kocuk_cycle_family_scheduler_status
            == "KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER"
            for oracle_group in benders.scenario_oracles
            for oracle in oracle_group
        )
    )


def run_meshed_topology_gate() -> MeshedTopologyGateResult:
    case = build_chorded_mesh_case()
    started = perf_counter()
    ac_truth = optimize_ring_pst_tap(case)
    benders = solve_ring_benders_pst(
        case=case,
        max_iterations=3,
        max_nodes_per_tap=3,
        second_stage_oracle_min_solved_nodes=1,
        gap_tolerance=GAP_TOLERANCE,
        second_stage_angle_tolerance=ANGLE_TOLERANCE,
        use_parametric_perspective_floor=True,
        use_parametric_perspective_obbt=True,
        parametric_perspective_core_weight=PERSPECTIVE_CORE_WEIGHT,
        use_selected_tap_raw_symbolic_node_rows=True,
        use_kocuk_callback_policy=True,
        scenario_count=2,
        scenario_load_multipliers=(0.999, 1.001),
        total_variation_radius=0.4,
        use_accumulated_selected_tap_bnu_regions=True,
        include_second_stage_branching_certificate=True,
        second_stage_branching_certificate_min_nodes=3,
    )
    elapsed = perf_counter() - started
    relative_gap = 100.0 * benders.gap / max(abs(benders.upper_bound), 1e-12)
    active_path_status = (
        "PASS" if _topology_gate_passes(case, ac_truth, benders) else "FAIL"
    )
    relative_gap_status = "PASS" if relative_gap <= 0.1 else "FAIL"
    topology_status = (
        "PASS"
        if active_path_status == "PASS" and relative_gap_status == "PASS"
        else "PARTIAL"
        if active_path_status == "PASS"
        else "FAIL"
    )
    return MeshedTopologyGateResult(
        case=case,
        ac_truth=ac_truth,
        benders=benders,
        active_path_status=active_path_status,
        relative_gap_status=relative_gap_status,
        topology_gate_status=topology_status,
        trans_readiness_status="PARTIAL",
        elapsed_seconds=float(elapsed),
        cycle_basis_count=len(find_ring_cycle_basis(case)),
        all_simple_cycle_count=len(find_ring_sdp_cycles(case)),
        relative_benders_gap_percent=float(relative_gap),
    )


def render_meshed_topology_gate_report(result: MeshedTopologyGateResult) -> str:
    lines = [
        "# Meshed Kocuk-Luo Topology Gate",
        "",
        f"Status: {result.topology_gate_status}",
        f"Active Path: {result.active_path_status}",
        f"Relative Gap Gate: {result.relative_gap_status}",
        f"Topology Gate: {result.topology_gate_status}",
        f"Trans Readiness: {result.trans_readiness_status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `publication_experiment_checkpoint`",
        "- scope: `four_bus_chorded_mesh_integrated_kocuk_luo`",
        "- limitation: `topology and correctness gate; not a publication-scale performance result`",
        "",
        "## Configuration",
        "",
        f"- buses: `{result.case.bus_count}`",
        f"- branches: `{result.case.branch_count}`",
        f"- tap_values: `{result.case.tap_values}`",
        f"- tap_weight: `{result.case.tap_weight:.1f}`",
        f"- cycle_family_mode: `{result.case.cycle_family_mode}`",
        f"- cycle_basis_count: `{result.cycle_basis_count}`",
        f"- all_simple_cycle_count: `{result.all_simple_cycle_count}`",
        "",
        "## Result",
        "",
        f"- AC_truth_best_tap: `{result.ac_truth.best_tap}`",
        f"- Benders_best_tap: `{result.benders.best_tap}`",
        f"- objective: `{result.benders.objective_value:.10f}`",
        f"- zero_tap_objective: `{result.ac_truth.zero_tap_objective:.10f}`",
        f"- AC_max_residual: `{result.ac_truth.max_residual:.3e}`",
        f"- lower_bound: `{result.benders.lower_bound:.10f}`",
        f"- upper_bound: `{result.benders.upper_bound:.10f}`",
        f"- absolute_gap: `{result.benders.gap:.3e}`",
        f"- relative_gap_percent: `{result.relative_benders_gap_percent:.3f}`",
        f"- parametric_perspective_floor: `{result.benders.parametric_perspective_floor_value:.10f}`",
        f"- parametric_perspective_floor_status: `{result.benders.parametric_perspective_floor_status}`",
        f"- parametric_perspective_obbt_status: `{result.benders.parametric_perspective_obbt_status}`",
        f"- parametric_perspective_obbt_cuts: `{result.benders.parametric_perspective_obbt_cut_count}`",
        f"- evaluated_taps: `{result.benders.evaluated_taps}`",
        f"- strict_luo_chain_at_absolute_tolerance: `{result.benders.strict_luo_decomposition_status}`",
        f"- integrated_kocuk_luo_chain_at_absolute_tolerance: `{result.benders.integrated_benders_kocuk_luo_status}`",
        f"- publication_exactness_status: `{result.relative_gap_status}`",
        "- cycle_scheduler: `KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER`",
        "- cycle_coverage_scope: `configured Kocuk cycle basis; not all-simple-cycle coverage`",
        f"- elapsed_seconds: `{result.elapsed_seconds:.6f}`",
        "",
        "## Iterations",
        "",
        "| iter | tap | master LB | oracle LB | oracle UB | incumbent UB | gap |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result.benders.iterations:
        lines.append(
            f"| {row.iteration} | {row.selected_tap} | {row.master_lower_bound:.10f} | "
            f"{row.oracle_lower_bound:.10f} | {row.oracle_upper_bound:.10f} | "
            f"{row.incumbent_upper_bound:.10f} | {row.global_gap:.3e} |"
        )
    lines.extend([
        "",
        "## Interpretation",
        "",
        "This checkpoint demonstrates that the same active master/CGLP/spatial-BNB",
        "path runs on a chorded meshed topology with a configured fundamental cycle",
        "basis, keeps the PST tap cost at zero, and matches the nonzero AC tap truth.",
    ])
    if result.relative_gap_status == "PASS":
        lines.extend([
            (
                "The solver-backed exactness gate passes with a relative gap of "
                f"{result.relative_benders_gap_percent:.3f}%."
            ),
            "This synthetic topology gate does not establish publication-scale performance;",
            "Transactions readiness remains PARTIAL until standard benchmarks and baselines pass.",
        ])
    else:
        lines.extend([
            "The perspective cut pool lifts the all-tap lower bound above zero, but the",
            (
                f"relative gap is still {result.relative_benders_gap_percent:.3f}%, so it "
                "does not prove solver closure or exactness."
            ),
            "It remains PARTIAL for Transactions, and the case is not a standard benchmark.",
        ])
    lines.append("")
    return "\n".join(lines)
