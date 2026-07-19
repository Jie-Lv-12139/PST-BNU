from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from pst_decomp.matpower_luo import solve_matpower_luo_decomposition
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


TRUTH = Path(
    "results/experiments/"
    "pglib_case14_pst4_comparators_transfer-pst4-tap3-b1-prescreen.json"
)
FORMAL_FULL = Path(
    "results/experiments/"
    "pglib_case14_pst4_matched_cut_transfer_matrix_"
    "order2-face3-i19-r6-certificate-core4-native-current-3600s.json"
)
MODES = ("baseline", "pareto", "fractional")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--anchor-order", type=int, default=2)
    parser.add_argument("--fractional-reanchor-order", type=int, default=3)
    parser.add_argument("--max-iterations", type=int, default=24)
    parser.add_argument("--max-wall-seconds", type=float, default=3600.0)
    parser.add_argument("--reference-rounds", type=int, default=6)
    parser.add_argument("--ac-threads", type=int, default=4)
    parser.add_argument(
        "--obbt-solver-name",
        choices=("CLARABEL", "GUROBI_NATIVE"),
        default="GUROBI_NATIVE",
    )
    parser.add_argument("--obbt-solver-threads", type=int, default=1)
    parser.add_argument("--minimum-reduction-fraction", type=float, default=0.2)
    parser.add_argument("--artifact-suffix")
    args = parser.parse_args()

    study = build_named_publication_study(
        "case14",
        pst_count=4,
        tap_values=(-1, 0, 1),
        placement_time_limit_seconds=60.0,
    ).study
    truth_payload = json.loads(TRUTH.read_text(encoding="utf-8"))
    truth_audit = truth_payload["truth_tap_audit"]
    if (
        truth_audit["status"] != "PASS"
        or truth_audit["coverage_status"] != "COMPLETE"
        or not truth_audit["tap_identity_certified"]
    ):
        raise RuntimeError("case14 ablation requires complete B1 truth")
    truth_rows = tuple(
        (tuple(row["tap_vector"]), float(row["upper_bound"]))
        for row in truth_audit["tap_rows"]
    )
    if len(truth_rows) != study.tap_vector_count:
        raise RuntimeError("case14 B1 truth domain has the wrong size")
    truth_best_tap, truth_best_objective = min(
        truth_rows,
        key=lambda item: item[1],
    )

    formal_raw = FORMAL_FULL.read_bytes()
    formal = json.loads(formal_raw.decode("utf-8"))
    _validate_formal_full(study, formal, truth_best_tap, truth_best_objective)

    reference_rounds = 0 if args.mode == "baseline" else args.reference_rounds
    result = solve_matpower_luo_decomposition(
        study,
        method="M",
        relative_gap_tolerance=1e-8,
        max_iterations=args.max_iterations,
        max_wall_seconds=args.max_wall_seconds,
        oracle_ac_time_limit_seconds=60.0,
        max_spatial_nodes=127,
        perspective_obbt_wall_fraction=0.5,
        perspective_anchor_interaction_order=args.anchor_order,
        fractional_reanchor_interaction_order=(
            args.fractional_reanchor_order
        ),
        spatial_continuation_wall_fraction=0.25,
        parametric_obbt_variable_names=tuple(
            name
            for device in study.pst_devices
            for name in (
                f"cij_{device.branch_index}",
                f"sij_{device.branch_index}",
            )
        ),
        require_branching_certificate=False,
        initial_tap_vector=(0, 0, 0, 0),
        partition_reference_max_rounds=reference_rounds,
        partition_transfer_mode=args.mode,
        use_leaf_parametric_cuts=True,
        leaf_parametric_wall_fraction=0.4,
        leaf_artificial_penalty=1e6,
        scenario_parallel_workers=1,
        scenario_parallel_backend="sequential",
        ac_solver_threads_per_worker=args.ac_threads,
        obbt_solver_name=args.obbt_solver_name,
        obbt_solver_threads=args.obbt_solver_threads,
    )

    evaluated_taps = tuple(
        tuple(tap) for tap in result.evaluated_tap_vectors
    )
    reference_taps = tuple(
        tuple(tap) for tap in result.partition_reference_tap_vectors
    )
    distinct_oracles = len(frozenset(evaluated_taps))
    minimum_calls_to_close = _minimum_calls_to_close(
        result,
        distinct_oracles,
        args.max_iterations,
    )
    formal_calls = int(formal["full_oracle_distinct_tap_count"])
    reduction_lower_bound = (
        1.0 - formal_calls / minimum_calls_to_close
        if minimum_calls_to_close is not None
        else None
    )
    reduction_pass = (
        reduction_lower_bound is not None
        and reduction_lower_bound + 1e-12
        >= args.minimum_reduction_fraction
    )
    selected_ac = _selected_tap_ac_audit(result)
    envelope = tuple(
        {
            "tap_vector": list(tap),
            "master_value": max(
                cut.value(study.selector_layout.encode(tap))
                for cut in result.cuts
            ),
            "truth_objective": truth,
        }
        for tap, truth in truth_rows
    )
    expected_mode_cuts = _expected_mode_cut_status(args.mode, result)
    evidence_pass = (
        result.strict_luo_status == "PASS"
        and result.integrated_kocuk_luo_status == "PASS"
        and result.perspective_obbt_solver_failure_count == 0
        and result.perspective_obbt_time_limit_count == 0
        and result.partition_reference_failure_count == 0
        and result.partition_reference_selection_failure_count == 0
        and result.partition_reference_selection_fallback_count == 0
        and not result.active_path_materialized_tap_vectors
        and not result.active_path_uses_exhaustive_truth
        and expected_mode_cuts == "PASS"
        and result.termination_reason in {"gap_tolerance", "iteration_limit"}
    )
    selected_tap = (
        tuple(result.best_tap_vector)
        if result.best_tap_vector is not None
        else None
    )
    matches_truth = (
        selected_tap == truth_best_tap
        and math.isfinite(result.upper_bound)
        and abs(result.upper_bound - truth_best_objective) <= 1e-4
    )
    payload = {
        "status": "PASS" if evidence_pass else "PARTIAL",
        "claim_scope": "CASE14_PST4_PURE_TRANSFER_MODE_ABLATION",
        "mode": args.mode,
        "algorithm_status": result.status,
        "termination_reason": result.termination_reason,
        "case": study.network.name,
        "dataset_version": study.network.dataset_version,
        "source_sha256": study.network.source_sha256,
        "pst_branch_indices": [
            device.branch_index for device in study.pst_devices
        ],
        "tap_domains": [
            list(device.tap_values) for device in study.pst_devices
        ],
        "tap_cost": study.tap_cost((0, 0, 0, 0)),
        "truth_reference_path": str(TRUTH),
        "truth_reference_sha256": _sha256(TRUTH.read_bytes()),
        "truth_best_tap_vector": list(truth_best_tap),
        "truth_best_objective": truth_best_objective,
        "formal_full_reference_path": str(FORMAL_FULL),
        "formal_full_reference_sha256": _sha256(formal_raw),
        "formal_full_oracle_count": formal_calls,
        "formal_full_combined_touch_count": int(
            formal["full_oracle_and_reference_distinct_tap_count"]
        ),
        "formal_full_status": formal["status"],
        "best_tap_vector": (
            list(selected_tap) if selected_tap is not None else None
        ),
        "matches_independent_truth": matches_truth,
        "lower_bound": result.lower_bound,
        "upper_bound": result.upper_bound,
        "relative_gap": result.relative_gap,
        "strict_luo_status": result.strict_luo_status,
        "integrated_kocuk_luo_status": (
            result.integrated_kocuk_luo_status
        ),
        "selected_tap_ac_status": selected_ac[0],
        "selected_tap_ac_balance_residual": selected_ac[1],
        "selected_tap_ac_limit_violation": selected_ac[2],
        "full_oracle_distinct_tap_count": distinct_oracles,
        "full_oracle_fraction": distinct_oracles / study.tap_vector_count,
        "evaluated_tap_vectors": [list(tap) for tap in evaluated_taps],
        "pure_reference_distinct_tap_count": len(frozenset(reference_taps)),
        "pure_reference_tap_vectors": [list(tap) for tap in reference_taps],
        "combined_pure_tap_count": len(
            frozenset(evaluated_taps) | frozenset(reference_taps)
        ),
        "minimum_oracle_calls_to_close": minimum_calls_to_close,
        "oracle_reduction_lower_bound_fraction": reduction_lower_bound,
        "minimum_reduction_fraction": args.minimum_reduction_fraction,
        "oracle_reduction_pass": reduction_pass,
        "perspective_anchor_interaction_order": (
            result.perspective_anchor_interaction_order
        ),
        "perspective_anchor_count": result.perspective_anchor_count,
        "parametric_obbt_cut_count": result.parametric_obbt_cut_count,
        "perspective_obbt_solver_failure_count": (
            result.perspective_obbt_solver_failure_count
        ),
        "perspective_obbt_time_limit_count": (
            result.perspective_obbt_time_limit_count
        ),
        "obbt_solver_name": result.obbt_solver_name,
        "obbt_solver_threads": result.obbt_solver_threads,
        "obbt_model_build_count": result.obbt_model_build_count,
        "obbt_native_reoptimization_count": (
            result.obbt_native_reoptimization_count
        ),
        "fractional_reanchor_interaction_order": (
            result.partition_fractional_reanchor_interaction_order
        ),
        "partition_reference_round_count": (
            result.partition_reference_round_count
        ),
        "partition_baseline_cut_count": (
            result.partition_baseline_master_cut_count
        ),
        "partition_pareto_cut_count": (
            result.partition_pareto_master_cut_count
        ),
        "partition_fractional_cut_count": (
            result.partition_fractional_reanchor_master_cut_count
        ),
        "partition_reference_failure_count": (
            result.partition_reference_failure_count
        ),
        "partition_reference_selection_failure_count": (
            result.partition_reference_selection_failure_count
        ),
        "partition_reference_selection_fallback_count": (
            result.partition_reference_selection_fallback_count
        ),
        "mode_cut_isolation_status": expected_mode_cuts,
        "active_path_materialized_tap_vectors": (
            result.active_path_materialized_tap_vectors
        ),
        "active_path_uses_exhaustive_truth": (
            result.active_path_uses_exhaustive_truth
        ),
        "max_iterations": args.max_iterations,
        "max_wall_seconds": args.max_wall_seconds,
        "wall_seconds": result.wall_seconds,
        "transfer_envelope": envelope,
    }
    suffix = args.artifact_suffix or (
        f"{args.mode}-i{args.max_iterations}-core{args.ac_threads}"
    )
    output = Path(
        "results/experiments/"
        f"pglib_case14_pst4_transfer_mode_ablation_{suffix}.json"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output.with_suffix(".md").write_text(
        _render(payload),
        encoding="utf-8",
    )
    print({
        "status": payload["status"],
        "mode": args.mode,
        "algorithm_status": result.status,
        "termination_reason": result.termination_reason,
        "best_tap": selected_tap,
        "lower_bound": result.lower_bound,
        "upper_bound": result.upper_bound,
        "relative_gap": result.relative_gap,
        "full_oracles": distinct_oracles,
        "minimum_calls_to_close": minimum_calls_to_close,
        "reduction_lower_bound": reduction_lower_bound,
        "reduction_pass": reduction_pass,
        "wall_seconds": result.wall_seconds,
    })
    print(output)
    print(output.with_suffix(".md"))


def _validate_formal_full(
    study,
    formal,
    truth_best_tap,
    truth_best_objective,
) -> None:
    if (
        formal.get("status") != "PASS"
        or formal.get("branching_certificate_status") != "PASS"
        or formal.get("selected_tap_ac_status") != "PASS"
        or tuple(formal.get("truth_best_tap_vector", ())) != truth_best_tap
        or abs(
            float(formal.get("truth_best_objective", math.inf))
            - truth_best_objective
        ) > 1e-6
        or formal.get("case") != study.network.name
        or formal.get("source_sha256") != study.network.source_sha256
    ):
        raise RuntimeError("formal full-method reference is not certified")


def _minimum_calls_to_close(result, distinct_oracles, max_iterations):
    if result.status == "PASS":
        return distinct_oracles
    if (
        result.termination_reason == "iteration_limit"
        and result.master_iteration_count >= max_iterations
        and distinct_oracles >= max_iterations
    ):
        return distinct_oracles + 1
    return None


def _expected_mode_cut_status(mode, result):
    counts = (
        result.partition_baseline_master_cut_count,
        result.partition_pareto_master_cut_count,
        result.partition_fractional_reanchor_master_cut_count,
    )
    expected = {
        "baseline": (False, False, False),
        "pareto": (True, True, False),
        "fractional": (True, False, True),
    }[mode]
    return (
        "PASS"
        if tuple(count > 0 for count in counts) == expected
        else "PARTIAL"
    )


def _selected_tap_ac_audit(result):
    if result.best_tap_vector is None:
        return "NOT_AUDITED", None, None
    selected = tuple(
        oracle
        for oracle in result.oracles
        if tuple(oracle.tap_vector) == tuple(result.best_tap_vector)
        and math.isfinite(oracle.upper_bound)
        and oracle.ac_balance_residual <= 1e-6
        and oracle.ac_limit_violation <= 1e-6
    )
    scenarios = frozenset(oracle.scenario_name for oracle in selected)
    if len(scenarios) < result.scenario_count:
        return "PARTIAL", None, None
    return (
        "PASS",
        max(oracle.ac_balance_residual for oracle in selected),
        max(oracle.ac_limit_violation for oracle in selected),
    )


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _render(payload) -> str:
    return "\n".join((
        "# Case14 PST4 Pure Transfer-Mode Ablation",
        "",
        f"Evidence status: {payload['status']}",
        f"Mode: `{payload['mode']}`",
        f"Algorithm: `{payload['algorithm_status']} / "
        f"{payload['termination_reason']}`",
        f"Selected/truth tap: `{payload['best_tap_vector']}` / "
        f"`{payload['truth_best_tap_vector']}`",
        f"LB/UB/truth: `{payload['lower_bound']:.12f}` / "
        f"`{payload['upper_bound']:.12f}` / "
        f"`{payload['truth_best_objective']:.12f}`",
        f"Relative gap: `{payload['relative_gap']:.6e}`",
        f"Full oracles: `{payload['full_oracle_distinct_tap_count']}/81`",
        "Minimum calls to close / formal full calls: "
        f"`{payload['minimum_oracle_calls_to_close']}/"
        f"{payload['formal_full_oracle_count']}`",
        "Oracle-reduction lower bound / gate / status: "
        f"`{payload['oracle_reduction_lower_bound_fraction']}/"
        f"{payload['minimum_reduction_fraction']}/"
        f"{payload['oracle_reduction_pass']}`",
        "Perspective anchors / pOBBT / failures / time limits: "
        f"`{payload['perspective_anchor_count']}/"
        f"{payload['parametric_obbt_cut_count']}/"
        f"{payload['perspective_obbt_solver_failure_count']}/"
        f"{payload['perspective_obbt_time_limit_count']}`",
        "Partition baseline / Pareto / fractional cuts: "
        f"`{payload['partition_baseline_cut_count']}/"
        f"{payload['partition_pareto_cut_count']}/"
        f"{payload['partition_fractional_cut_count']}`",
        f"Strict Luo / integrated: `{payload['strict_luo_status']}/"
        f"{payload['integrated_kocuk_luo_status']}`",
        f"No Cartesian / no truth use: "
        f"`{not payload['active_path_materialized_tap_vectors']}/"
        f"{not payload['active_path_uses_exhaustive_truth']}`",
        f"Wall time: `{payload['wall_seconds']:.3f}s`",
        "",
    ))


if __name__ == "__main__":
    main()
