import json
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.pglib_publication_benchmark as benchmark_module
from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice, cycle_branch_indices
from pst_decomp.matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_set,
)
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)
from pst_decomp.pglib_robust_ac_audit import build_pglib_robust_ac_audit
from pst_decomp.pglib_truth_audit import build_pglib_ac_truth_audit


class PGLibPublicationBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-2, 0, 2))
        cls.result = run_pglib_publication_benchmark(
            cls.study,
            methods=("B0", "B1", "B2", "B3", "B4", "B5", "M"),
            require_branching_certificate=False,
            max_spatial_nodes=3,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
        )

    def test_matrix_contains_all_required_solver_backed_comparators(self):
        rows = {row.method: row for row in self.result.rows}

        self.assertEqual(tuple(rows), ("B0", "B1", "B2", "B3", "B4", "B5", "M"))
        self.assertEqual(self.result.status, "PASS")
        self.assertEqual(self.result.direct_tap_cost, 0.0)
        self.assertNotEqual(self.result.truth_tap_vector, (0,))
        self.assertEqual(rows["B2"].model_solve_count, 1)
        self.assertEqual(rows["B2"].unique_tap_vectors_evaluated, 1)
        self.assertEqual(rows["B5"].branching_oracles, 0)
        self.assertGreater(rows["M"].branching_oracles, 0)
        self.assertLessEqual(rows["B2"].lower_bound, self.result.truth_objective + 1e-6)
        for method in ("B1", "B3", "B4", "B5", "M"):
            self.assertEqual(rows[method].tap_vector, self.result.truth_tap_vector)
            self.assertEqual(rows[method].tap_cost, 0.0)
            self.assertLessEqual(rows[method].lower_bound, rows[method].upper_bound + 1e-6)

    def test_only_external_truth_row_uses_exhaustive_tap_values(self):
        rows = {row.method: row for row in self.result.rows}

        self.assertTrue(rows["B1"].active_path_uses_exhaustive_truth)
        self.assertEqual(rows["B1"].selector_encoding, "EXHAUSTIVE_CARTESIAN_AUDIT")
        self.assertEqual(rows["B1"].cartesian_tap_vector_count, 3)
        self.assertTrue(rows["B1"].active_path_materialized_tap_vectors)
        self.assertEqual(rows["B0"].selector_encoding, "NOT_APPLICABLE")
        self.assertFalse(rows["B0"].active_path_materialized_tap_vectors)
        self.assertTrue(
            all(
                not row.active_path_uses_exhaustive_truth
                for method, row in rows.items()
                if method != "B1"
            )
        )
        self.assertEqual(rows["B5"].certificate_spatial_nodes, 0)
        self.assertEqual(rows["M"].certificate_spatial_nodes, 0)
        self.assertGreater(rows["B5"].cuts_by_family_dict["parametric_obbt"], 0)

    def test_algorithm_rows_expose_factorized_selector_evidence(self):
        rows = {row.method: row for row in self.result.rows}

        for method in ("B2", "B3", "B4", "B5", "M"):
            with self.subTest(method=method):
                row = rows[method]
                self.assertEqual(row.selector_encoding, "factorized_per_pst_one_hot")
                self.assertEqual(row.selector_binary_count, 3)
                self.assertEqual(row.cartesian_tap_vector_count, 3)
                self.assertFalse(row.active_path_materialized_tap_vectors)
                self.assertIsInstance(row.termination_reason, str)
                self.assertTrue(row.termination_reason)
                self.assertGreaterEqual(row.perspective_local_copy_count, 0)
                self.assertGreaterEqual(row.perspective_anchor_count, 0)

    def test_raw_and_rendered_artifacts_expose_work_breakdown(self):
        record = json.loads(self.result.to_json())
        report = render_pglib_publication_benchmark_report(self.result)

        self.assertEqual(record["pst_count"], 1)
        self.assertEqual(len(record["rows"]), 7)
        self.assertNotIn("zero_tap_scenario_audit", record)
        self.assertIn("B2", report)
        self.assertIn("B5", report)
        self.assertIn("Root-only oracles", report)
        self.assertIn("Branching oracles", report)
        self.assertIn("Certificate nodes", report)
        self.assertNotIn("OBBT failures", report)
        self.assertIn("Selector encoding", report)
        self.assertIn("Cartesian points", report)
        self.assertIn("Termination", report)
        self.assertIn("Trans readiness: PARTIAL", report)


class PGLibPublicationBenchmarkStructureTests(unittest.TestCase):
    @staticmethod
    def _direct_result():
        return SimpleNamespace(
            status="PASS",
            selected_tap_vector=(0,),
            ac_upper_bound=101.0,
            lower_bound=99.0,
            relative_gap=2.0 / 101.0,
            ac_result=SimpleNamespace(
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            ),
            ac_oracle_calls=1,
            model_solve_count=1,
            parametric_obbt_cut_count=0,
            runtime_seconds=0.01,
            active_path_uses_exhaustive_truth=False,
            selector_encoding="factorized_per_pst_one_hot",
            selector_binary_count=3,
            cartesian_tap_vector_count=3,
            active_path_materialized_tap_vectors=False,
            solver_status="optimal",
        )

    @staticmethod
    def _ac_result(tap_vector=(-2,)):
        return SimpleNamespace(
            status="OPTIMAL",
            tap_vector=tap_vector,
            objective=100.0,
            lower_bound=100.0,
            runtime_seconds=0.01,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )

    @staticmethod
    def _truth_result(tap_vector, objective, lower_bound):
        return SimpleNamespace(
            status="TIME_LIMIT_WITH_SOLUTION",
            tap_vector=tap_vector,
            objective=objective,
            lower_bound=lower_bound,
            runtime_seconds=17.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )

    @staticmethod
    def _zero_ac_result(study, *, tap_vector=(0,)):
        network = study.network
        return MatpowerACOPFResult(
            status="TIME_LIMIT_WITH_SOLUTION",
            tap_vector=tap_vector,
            objective=101.0,
            lower_bound=99.0,
            relative_gap=2.0 / 101.0,
            runtime_seconds=12.0,
            pg_mw=tuple(0.0 for _ in network.generators),
            qg_mvar=tuple(0.0 for _ in network.generators),
            vm=tuple(1.0 for _ in network.buses),
            va_deg=tuple(0.0 for _ in network.buses),
            branch_from_mva=tuple(0.0 for _ in network.branches),
            branch_to_mva=tuple(0.0 for _ in network.branches),
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
            solver_status_code=0,
        )

    @classmethod
    def _precomputed_zero_ac(cls, study, *, tap_vector=(0,)):
        network = study.network
        return benchmark_module.PrecomputedZeroTapAC(
            network_name=network.name,
            dataset_version=network.dataset_version,
            source_sha256=network.source_sha256,
            ac_result=cls._zero_ac_result(study, tap_vector=tap_vector),
        )

    @classmethod
    def _precomputed_truth(cls, study):
        base = cls._zero_ac_result(study)
        results = tuple(
            replace(
                base,
                tap_vector=(tap,),
                objective=objective,
                lower_bound=lower_bound,
                relative_gap=max(0.0, objective - lower_bound)
                / max(abs(objective), 1.0),
                runtime_seconds=3.0,
            )
            for tap, objective, lower_bound in (
                (-2, 102.0, 101.0),
                (0, 101.0, 100.5),
                (2, 100.0, 100.0),
            )
        )
        audit = build_pglib_ac_truth_audit(results)
        network = study.network
        device = study.pst_devices[0]
        return benchmark_module.PrecomputedPGLibTruthAudit(
            artifact_path="strict-truth.json",
            artifact_sha256="a" * 64,
            claim_scope="STRICT_B1_AC_KOCUK_TRUTH_CLOSURE",
            network_name=network.name,
            dataset_version=network.dataset_version,
            source_sha256=network.source_sha256,
            pst_branch_indices=(device.branch_index,),
            tap_domains=(device.tap_values,),
            tap_steps_deg=(device.step_deg,),
            tap_cost=0.0,
            audit=audit,
        )

    @classmethod
    def _precomputed_robust_truth(cls, study):
        base = cls._zero_ac_result(study)
        groups = tuple(
            tuple(
                replace(
                    base,
                    tap_vector=(tap,),
                    objective=objective,
                    lower_bound=objective,
                    relative_gap=0.0,
                    runtime_seconds=2.0,
                )
                for objective in objectives
            )
            for tap, objectives in (
                (-2, (110.0, 120.0)),
                (0, (100.0, 110.0)),
                (2, (90.0, 100.0)),
            )
        )
        audit = build_pglib_robust_ac_audit(
            groups,
            scenario_names=("load_0_0.95", "load_1_1.05"),
            scenario_load_multipliers=(0.95, 1.05),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.2,
            audit_kind="TRUTH",
        )
        network = study.network
        device = study.pst_devices[0]
        return benchmark_module.PrecomputedPGLibTruthAudit(
            artifact_path="strict-robust-truth.json",
            artifact_sha256="b" * 64,
            claim_scope="STRICT_ROBUST_B1_AC_TRUTH_CLOSURE",
            network_name=network.name,
            dataset_version=network.dataset_version,
            source_sha256=network.source_sha256,
            pst_branch_indices=(device.branch_index,),
            tap_domains=(device.tap_values,),
            tap_steps_deg=(device.step_deg,),
            tap_cost=0.0,
            audit=audit,
            scenario_names=audit.scenario_names,
            scenario_load_multipliers=audit.scenario_load_multipliers,
            nominal_probabilities=audit.nominal_probabilities,
            total_variation_radius=audit.total_variation_radius,
        )

    @staticmethod
    def _two_pst_study():
        base = build_case5_publication_study(tap_values=(-1, 0, 1))
        first = base.pst_devices[0]
        second_index = next(
            index
            for index in cycle_branch_indices(base.network)
            if index != first.branch_index
        )
        return MatpowerPSTCase(
            network=base.network,
            pst_devices=(
                first,
                PSTDevice(second_index, first.tap_values, first.step_deg),
            ),
        )

    def test_zero_tap_cost_validation_does_not_materialize_cartesian_product(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("zero-cost validation materialized tap vectors"),
        ):
            zero = benchmark_module._validate_zero_tap_cost(study)

        self.assertEqual(zero, (0,))

    def test_luo_benchmark_call_has_no_product_derived_iteration_limit(self):
        class StudyWithoutCartesianIterationBudget:
            @property
            def tap_vector_count(self):
                raise AssertionError("benchmark read Cartesian product size")

        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "B3",
                StudyWithoutCartesianIterationBudget(),
                None,
                0.0,
                None,
                None,
                None,
                False,
                3,
                0.9,
                None,
            )

        self.assertIs(row, sentinel)
        self.assertNotIn("max_iterations", solve_luo.call_args.kwargs)
        self.assertEqual(solve_luo.call_args.kwargs["max_wall_seconds"], 1800.0)
        self.assertEqual(
            solve_luo.call_args.kwargs["oracle_ac_time_limit_seconds"],
            300.0,
        )
        self.assertIsNone(solve_luo.call_args.kwargs["initial_tap_vector"])

    def test_explicit_luo_iteration_cap_is_threaded_without_product_size(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                None,
                0.0,
                None,
                None,
                None,
                False,
                31,
                0.9,
                None,
                luo_max_iterations=1,
            )

        self.assertIs(row, sentinel)
        self.assertEqual(solve_luo.call_args.kwargs["max_iterations"], 1)

    def test_luo_native_obbt_solver_is_threaded_without_cvxpy_wrapper(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                None,
                0.0,
                None,
                None,
                None,
                False,
                31,
                0.9,
                None,
                obbt_solver_name="GUROBI_NATIVE",
                obbt_solver_threads=4,
            )

        self.assertIs(row, sentinel)
        self.assertEqual(
            solve_luo.call_args.kwargs["obbt_solver_name"],
            "GUROBI_NATIVE",
        )
        self.assertEqual(solve_luo.call_args.kwargs["obbt_solver_threads"], 4)

    def test_luo_zero_tap_seed_policy_threads_one_declared_initial_point(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                None,
                0.0,
                None,
                None,
                None,
                False,
                31,
                0.9,
                None,
                luo_initial_tap_policy="zero_tap_then_master",
            )

        self.assertIs(row, sentinel)
        self.assertEqual(
            solve_luo.call_args.kwargs["initial_tap_vector"],
            (0,),
        )
        self.assertIsNone(
            solve_luo.call_args.kwargs["initial_ac_incumbent"]
        )

    def test_luo_zero_seed_threads_validated_ac_incumbent_as_upper_only(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        zero = self._zero_ac_result(study)
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                zero,
                zero.runtime_seconds,
                None,
                None,
                None,
                False,
                3,
                0.9,
                None,
                luo_initial_tap_policy="zero_tap_then_master",
            )

        self.assertIs(row, sentinel)
        self.assertIs(
            solve_luo.call_args.kwargs["initial_ac_incumbent"],
            zero,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["initial_tap_vector"],
            (0,),
        )

    def test_m_only_benchmark_validates_and_records_precomputed_zero_incumbent(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        baseline = self._precomputed_zero_ac(study)
        row = replace(
            benchmark_module._ac_row(
                "B0",
                baseline.ac_result,
                baseline.ac_result.runtime_seconds,
                exhaustive=False,
                oracle_calls=1,
                cartesian_tap_vector_count=study.tap_vector_count,
            ),
            method="M",
        )
        with patch.object(
            benchmark_module,
            "_run_method",
            return_value=row,
        ) as run_method:
            result = run_pglib_publication_benchmark(
                study,
                methods=("M",),
                precomputed_zero_tap_ac=baseline,
                luo_initial_tap_policy="zero_tap_then_master",
            )

        threaded_zero = run_method.call_args.args[2]
        self.assertEqual(threaded_zero.tap_vector, (0,))
        self.assertEqual(threaded_zero.objective, baseline.ac_result.objective)
        configuration = dict(result.run_configuration)
        self.assertEqual(
            configuration["m_initial_ac_incumbent_source"],
            "validated_precomputed_zero_tap_ac",
        )
        self.assertEqual(
            configuration["m_initial_ac_incumbent_reuse_scope"],
            "upper_bound_only_full_luo_oracle_still_solved",
        )

    def test_luo_perspective_prepass_policy_is_threaded(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                None,
                0.0,
                None,
                None,
                None,
                False,
                31,
                0.9,
                None,
                perspective_prepass_max_rounds=4,
                perspective_prepass_wall_fraction=0.2,
            )

        self.assertIs(row, sentinel)
        self.assertEqual(
            solve_luo.call_args.kwargs["perspective_prepass_max_rounds"],
            4,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["perspective_prepass_wall_fraction"],
            0.2,
        )

    def test_luo_leaf_parametric_policy_is_threaded(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                None,
                0.0,
                None,
                None,
                None,
                False,
                31,
                0.9,
                None,
                partition_reference_max_rounds=3,
                partition_transfer_mode="pareto",
                fractional_reanchor_max_rounds=3,
                use_leaf_parametric_cuts=True,
                leaf_parametric_wall_fraction=0.35,
                leaf_artificial_penalty=2e6,
                leaf_local_parametric_obbt_max_targets=2,
                leaf_local_parametric_obbt_wall_fraction=0.3,
                perspective_anchor_interaction_order=2,
                fractional_reanchor_interaction_order=3,
            )

        self.assertIs(row, sentinel)
        self.assertTrue(
            solve_luo.call_args.kwargs["use_leaf_parametric_cuts"]
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["partition_reference_max_rounds"],
            3,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["partition_transfer_mode"],
            "pareto",
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["fractional_reanchor_max_rounds"],
            3,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["leaf_parametric_wall_fraction"],
            0.35,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["leaf_artificial_penalty"],
            2e6,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "leaf_local_parametric_obbt_max_targets"
            ],
            2,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "leaf_local_parametric_obbt_wall_fraction"
            ],
            0.3,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "perspective_anchor_interaction_order"
            ],
            2,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "fractional_reanchor_interaction_order"
            ],
            3,
        )

    def test_luo_root_conflict_policy_is_threaded(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "M",
                study,
                None,
                0.0,
                None,
                None,
                None,
                False,
                31,
                0.9,
                None,
                use_root_conflict_cuts=True,
                root_conflict_completion_max_wall_seconds=4.0,
                root_conflict_total_max_wall_seconds=17.0,
                root_conflict_dropped_device_indices=(0,),
                root_conflict_min_certified_completions=2,
                root_conflict_target_certified_completions=3,
            )

        self.assertIs(row, sentinel)
        self.assertTrue(solve_luo.call_args.kwargs["use_root_conflict_cuts"])
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "root_conflict_completion_max_wall_seconds"
            ],
            4.0,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["root_conflict_total_max_wall_seconds"],
            17.0,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["root_conflict_dropped_device_indices"],
            (0,),
        )
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "root_conflict_target_certified_completions"
            ],
            3,
        )

    def test_publication_benchmark_rejects_unknown_luo_seed_policy(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))

        with self.assertRaisesRegex(ValueError, "Luo initial tap policy"):
            run_pglib_publication_benchmark(
                study,
                methods=("B3",),
                luo_initial_tap_policy="unknown",
            )

    def test_luo_row_exposes_optional_obbt_failures_without_downgrade(self):
        oracle = SimpleNamespace(
            tap_vector=(-1,),
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
            leaf_count=1,
            scenario_name="scenario_0",
            leaf_parametric_bundle=SimpleNamespace(
                failures=(SimpleNamespace(
                    leaf_id=7,
                    reason="dual_objective_gap",
                    fixed_node_status="infeasible",
                    primal_objective=1e9,
                    dual_objective_gap=2e-4,
                    dual_relative_gap=2e-13,
                    artificial_slack=1.0,
                    selected_closure_gap=0.0,
                    solver_status="optimal_inaccurate",
                    numerical_profile="wide_equilibration",
                ),),
            ),
        )
        result = SimpleNamespace(
            method="B5",
            status="PASS",
            best_tap_vector=(-1,),
            tap_cost_total=0.0,
            upper_bound=101.0,
            lower_bound=99.0,
            relative_gap=2.0 / 101.0,
            master_iteration_count=1,
            oracles=(oracle,),
            evaluated_tap_vectors=((-1,),),
            spatial_node_count=1,
            main_loop_spatial_nodes=1,
            certificate_spatial_nodes=0,
            branching_certificate_status="PASS",
            branching_certificate_solved_nodes=3,
            root_only_oracle_count=1,
            branching_oracle_count=0,
            obbt_problem_count=24,
            cglp_cut_count=1,
            main_loop_cglp_cut_count=1,
            certificate_cglp_cut_count=0,
            perspective_master_cut_count=1,
            parametric_obbt_cut_count=8,
            cycle_cut_count=2,
            obbt_solver_failure_count=2,
            perspective_obbt_solver_failure_count=0,
            perspective_obbt_time_limit_count=0,
            feasibility_no_good_cut_count=0,
            wall_seconds=1.0,
            strict_luo_status="PASS",
            integrated_kocuk_luo_status="PASS",
            active_path_uses_exhaustive_truth=False,
            selector_encoding="factorized_per_pst_one_hot",
            selector_binary_count=3,
            cartesian_tap_vector_count=3,
            active_path_materialized_tap_vectors=False,
            perspective_local_copy_count=4,
            perspective_anchor_count=3,
            termination_reason="gap_tolerance",
            repeated_master_point_count=0,
            frontier_leaf_count=1,
            dual_backed_leaf_count=1,
            certified_infeasible_leaf_count=0,
            missing_dual_leaf_count=0,
            leaf_parametric_max_dual_objective_gap=2e-4,
            leaf_parametric_max_dual_relative_gap=2e-13,
            leaf_parametric_refinement_solve_count=2,
            leaf_parametric_refined_leaf_count=1,
            leaf_parametric_refinement_solver_failure_count=0,
            leaf_local_parametric_obbt_candidate_count=2,
            leaf_local_parametric_obbt_attempted_problem_count=2,
            leaf_local_parametric_obbt_cut_count=2,
            leaf_local_parametric_obbt_solver_failure_count=0,
            leaf_local_parametric_obbt_rejected_cut_count=0,
            leaf_local_parametric_obbt_time_limit_count=0,
            leaf_local_parametric_obbt_work_seconds=0.25,
            leaf_feasibility_cut_attempted_count=2,
            leaf_feasibility_cut_required_count=1,
            leaf_feasibility_cut_count=1,
            leaf_feasibility_cut_solver_failure_count=0,
            leaf_feasibility_cut_certificate_failure_count=0,
            leaf_feasibility_cut_time_limit_count=0,
            leaf_feasibility_cut_refinement_solve_count=1,
            leaf_feasibility_cut_refinement_solver_failure_count=0,
            leaf_feasibility_cut_max_dual_objective_gap=2e-6,
            leaf_feasibility_cut_max_dual_relative_gap=2e-6,
            leaf_feasibility_cut_min_anchor_margin=7.8e-4,
        )

        row = benchmark_module._luo_row(result)

        self.assertEqual(row.status, "PASS")
        self.assertEqual(row.cuts_by_family_dict["obbt_solver_failure"], 2)
        self.assertEqual(row.leaves, 1)
        self.assertEqual(row.dual_backed_leaves, 1)
        self.assertEqual(row.missing_dual_leaves, 0)
        self.assertEqual(row.branching_certificate_status, "PASS")
        self.assertEqual(row.branching_certificate_solved_nodes, 3)
        self.assertEqual(row.leaf_parametric_max_dual_objective_gap, 2e-4)
        self.assertEqual(row.leaf_parametric_max_dual_relative_gap, 2e-13)
        self.assertEqual(
            row.cuts_by_family_dict["leaf_parametric_refinement_solve"],
            2,
        )
        self.assertEqual(
            row.cuts_by_family_dict["leaf_parametric_refined_leaf"],
            1,
        )
        self.assertEqual(
            row.cuts_by_family_dict["leaf_local_parametric_obbt_cut"],
            2,
        )
        self.assertEqual(row.leaf_local_parametric_obbt_work_seconds, 0.25)
        self.assertEqual(
            row.cuts_by_family_dict["leaf_feasibility_cut_attempt"],
            2,
        )
        self.assertEqual(
            row.cuts_by_family_dict["leaf_feasibility_cut_required"],
            1,
        )
        self.assertEqual(row.cuts_by_family_dict["leaf_feasibility_cut"], 1)
        self.assertEqual(
            row.leaf_feasibility_cut_max_dual_objective_gap,
            2e-6,
        )
        self.assertEqual(row.leaf_feasibility_cut_min_anchor_margin, 7.8e-4)
        self.assertEqual(len(row.leaf_parametric_failures), 1)
        self.assertEqual(
            row.to_record()["leaf_parametric_failures"][0]["reason"],
            "dual_objective_gap",
        )
        self.assertEqual(
            row.to_record()["leaf_parametric_failures"][0][
                "numerical_profile"
            ],
            "wide_equilibration",
        )

        refinement_failure_result = SimpleNamespace(
            **{
                **vars(result),
                "obbt_solver_failure_count": 0,
                "leaf_parametric_refinement_solver_failure_count": 1,
            }
        )
        refinement_failure_row = benchmark_module._luo_row(
            refinement_failure_result
        )
        self.assertEqual(refinement_failure_row.status, "PARTIAL")
        self.assertEqual(
            refinement_failure_row.cuts_by_family_dict[
                "leaf_parametric_refinement_solver_failure"
            ],
            1,
        )

        local_failure_result = SimpleNamespace(
            **{
                **vars(result),
                "obbt_solver_failure_count": 0,
                "leaf_local_parametric_obbt_solver_failure_count": 1,
            }
        )
        local_failure_row = benchmark_module._luo_row(local_failure_result)
        self.assertEqual(local_failure_row.status, "PASS")
        self.assertEqual(
            local_failure_row.cuts_by_family_dict[
                "leaf_local_parametric_obbt_solver_failure"
            ],
            1,
        )

        hard_strengthening_failure_result = SimpleNamespace(
            **{
                **vars(result),
                "obbt_solver_failure_count": 0,
                "leaf_hard_recourse_strengthening_attempted_count": 1,
                "leaf_hard_recourse_strengthening_cut_count": 0,
                "leaf_hard_recourse_strengthening_solver_failure_count": 1,
            }
        )
        hard_strengthening_failure_row = benchmark_module._luo_row(
            hard_strengthening_failure_result
        )
        self.assertEqual(hard_strengthening_failure_row.status, "PASS")
        self.assertEqual(
            hard_strengthening_failure_row.cuts_by_family_dict[
                "leaf_hard_recourse_strengthening_solver_failure"
            ],
            1,
        )

        perspective_result = SimpleNamespace(
            **{
                **vars(result),
                "obbt_solver_failure_count": 0,
                "perspective_obbt_solver_failure_count": 3,
            }
        )
        perspective_row = benchmark_module._luo_row(perspective_result)
        self.assertEqual(perspective_row.status, "PASS")
        self.assertEqual(
            perspective_row.to_record()["cuts_by_family"][
                "perspective_obbt_solver_failure"
            ],
            3,
        )

        limited_result = SimpleNamespace(
            **{
                **vars(result),
                "obbt_solver_failure_count": 0,
                "perspective_obbt_time_limit_count": 1,
            }
        )
        limited_row = benchmark_module._luo_row(limited_result)
        self.assertEqual(limited_row.status, "PASS")
        self.assertEqual(
            limited_row.cuts_by_family_dict["perspective_obbt_time_limit"],
            1,
        )

        feasibility_result = SimpleNamespace(
            **{
                **vars(result),
                "obbt_solver_failure_count": 0,
                "feasibility_no_good_cut_count": 2,
            }
        )
        feasibility_row = benchmark_module._luo_row(feasibility_result)
        self.assertEqual(
            feasibility_row.cuts_by_family_dict["feasibility_no_good"],
            2,
        )

        root_feasibility_result = SimpleNamespace(
            **{
                **vars(result),
                "root_feasibility_cut_enabled": True,
                "root_feasibility_cut_attempted_count": 3,
                "root_feasibility_cut_count": 2,
                "root_feasibility_cut_fallback_no_good_count": 1,
                "root_feasibility_cut_solver_failure_count": 0,
                "root_feasibility_cut_certificate_failure_count": 1,
                "root_feasibility_cut_time_limit_count": 0,
                "root_feasibility_cut_work_seconds": 0.4,
                "root_feasibility_cut_max_dual_objective_gap": 2e-7,
                "root_feasibility_cut_max_dual_relative_gap": 3e-8,
                "root_feasibility_cut_min_anchor_margin": 4e-4,
                "root_feasibility_cut_max_wall_seconds": 19.0,
                "root_feasibility_cut_attempts": (
                    SimpleNamespace(
                        scenario_name="load_0_1",
                        tap_vector=(0,),
                        root_solver_status="infeasible",
                        status="TIME_LIMIT",
                        failure_reason="root_feasibility_cut_wall_time_limit",
                        wall_seconds=18.5,
                        numerical_profile="default",
                        primal_slack=None,
                        dual_objective=None,
                        dual_objective_gap=None,
                        dual_relative_gap=None,
                        anchor_value=None,
                    ),
                ),
            }
        )
        root_feasibility_row = benchmark_module._luo_row(
            root_feasibility_result
        )
        self.assertEqual(
            root_feasibility_row.cuts_by_family_dict[
                "root_feasibility_cut_attempt"
            ],
            3,
        )
        self.assertEqual(
            root_feasibility_row.cuts_by_family_dict["root_feasibility_cut"],
            2,
        )
        self.assertEqual(root_feasibility_row.root_feasibility_cuts, 2)
        self.assertEqual(
            root_feasibility_row.root_feasibility_cut_min_anchor_margin,
            4e-4,
        )
        self.assertEqual(
            root_feasibility_row.root_feasibility_cut_max_wall_seconds,
            19.0,
        )
        attempt_record, = (
            root_feasibility_row.root_feasibility_cut_attempt_records
        )
        self.assertEqual(attempt_record["tap_vector"], (0,))
        self.assertEqual(attempt_record["status"], "TIME_LIMIT")
        self.assertEqual(
            attempt_record["failure_reason"],
            "root_feasibility_cut_wall_time_limit",
        )

    def test_luo_budgets_and_declared_epsilon_are_threaded(self):
        sentinel = object()
        for method in ("B3", "B5", "M"):
            with self.subTest(method=method):
                with (
                    patch.object(
                        benchmark_module,
                        "solve_matpower_luo_decomposition",
                        return_value=sentinel,
                    ) as solve_luo,
                    patch.object(benchmark_module, "_luo_row", return_value=sentinel),
                ):
                    row = benchmark_module._run_method(
                        method,
                        object(),
                        None,
                        0.0,
                        None,
                        None,
                        None,
                        False,
                        7,
                        0.9,
                        None,
                        luo_max_wall_seconds=43.0,
                        luo_relative_gap_tolerance=0.01,
                        oracle_ac_time_limit_seconds=17.0,
                        scenario_parallel_workers=4,
                        scenario_parallel_backend="spawn_process",
                        ac_solver_threads_per_worker=2,
                        perspective_obbt_wall_fraction=0.25,
                        root_feasibility_cut_max_wall_seconds=19.0,
                    )

                self.assertIs(row, sentinel)
                self.assertEqual(solve_luo.call_args.kwargs["max_wall_seconds"], 43.0)
                self.assertEqual(
                    solve_luo.call_args.kwargs["relative_gap_tolerance"],
                    1e-3 if method == "B3" else 0.01,
                )
                self.assertEqual(
                    solve_luo.call_args.kwargs["oracle_ac_time_limit_seconds"],
                    17.0,
                )
                self.assertEqual(solve_luo.call_args.kwargs["max_spatial_nodes"], 7)
                self.assertEqual(
                    solve_luo.call_args.kwargs["perspective_obbt_wall_fraction"],
                    0.25,
                )
                self.assertEqual(
                    solve_luo.call_args.kwargs["scenario_parallel_workers"],
                    4,
                )
                self.assertEqual(
                    solve_luo.call_args.kwargs["scenario_parallel_backend"],
                    "spawn_process",
                )
                self.assertEqual(
                    solve_luo.call_args.kwargs["ac_solver_threads_per_worker"],
                    2,
                )
                self.assertEqual(
                    solve_luo.call_args.kwargs[
                        "root_feasibility_cut_max_wall_seconds"
                    ],
                    19.0,
                )

    def test_luo_declared_epsilon_rejects_invalid_values(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        for value in (True, 0.0, -0.01, 1.01, float("nan")):
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ValueError,
                    "Luo relative gap tolerance",
                ):
                    run_pglib_publication_benchmark(
                        study,
                        methods=("B0",),
                        luo_relative_gap_tolerance=value,
                    )

    def test_comparison_core_budget_derives_stagewise_resource_caps(self):
        five_cores_two_scenarios = benchmark_module._comparison_resource_profile(
            active_scenario_count=2,
            comparison_core_budget=5,
            scenario_parallel_workers=1,
            scenario_parallel_backend="auto",
            ac_solver_threads_per_worker=1,
        )
        self.assertEqual(five_cores_two_scenarios.direct_misocp_threads, 5)
        self.assertEqual(five_cores_two_scenarios.direct_ac_workers, 2)
        self.assertEqual(five_cores_two_scenarios.direct_ac_backend, "spawn_process")
        self.assertEqual(five_cores_two_scenarios.direct_ac_threads_per_worker, 2)
        self.assertEqual(five_cores_two_scenarios.luo_workers, 2)
        self.assertEqual(five_cores_two_scenarios.luo_ac_threads_per_worker, 2)
        self.assertEqual(
            five_cores_two_scenarios.direct_maximum_concurrent_threads,
            5,
        )
        self.assertEqual(
            five_cores_two_scenarios.luo_maximum_concurrent_ac_threads,
            4,
        )

        two_cores_five_scenarios = benchmark_module._comparison_resource_profile(
            active_scenario_count=5,
            comparison_core_budget=2,
            scenario_parallel_workers=1,
            scenario_parallel_backend="auto",
            ac_solver_threads_per_worker=1,
        )
        self.assertEqual(two_cores_five_scenarios.direct_ac_workers, 2)
        self.assertEqual(two_cores_five_scenarios.direct_ac_threads_per_worker, 1)
        self.assertEqual(
            two_cores_five_scenarios.direct_maximum_concurrent_threads,
            2,
        )
        self.assertEqual(
            two_cores_five_scenarios.luo_maximum_concurrent_ac_threads,
            2,
        )

        manual_single_scenario = benchmark_module._comparison_resource_profile(
            active_scenario_count=1,
            comparison_core_budget=None,
            scenario_parallel_workers=4,
            scenario_parallel_backend="auto",
            ac_solver_threads_per_worker=2,
        )
        self.assertEqual(manual_single_scenario.luo_workers, 4)
        self.assertEqual(manual_single_scenario.luo_backend, "spawn_process")
        self.assertEqual(
            manual_single_scenario.luo_maximum_concurrent_ac_threads,
            2,
        )

        recycled_single_scenario = (
            benchmark_module._comparison_resource_profile(
                active_scenario_count=1,
                comparison_core_budget=4,
                scenario_parallel_workers=1,
                scenario_parallel_backend="auto",
                ac_solver_threads_per_worker=1,
                scenario_worker_max_tasks_per_child=4,
            )
        )
        self.assertEqual(recycled_single_scenario.luo_workers, 1)
        self.assertEqual(
            recycled_single_scenario.luo_backend,
            "spawn_process",
        )
        self.assertEqual(
            recycled_single_scenario.luo_ac_threads_per_worker,
            4,
        )

        with self.assertRaisesRegex(ValueError, "cannot be combined"):
            benchmark_module._comparison_resource_profile(
                active_scenario_count=2,
                comparison_core_budget=4,
                scenario_parallel_workers=2,
                scenario_parallel_backend="auto",
                ac_solver_threads_per_worker=1,
            )

    def test_comparison_core_budget_is_forwarded_to_b2_and_luo(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        ac_rows = tuple(
            SimpleNamespace(
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            )
            for _ in range(2)
        )
        direct = SimpleNamespace(
            **{
                **vars(self._direct_result()),
                "ac_result": ac_rows[0],
                "ac_results": ac_rows,
                "ac_oracle_calls": 2,
                "scenario_count": 2,
                "misocp_solver_threads": 5,
                "ac_parallel_workers_requested": 2,
                "ac_parallel_workers_effective": 2,
                "ac_parallel_backend": "spawn_process",
                "ac_solver_threads_per_worker": 2,
                "ac_recovery_batch_wall_seconds": 3.0,
                "ac_recovery_work_seconds": 5.0,
                "ac_recovery_concurrency_ratio": 5.0 / 3.0,
                "ac_parallel_worker_failure_count": 0,
            }
        )
        luo_row = replace(
            benchmark_module._ac_row(
                "B5",
                self._ac_result(),
                0.01,
                exhaustive=False,
                oracle_calls=2,
                cartesian_tap_vector_count=study.tap_vector_count,
            ),
            primary_solver_threads=2,
            parallel_stage="scenario_preprocessing_and_fixed_tap_oracles",
            scenario_parallel_workers_requested=2,
            scenario_parallel_workers_effective=2,
            scenario_parallel_backend="spawn_process",
            ac_solver_threads_per_worker=2,
        )
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=direct,
            ) as solve_direct,
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=object(),
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=luo_row),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2", "B5"),
                direct_use_pobbt=False,
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                comparison_core_budget=5,
                scenario_worker_max_tasks_per_child=4,
            )

        self.assertEqual(solve_direct.call_args.kwargs["misocp_solver_threads"], 5)
        self.assertEqual(solve_direct.call_args.kwargs["ac_parallel_workers"], 2)
        self.assertEqual(
            solve_direct.call_args.kwargs["ac_parallel_backend"],
            "spawn_process",
        )
        self.assertEqual(
            solve_direct.call_args.kwargs["ac_solver_threads_per_worker"],
            2,
        )
        self.assertEqual(solve_luo.call_args.kwargs["scenario_parallel_workers"], 2)
        self.assertEqual(
            solve_luo.call_args.kwargs["scenario_parallel_backend"],
            "spawn_process",
        )
        self.assertEqual(
            solve_luo.call_args.kwargs["ac_solver_threads_per_worker"],
            2,
        )
        self.assertEqual(
            solve_luo.call_args.kwargs[
                "scenario_worker_max_tasks_per_child"
            ],
            4,
        )
        self.assertEqual(
            dict(result.run_configuration)[
                "scenario_worker_max_tasks_per_child"
            ],
            4,
        )
        self.assertTrue(all(row.declared_core_budget == 5 for row in result.rows))
        configuration = result.run_configuration_dict
        self.assertEqual(configuration["comparison_core_budget"], 5)
        self.assertEqual(configuration["direct_misocp_solver_threads"], 5)
        self.assertEqual(configuration["direct_maximum_concurrent_solver_threads"], 5)
        self.assertEqual(configuration["maximum_concurrent_ac_solver_threads"], 4)
        self.assertEqual(
            configuration["scenario_parallel_stage_policy"],
            "scenario_preprocessing_and_fixed_tap_oracles",
        )

    def test_b2_only_never_materializes_truth_and_reports_partial_subset(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        with (
            patch.object(
                MatpowerPSTCase,
                "tap_vectors",
                side_effect=AssertionError("B2-only path materialized tap vectors"),
            ) as tap_vectors,
            patch.object(
                benchmark_module,
                "_timed_ac",
                return_value=(None, 0.0),
            ) as timed_ac,
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=self._direct_result(),
            ),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_use_pobbt=False,
            )

        record = json.loads(result.to_json())
        report = render_pglib_publication_benchmark_report(result)
        tap_vectors.assert_not_called()
        timed_ac.assert_not_called()
        self.assertEqual(result.rows[0].status, "PASS")
        self.assertEqual(result.status, "PARTIAL")
        self.assertIsNone(result.truth_tap_vector)
        self.assertIsNone(result.truth_objective)
        self.assertIsNone(record["truth_tap_vector"])
        self.assertIsNone(record["truth_objective"])
        self.assertIn("B2 is one factorized", report)
        self.assertIn("recovers AC only for its selected tap", report)
        self.assertNotIn("external B1 audit", report)
        self.assertNotIn("B5 retains", report)
        self.assertNotIn("M permits", report)
        self.assertNotIn("M was not requested", report)

    def test_b5_only_never_materializes_cartesian_truth(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        row = benchmark_module._ac_row(
            "B5",
            self._ac_result((0,)),
            0.01,
            exhaustive=False,
            oracle_calls=1,
            cartesian_tap_vector_count=study.tap_vector_count,
        )
        with (
            patch.object(
                MatpowerPSTCase,
                "tap_vectors",
                side_effect=AssertionError("B5-only path materialized tap vectors"),
            ) as tap_vectors,
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=object(),
            ),
            patch.object(benchmark_module, "_luo_row", return_value=row),
        ):
            result = run_pglib_publication_benchmark(study, methods=("B5",))

        tap_vectors.assert_not_called()
        self.assertEqual(tuple(item.method for item in result.rows), ("B5",))
        self.assertEqual(result.status, "PARTIAL")
        self.assertIsNone(result.truth_tap_vector)

    def test_b1_truth_without_algorithm_row_keeps_overall_status_partial(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        truth = self._ac_result()
        audit = build_pglib_ac_truth_audit((truth,))
        with (
            patch.object(
                benchmark_module,
                "_timed_ac",
                return_value=(None, 0.0),
            ) as timed_ac,
            patch.object(
                benchmark_module,
                "run_pglib_ac_truth_audit",
                return_value=audit,
            ) as exhaustive_truth,
        ):
            result = run_pglib_publication_benchmark(study, methods=("B1",))

        report = render_pglib_publication_benchmark_report(result)
        exhaustive_truth.assert_called_once()
        self.assertIs(exhaustive_truth.call_args.args[0], study)
        self.assertEqual(result.rows[0].status, "PASS")
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.truth_tap_vector, (-2,))
        self.assertIn("external B1 audit", report)
        self.assertNotIn("B2 is one", report)
        self.assertNotIn("B5 retains", report)
        self.assertNotIn("M permits", report)
        self.assertNotIn("M was not requested", report)
        timed_ac.assert_not_called()

    def test_b0_reuses_physical_zero_tap_incumbent_immutably(self):
        study = self._two_pst_study()
        baseline = self._precomputed_zero_ac(study)
        with patch.object(
            benchmark_module,
            "_timed_ac",
            side_effect=AssertionError("B0 repeated the placement AC solve"),
        ) as timed_ac:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B0",),
                precomputed_zero_tap_ac=baseline,
            )

        timed_ac.assert_not_called()
        self.assertEqual(baseline.ac_result.tap_vector, (0,))
        self.assertEqual(result.rows[0].tap_vector, (0, 0))
        self.assertEqual(result.rows[0].wall_seconds, baseline.ac_result.runtime_seconds)
        self.assertEqual(result.status, "PARTIAL")

        raw = baseline.ac_result
        for invalid, message in (
            (replace(baseline, ac_result=replace(raw, tap_vector=(1,))), "zero-tap"),
            (
                replace(
                    baseline,
                    ac_result=replace(raw, max_power_balance_residual_mva=1e-3),
                ),
                "physical audit",
            ),
            (
                replace(
                    baseline,
                    ac_result=replace(raw, max_limit_violation=float("nan")),
                ),
                "physical audit",
            ),
            (
                replace(baseline, ac_result=replace(raw, relative_gap=float("inf"))),
                "finite",
            ),
            (
                replace(baseline, ac_result=replace(raw, runtime_seconds=float("nan"))),
                "finite",
            ),
        ):
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    run_pglib_publication_benchmark(
                        study,
                        methods=("B0",),
                        precomputed_zero_tap_ac=invalid,
                    )

        with self.assertRaisesRegex(
            ValueError,
            "PrecomputedZeroTapAC provenance wrapper.*raw MatpowerACOPFResult",
        ):
            run_pglib_publication_benchmark(
                study,
                methods=("B0",),
                precomputed_zero_tap_ac=raw,
            )

    def test_b0_rejects_same_shaped_baseline_from_different_network_identity(self):
        study = self._two_pst_study()
        foreign_network = replace(
            study.network,
            name=f"{study.network.name}_foreign",
            source_sha256="f" * 64,
        )
        foreign_study = replace(study, network=foreign_network)
        baseline = self._precomputed_zero_ac(study)

        self.assertEqual(len(study.network.buses), len(foreign_network.buses))
        self.assertEqual(len(study.network.branches), len(foreign_network.branches))
        with self.assertRaisesRegex(ValueError, "provenance.*does not match"):
            run_pglib_publication_benchmark(
                foreign_study,
                methods=("B0",),
                precomputed_zero_tap_ac=baseline,
            )

    def test_precomputed_b0_is_never_reused_as_b1_truth(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        baseline = replace(
            self._precomputed_zero_ac(study),
            network_name="foreign_baseline_that_b1_must_ignore",
        )
        truth = self._ac_result((-2,))
        audit = build_pglib_ac_truth_audit((truth,))
        with patch.object(
            benchmark_module,
            "run_pglib_ac_truth_audit",
            return_value=audit,
        ) as exhaustive_truth:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                precomputed_zero_tap_ac=baseline,
            )

        exhaustive_truth.assert_called_once()
        self.assertIs(exhaustive_truth.call_args.args[0], study)
        self.assertEqual(result.truth_tap_vector, (-2,))
        self.assertEqual(result.rows[0].tap_vector, (-2,))

    def test_precomputed_b1_bypasses_enumeration_and_preserves_truth_cost(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        reference = self._precomputed_truth(study)
        with patch.object(
            benchmark_module,
            "run_pglib_ac_truth_audit",
            side_effect=AssertionError("precomputed B1 repeated exhaustive AC"),
        ) as exhaustive_truth:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                precomputed_truth_audit=reference,
                record_truth_tap_audit=True,
            )

        exhaustive_truth.assert_not_called()
        row, = result.rows
        self.assertEqual(result.truth_tap_vector, (2,))
        self.assertEqual(result.truth_objective, 100.0)
        self.assertEqual(row.tap_vector, (2,))
        self.assertEqual(row.scenario_oracle_calls, 3)
        self.assertEqual(row.wall_seconds, 9.0)
        self.assertIs(result.truth_tap_audit, reference.audit)

    def test_precomputed_robust_b1_bypasses_live_scenario_enumeration(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        reference = self._precomputed_robust_truth(study)
        with patch.object(
            benchmark_module,
            "run_pglib_robust_ac_audit",
            side_effect=AssertionError("precomputed robust B1 repeated AC"),
        ) as exhaustive_truth:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
                precomputed_truth_audit=reference,
                record_truth_tap_audit=True,
            )

        exhaustive_truth.assert_not_called()
        row, = result.rows
        self.assertEqual(result.truth_tap_vector, (2,))
        self.assertEqual(row.status, "PASS")
        self.assertEqual(row.scenario_oracle_calls, 6)
        self.assertIs(result.truth_tap_audit, reference.audit)

        with self.assertRaisesRegex(ValueError, "ambiguity radius"):
            run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.1,
                precomputed_truth_audit=reference,
            )

    def test_precomputed_b1_rejects_wrong_identity_domain_and_claim(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        reference = self._precomputed_truth(study)
        invalid_references = (
            (replace(reference, network_name="foreign"), "network"),
            (replace(reference, source_sha256="f" * 64), "network"),
            (replace(reference, pst_branch_indices=(0,)), "PST branches"),
            (replace(reference, tap_domains=((-1, 0, 1),)), "tap domains"),
            (replace(reference, tap_steps_deg=(2.0,)), "tap steps"),
            (replace(reference, tap_cost=1.0), "tap cost"),
            (replace(reference, claim_scope="UNVERIFIED"), "claim scope"),
            (
                replace(reference, audit=replace(reference.audit, status="PARTIAL")),
                "strict PASS",
            ),
        )

        for invalid, message in invalid_references:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    run_pglib_publication_benchmark(
                        study,
                        methods=("B1",),
                        precomputed_truth_audit=invalid,
                    )

        with self.assertRaisesRegex(
            ValueError,
            "PrecomputedPGLibTruthAudit provenance wrapper",
        ):
            run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                precomputed_truth_audit=reference.audit,
            )

    def test_precomputed_b1_rejects_live_truth_budget_overrides(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        reference = self._precomputed_truth(study)
        for kwargs in (
            {"truth_ac_time_limit_seconds": 17.0},
            {"truth_global_gap_tolerance": 1e-3},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaisesRegex(
                    ValueError,
                    "precomputed B1 truth.*live truth-audit",
                ):
                    run_pglib_publication_benchmark(
                        study,
                        methods=("B1",),
                        precomputed_truth_audit=reference,
                        **kwargs,
                    )

    def test_precomputed_b1_rejects_internally_inconsistent_audit(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        reference = self._precomputed_truth(study)
        winner_corrupted = tuple(
            replace(result, max_power_balance_residual_mva=1e-3)
            if result.tap_vector == (2,)
            else result
            for result in reference.audit.results
        )
        invalid_audits = (
            replace(reference.audit, certified_truth_tap_vector=(999,)),
            replace(reference.audit, results=winner_corrupted),
        )

        for audit in invalid_audits:
            with self.subTest(certified_tap=audit.certified_truth_tap_vector):
                with self.assertRaisesRegex(ValueError, "internally inconsistent"):
                    run_pglib_publication_benchmark(
                        study,
                        methods=("B1",),
                        precomputed_truth_audit=replace(reference, audit=audit),
                    )

    def test_precomputed_b1_accepts_loader_wall_time_rounding_tolerance(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        reference = self._precomputed_truth(study)
        rounded = replace(
            reference,
            audit=replace(
                reference.audit,
                wall_seconds=reference.audit.wall_seconds + 5e-7,
            ),
        )

        result = run_pglib_publication_benchmark(
            study,
            methods=("B1",),
            precomputed_truth_audit=rounded,
        )

        self.assertEqual(result.rows[0].status, "PASS")
        self.assertAlmostEqual(result.rows[0].wall_seconds, 9.0000005)

    def test_budgeted_b1_withholds_truth_and_records_per_tap_global_bounds(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        ac_results = (
            self._truth_result((-2,), 90.0, 75.0),
            self._truth_result((0,), 100.0, 79.0),
            self._truth_result((2,), 80.0, 70.0),
        )
        with patch.object(
            benchmark_module,
            "solve_fixed_tap_acopf",
            side_effect=ac_results,
        ) as solve_ac:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                truth_ac_time_limit_seconds=17.0,
                truth_global_gap_tolerance=1e-6,
                record_truth_tap_audit=True,
                comparison_core_budget=4,
            )

        row, = result.rows
        self.assertEqual(solve_ac.call_count, 3)
        self.assertTrue(
            all(
                call.kwargs["time_limit_seconds"] == 17.0
                for call in solve_ac.call_args_list
            )
        )
        self.assertTrue(
            all(
                call.kwargs["solve_options"].threads == 4
                for call in solve_ac.call_args_list
            )
        )
        self.assertEqual(result.status, "PARTIAL")
        self.assertIsNone(result.truth_tap_vector)
        self.assertIsNone(result.truth_objective)
        self.assertEqual(row.status, "PARTIAL")
        self.assertEqual(row.tap_vector, (2,))
        self.assertEqual(row.upper_bound, 80.0)
        self.assertEqual(row.lower_bound, 70.0)
        self.assertEqual(row.gap_percent, 12.5)
        self.assertEqual(row.termination_reason, "global_gap_open")
        self.assertEqual(row.primary_solver_threads, 4)
        self.assertEqual(row.ac_solver_threads_per_worker, 4)
        record = json.loads(result.to_json())
        self.assertEqual(record["truth_tap_audit"]["status"], "PARTIAL")
        self.assertEqual(len(record["truth_tap_audit"]["tap_rows"]), 3)

    def test_epsilon_closed_b1_with_unresolved_rival_withholds_truth_end_to_end(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        ac_results = (
            self._truth_result((-2,), 100.02, 99.95),
            self._truth_result((0,), 100.03, 100.01),
            self._truth_result((2,), 100.0, 99.96),
        )
        with patch.object(
            benchmark_module,
            "solve_fixed_tap_acopf",
            side_effect=ac_results,
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                truth_ac_time_limit_seconds=17.0,
                truth_global_gap_tolerance=1e-3,
                record_truth_tap_audit=True,
            )

        row, = result.rows
        audit = result.truth_tap_audit
        self.assertIsNotNone(audit)
        self.assertTrue(audit.objective_gap_closed)
        self.assertFalse(audit.tap_identity_certified)
        self.assertEqual(audit.surviving_tap_vectors, ((-2,), (2,)))
        self.assertEqual(result.status, "PARTIAL")
        self.assertIsNone(result.truth_tap_vector)
        self.assertIsNone(result.truth_objective)
        self.assertEqual(row.status, "PARTIAL")
        self.assertEqual(row.termination_reason, "tap_identity_open")
        record = json.loads(result.to_json())
        self.assertIsNone(record["truth_tap_vector"])
        self.assertTrue(record["truth_tap_audit"]["objective_gap_closed"])
        self.assertFalse(record["truth_tap_audit"]["tap_identity_certified"])

    def test_default_b1_does_not_add_truth_audit_schema_to_old_artifacts(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        ac_results = tuple(
            self._truth_result((tap,), 100.0 + tap, 100.0 + tap)
            for tap in (-2, 0, 2)
        )
        with patch.object(
            benchmark_module,
            "solve_fixed_tap_acopf",
            side_effect=ac_results,
        ):
            result = run_pglib_publication_benchmark(study, methods=("B1",))

        self.assertNotIn("truth_tap_audit", json.loads(result.to_json()))
        self.assertEqual(result.rows[0].termination_reason, "NOT_APPLICABLE")

    def test_b0_b2_pilot_without_b1_remains_partial(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        baseline = self._precomputed_zero_ac(study)
        with (
            patch.object(
                benchmark_module,
                "_timed_ac",
                side_effect=AssertionError("pilot repeated the placement AC solve"),
            ),
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=self._direct_result(),
            ),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B0", "B2"),
                direct_use_pobbt=False,
                precomputed_zero_tap_ac=baseline,
            )

        self.assertEqual(tuple(row.method for row in result.rows), ("B0", "B2"))
        self.assertEqual(result.status, "PARTIAL")
        self.assertIsNone(result.truth_tap_vector)
        self.assertIsNone(result.truth_objective)

    def test_direct_solver_and_ac_budgets_are_threaded_separately(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        cases = (
            (None, None, 300.0, 60.0),
            (17.5, None, 17.5, 60.0),
            (17.5, 6.5, 17.5, 6.5),
        )
        for requested, ac_requested, expected, ac_expected in cases:
            kwargs = {}
            if requested is not None:
                kwargs["direct_time_limit_seconds"] = requested
            if ac_requested is not None:
                kwargs["direct_ac_time_limit_seconds"] = ac_requested
            with self.subTest(requested=requested, ac_requested=ac_requested):
                with patch.object(
                    benchmark_module,
                    "solve_matpower_direct_disjunction",
                    return_value=self._direct_result(),
                ) as direct_solve:
                    result = run_pglib_publication_benchmark(
                        study,
                        methods=("B2",),
                        direct_use_pobbt=False,
                        **kwargs,
                    )

                self.assertEqual(result.status, "PARTIAL")
                self.assertEqual(
                    direct_solve.call_args.kwargs["time_limit_seconds"],
                    expected,
                )
                self.assertEqual(
                    direct_solve.call_args.kwargs["ac_time_limit_seconds"],
                    ac_expected,
                )
                self.assertEqual(
                    result.run_configuration_dict["direct_time_limit_seconds"],
                    expected,
                )
                self.assertEqual(
                    result.run_configuration_dict[
                        "direct_ac_time_limit_seconds"
                    ],
                    ac_expected,
                )

    def test_direct_requested_gap_is_threaded_to_solver_and_artifact(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        with patch.object(
            benchmark_module,
            "solve_matpower_direct_disjunction",
            return_value=self._direct_result(),
        ) as direct_solve:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_use_pobbt=False,
                direct_relative_gap_tolerance=0.01,
            )

        self.assertEqual(
            direct_solve.call_args.kwargs["relative_gap_tolerance"],
            0.01,
        )
        self.assertEqual(
            result.run_configuration_dict["direct_relative_gap_tolerance"],
            0.01,
        )

    def test_direct_log_and_registered_bound_stop_are_threaded(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        with patch.object(
            benchmark_module,
            "solve_matpower_direct_disjunction",
            return_value=self._direct_result(),
        ) as direct_solve:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_use_pobbt=False,
                direct_solver_log_path="diagnostic.log",
                direct_best_bound_stop=14_500.0,
                direct_numeric_focus=3,
            )

        self.assertEqual(
            direct_solve.call_args.kwargs["solver_log_path"],
            "diagnostic.log",
        )
        self.assertEqual(
            direct_solve.call_args.kwargs["best_bound_stop"],
            14_500.0,
        )
        self.assertEqual(
            result.run_configuration_dict["direct_solver_log_path"],
            "diagnostic.log",
        )
        self.assertEqual(
            result.run_configuration_dict["direct_best_bound_stop"],
            14_500.0,
        )
        self.assertEqual(
            direct_solve.call_args.kwargs["numeric_focus"],
            3,
        )
        self.assertEqual(
            result.run_configuration_dict["direct_numeric_focus"],
            3,
        )

    def test_invalid_direct_requested_gap_is_rejected(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        for value in (True, -1e-3, float("inf"), 1.1):
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ValueError,
                    "direct relative gap tolerance",
                ):
                    run_pglib_publication_benchmark(
                        study,
                        methods=("B2",),
                        direct_use_pobbt=False,
                        direct_relative_gap_tolerance=value,
                    )

    def test_multiscenario_configuration_is_shared_by_b2_and_luo(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        ac_rows = tuple(
            SimpleNamespace(
                max_power_balance_residual_mva=value,
                max_limit_violation=value / 10.0,
            )
            for value in (1e-8, 2e-8)
        )
        direct = SimpleNamespace(
            **{
                **vars(self._direct_result()),
                "ac_result": ac_rows[0],
                "ac_results": ac_rows,
                "ac_oracle_calls": 2,
                "scenario_count": 2,
            }
        )
        luo_row = benchmark_module._ac_row(
            "B5",
            self._ac_result(),
            0.01,
            exhaustive=False,
            oracle_calls=2,
            cartesian_tap_vector_count=study.tap_vector_count,
        )
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=direct,
            ) as solve_direct,
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=object(),
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=luo_row),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2", "B5"),
                direct_use_pobbt=False,
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.7, 0.3),
                total_variation_radius=0.2,
            )

        expected = {
            "scenario_load_multipliers": (0.95, 1.05),
            "nominal_probabilities": (0.7, 0.3),
            "total_variation_radius": 0.2,
        }
        for key, value in expected.items():
            with self.subTest(solver="B2", parameter=key):
                self.assertEqual(solve_direct.call_args.kwargs[key], value)
            with self.subTest(solver="B5", parameter=key):
                self.assertEqual(solve_luo.call_args.kwargs[key], value)
        direct_row = result.rows[0]
        self.assertEqual(direct_row.scenario_oracle_calls, 2)
        self.assertEqual(direct_row.perspective_local_copy_count, 24)
        self.assertEqual(direct_row.ac_balance_residual, 2e-8)
        configuration = result.run_configuration_dict
        self.assertEqual(configuration["scenario_count_declared"], 2)
        self.assertEqual(configuration["scenario_count_active"], 2)
        self.assertEqual(
            json.loads(configuration["scenario_load_multipliers_json"]),
            [0.95, 1.05],
        )
        self.assertEqual(
            json.loads(configuration["nominal_probabilities_json"]),
            [0.7, 0.3],
        )
        self.assertEqual(configuration["total_variation_radius"], 0.2)
        self.assertEqual(
            configuration["total_variation_radius_convention"],
            "l1_probability_distance",
        )
        self.assertIn(
            "selected tap in each active AC scenario",
            render_pglib_publication_benchmark_report(result),
        )

    def test_bus_profile_manifest_is_shared_by_b2_and_luo(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        scenario_set = build_spatial_load_scenario_set(
            study,
            role="INTEGRATION",
            config=SpatialLoadGeneratorConfig(
                scenario_count=2,
                seed=20260716,
            ),
        )
        direct = SimpleNamespace(
            **{
                **vars(self._direct_result()),
                "ac_oracle_calls": 2,
                "scenario_count": 2,
            }
        )
        luo_row = benchmark_module._ac_row(
            "B5",
            self._ac_result(),
            0.01,
            exhaustive=False,
            oracle_calls=2,
            cartesian_tap_vector_count=study.tap_vector_count,
        )
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=direct,
            ) as solve_direct,
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=object(),
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=luo_row),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2", "B5"),
                direct_use_pobbt=False,
                load_scenario_set=scenario_set,
                total_variation_radius=0.2,
            )

        for solver_call in (solve_direct.call_args, solve_luo.call_args):
            self.assertIs(
                solver_call.kwargs["load_scenario_set"],
                scenario_set,
            )
            self.assertEqual(
                solver_call.kwargs["total_variation_radius"],
                0.2,
            )
            self.assertNotIn(
                "scenario_load_multipliers",
                solver_call.kwargs,
            )
            self.assertNotIn("nominal_probabilities", solver_call.kwargs)
        configuration = result.run_configuration_dict
        self.assertEqual(configuration["scenario_definition_kind"], "bus_profile")
        self.assertEqual(
            configuration["scenario_set_fingerprint"],
            scenario_set.fingerprint,
        )
        self.assertEqual(
            json.loads(configuration["scenario_names_json"]),
            list(scenario_set.scenario_names),
        )
        self.assertEqual(
            json.loads(configuration["scenario_factor_hashes_json"]),
            [scenario.factor_sha256 for scenario in scenario_set.scenarios],
        )

    def test_bus_profile_manifest_is_shared_by_b0_and_b1_ac_audits(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        scenario_set = build_spatial_load_scenario_set(
            study,
            role="INTEGRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=41),
        )
        common = {
            "scenario_names": scenario_set.scenario_names,
            "scenario_load_multipliers": (
                scenario_set.aggregate_load_multipliers
            ),
            "nominal_probabilities": scenario_set.nominal_probabilities,
            "total_variation_radius": 0.2,
        }
        baseline = build_pglib_robust_ac_audit(
            ((
                self._truth_result((0,), 20.0, 20.0),
                self._truth_result((0,), 21.0, 21.0),
            ),),
            audit_kind="BASELINE",
            budget_policy="SHARED_TOTAL",
            **common,
        )
        truth = build_pglib_robust_ac_audit(
            (
                (
                    self._truth_result((-2,), 10.0, 10.0),
                    self._truth_result((-2,), 11.0, 11.0),
                ),
                (
                    self._truth_result((0,), 20.0, 20.0),
                    self._truth_result((0,), 21.0, 21.0),
                ),
                (
                    self._truth_result((2,), 30.0, 30.0),
                    self._truth_result((2,), 31.0, 31.0),
                ),
            ),
            audit_kind="TRUTH",
            budget_policy="PER_TAP_SCENARIO",
            **common,
        )
        with patch.object(
            benchmark_module,
            "run_pglib_robust_ac_audit",
            side_effect=(baseline, truth),
        ) as run_robust:
            result = run_pglib_publication_benchmark(
                study,
                methods=("B0", "B1"),
                load_scenario_set=scenario_set,
                total_variation_radius=0.2,
                record_truth_tap_audit=True,
            )

        self.assertEqual(tuple(row.status for row in result.rows), ("PASS", "PASS"))
        self.assertEqual(run_robust.call_count, 2)
        for robust_call in run_robust.call_args_list:
            self.assertEqual(robust_call.args[0], scenario_set.studies)
            self.assertEqual(
                robust_call.kwargs["scenario_names"],
                scenario_set.scenario_names,
            )
            self.assertEqual(
                robust_call.kwargs["scenario_load_multipliers"],
                scenario_set.aggregate_load_multipliers,
            )

    def test_multiscenario_b0_uses_the_same_robust_objective(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        robust_audit = build_pglib_robust_ac_audit(
            ((self._ac_result((0,)), self._truth_result((0,), 120.0, 120.0)),),
            scenario_names=("load_0_0.95", "load_1_1.05"),
            scenario_load_multipliers=(0.95, 1.05),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.4,
            audit_kind="BASELINE",
            budget_policy="SHARED_TOTAL",
        )
        with (
            patch.object(
                benchmark_module,
                "run_pglib_robust_ac_audit",
                return_value=robust_audit,
            ) as run_robust,
            patch.object(
                benchmark_module,
                "_timed_ac",
                side_effect=AssertionError("multi-scenario B0 used deterministic AC"),
            ),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B0",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.4,
                baseline_ac_time_limit_seconds=12.0,
            )

        row, = result.rows
        self.assertEqual(row.status, "PASS")
        self.assertEqual(row.tap_vector, (0,))
        self.assertEqual(row.objective, 114.0)
        self.assertEqual(row.lower_bound, 114.0)
        self.assertEqual(row.scenario_oracle_calls, 2)
        self.assertEqual(row.unique_tap_vectors_evaluated, 1)
        self.assertEqual(
            result.run_configuration_dict["baseline_ac_time_limit_seconds"],
            12.0,
        )
        self.assertEqual(
            result.run_configuration_dict["baseline_ac_time_limit_scope"],
            "shared_total",
        )
        record = json.loads(result.to_json())
        self.assertEqual(
            record["zero_tap_scenario_audit"]["audit_kind"],
            "BASELINE",
        )
        self.assertEqual(
            run_robust.call_args.kwargs["budget_policy"],
            "SHARED_TOTAL",
        )
        scenario_studies = run_robust.call_args.args[0]
        self.assertAlmostEqual(
            sum(bus.pd_mw for bus in scenario_studies[0].network.buses),
            0.95 * sum(bus.pd_mw for bus in study.network.buses),
        )

    def test_multiscenario_b1_certifies_robust_nonzero_tap_truth(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        robust_audit = build_pglib_robust_ac_audit(
            (
                (
                    self._truth_result((-2,), 16.0, 16.0),
                    self._truth_result((-2,), 16.0, 16.0),
                ),
                (
                    self._truth_result((0,), 10.0, 10.0),
                    self._truth_result((0,), 20.0, 20.0),
                ),
                (
                    self._truth_result((2,), 18.0, 18.0),
                    self._truth_result((2,), 18.0, 18.0),
                ),
            ),
            scenario_names=("load_0_0.95", "load_1_1.05"),
            scenario_load_multipliers=(0.95, 1.05),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.4,
            audit_kind="TRUTH",
            budget_policy="PER_TAP_SCENARIO",
        )
        with (
            patch.object(
                benchmark_module,
                "run_pglib_robust_ac_audit",
                return_value=robust_audit,
            ) as run_robust,
            patch.object(
                benchmark_module,
                "run_pglib_ac_truth_audit",
                side_effect=AssertionError("multi-scenario B1 used deterministic truth"),
            ),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.4,
                truth_ac_time_limit_seconds=7.0,
                truth_ac_parallel_workers=4,
                truth_ac_parallel_backend="spawn_process",
                truth_ac_solver_threads_per_worker=1,
                record_truth_tap_audit=True,
            )

        row, = result.rows
        self.assertEqual(row.status, "PASS")
        self.assertEqual(row.tap_vector, (-2,))
        self.assertEqual(row.objective, 16.0)
        self.assertEqual(row.lower_bound, 16.0)
        self.assertEqual(row.scenario_oracle_calls, 6)
        self.assertEqual(result.truth_tap_vector, (-2,))
        self.assertEqual(result.truth_objective, 16.0)
        self.assertEqual(
            run_robust.call_args.kwargs["budget_policy"],
            "PER_TAP_SCENARIO",
        )
        self.assertEqual(run_robust.call_args.kwargs["parallel_workers"], 4)
        self.assertEqual(
            run_robust.call_args.kwargs["parallel_backend"],
            "spawn_process",
        )
        self.assertEqual(
            run_robust.call_args.kwargs["solver_threads_per_worker"],
            1,
        )
        configuration = result.run_configuration_dict
        self.assertEqual(configuration["truth_ac_time_limit_seconds"], 7.0)
        self.assertEqual(
            configuration["truth_ac_time_limit_scope"],
            "per_tap_scenario",
        )
        self.assertEqual(configuration["truth_global_gap_tolerance"], 1e-6)
        self.assertEqual(
            configuration["truth_tap_separation_tolerance"],
            1e-6,
        )
        self.assertEqual(configuration["record_truth_tap_audit"], "true")
        self.assertEqual(configuration["truth_ac_parallel_workers"], 4)
        self.assertEqual(
            configuration["truth_ac_parallel_backend"],
            "spawn_process",
        )
        record = json.loads(result.to_json())
        self.assertEqual(record["truth_tap_audit"]["audit_kind"], "TRUTH")
        self.assertIn(
            "Robust B1 Tap Truth Audit",
            render_pglib_publication_benchmark_report(result),
        )

    def test_multiscenario_precomputed_deterministic_ac_is_rejected(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))

        with self.assertRaisesRegex(ValueError, "precomputed deterministic"):
            run_pglib_publication_benchmark(
                study,
                methods=("B0",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                precomputed_zero_tap_ac=self._precomputed_zero_ac(study),
            )
        with self.assertRaisesRegex(ValueError, "precomputed deterministic"):
            run_pglib_publication_benchmark(
                study,
                methods=("B1",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                precomputed_truth_audit=self._precomputed_truth(study),
            )

    def test_multiscenario_b2_builds_scenario_specific_pobbt_pools(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        pools = (
            SimpleNamespace(
                cuts=("low-cut",),
                anchor_count=3,
                solver_failure_count=0,
                time_limit_reached=False,
            ),
            SimpleNamespace(
                cuts=("high-cut",),
                anchor_count=4,
                solver_failure_count=1,
                time_limit_reached=False,
            ),
        )
        direct = SimpleNamespace(
            **{
                **vars(self._direct_result()),
                "ac_oracle_calls": 2,
                "scenario_count": 2,
            }
        )
        with (
            patch.object(
                benchmark_module,
                "build_matpower_perspective_obbt_pool",
                side_effect=pools,
            ) as build_pool,
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=direct,
            ) as solve_direct,
            patch.object(
                benchmark_module.time,
                "perf_counter",
                side_effect=(100.0, 100.0, 102.0, 104.0),
            ),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                scenario_load_multipliers=(0.95, 1.05),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
                direct_pobbt_time_limit_seconds=12.0,
                perspective_anchor_interaction_order=2,
            )

        self.assertEqual(build_pool.call_count, 2)
        first_call, second_call = build_pool.call_args_list
        self.assertEqual(first_call.kwargs["anchor_interaction_order"], 2)
        self.assertEqual(second_call.kwargs["anchor_interaction_order"], 2)
        self.assertEqual(first_call.kwargs["parallel_workers"], 1)
        self.assertEqual(second_call.kwargs["parallel_workers"], 1)
        self.assertEqual(first_call.kwargs["max_wall_seconds"], 6.0)
        self.assertEqual(second_call.kwargs["max_wall_seconds"], 10.0)
        self.assertAlmostEqual(
            sum(bus.pd_mw for bus in first_call.args[0].network.buses),
            0.95 * sum(bus.pd_mw for bus in study.network.buses),
        )
        self.assertAlmostEqual(
            sum(bus.pd_mw for bus in second_call.args[0].network.buses),
            1.05 * sum(bus.pd_mw for bus in study.network.buses),
        )
        self.assertEqual(
            solve_direct.call_args.kwargs["scenario_parametric_obbt_cuts"],
            (("low-cut",), ("high-cut",)),
        )
        self.assertNotIn("parametric_obbt_cuts", solve_direct.call_args.kwargs)
        row, = result.rows
        self.assertEqual(row.status, "PARTIAL")
        self.assertEqual(row.perspective_anchor_count, 7)
        self.assertEqual(
            row.cuts_by_family_dict["perspective_obbt_solver_failure"],
            1,
        )
        self.assertEqual(row.wall_seconds, 4.01)

    def test_perspective_obbt_failures_are_visible_and_conservative(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        pool = SimpleNamespace(
            cuts=(),
            anchor_count=4,
            solver_failure_count=2,
            time_limit_reached=False,
        )
        with (
            patch.object(
                benchmark_module,
                "build_matpower_perspective_obbt_pool",
                return_value=pool,
            ),
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=self._direct_result(),
            ),
            patch.object(
                benchmark_module.time,
                "perf_counter",
                side_effect=(10.0, 12.5),
            ),
        ):
            result = run_pglib_publication_benchmark(study, methods=("B2",))

        row, = result.rows
        record = json.loads(result.to_json())
        report = render_pglib_publication_benchmark_report(result)
        self.assertEqual(row.status, "PARTIAL")
        self.assertEqual(row.wall_seconds, 2.51)
        self.assertEqual(
            row.cuts_by_family_dict["perspective_obbt_solver_failure"],
            2,
        )
        self.assertEqual(
            record["rows"][0]["cuts_by_family"][
                "perspective_obbt_solver_failure"
            ],
            2,
        )
        self.assertIn("OBBT failures", report)
        self.assertIn("| 0 | 2 | 0 | 2.510 |", report)

    def test_direct_perspective_obbt_wall_limit_is_threaded_and_visible(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        pool = SimpleNamespace(
            cuts=(),
            anchor_count=4,
            solver_failure_count=0,
            time_limit_reached=True,
        )
        with (
            patch.object(
                benchmark_module,
                "build_matpower_perspective_obbt_pool",
                return_value=pool,
            ) as build_pool,
            patch.object(
                benchmark_module,
                "solve_matpower_direct_disjunction",
                return_value=self._direct_result(),
            ),
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_pobbt_time_limit_seconds=13.0,
            )

        row, = result.rows
        report = render_pglib_publication_benchmark_report(result)
        self.assertEqual(build_pool.call_args.kwargs["max_wall_seconds"], 13.0)
        self.assertEqual(build_pool.call_args.kwargs["parallel_workers"], 1)
        self.assertEqual(row.status, "PARTIAL")
        self.assertEqual(
            row.cuts_by_family_dict["perspective_obbt_time_limit"],
            1,
        )
        self.assertEqual(
            result.run_configuration_dict["direct_pobbt_time_limit_seconds"],
            13.0,
        )
        self.assertIn("pOBBT limited", report)
        comparator_lines = tuple(
            line for line in report.splitlines() if line.startswith("| ")
        )[:3]
        self.assertEqual(
            len({line.count("|") for line in comparator_lines}),
            1,
        )

    def test_nonfinite_failed_ac_metrics_serialize_as_strict_json_nulls(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        direct = SimpleNamespace(
            **{
                **vars(self._direct_result()),
                "status": "PARTIAL",
                "ac_upper_bound": float("inf"),
                "relative_gap": float("nan"),
                "ac_result": SimpleNamespace(
                    max_power_balance_residual_mva=float("inf"),
                    max_limit_violation=float("inf"),
                ),
            }
        )
        with patch.object(
            benchmark_module,
            "solve_matpower_direct_disjunction",
            return_value=direct,
        ):
            result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_use_pobbt=False,
            )

        raw = result.to_json()
        record = json.loads(
            raw,
            parse_constant=lambda value: self.fail(
                f"non-standard JSON constant: {value}"
            ),
        )
        row = record["rows"][0]
        self.assertIsNone(row["objective"])
        self.assertIsNone(row["upper_bound"])
        self.assertIsNone(row["gap_percent"])
        self.assertIsNone(row["ac_balance_residual"])
        self.assertIsNone(row["max_limit_violation"])
        report = render_pglib_publication_benchmark_report(result)
        self.assertIn("| NA | 99.000000 | NA | NA | NA |", report)

    def test_run_configuration_records_b2_budgets_and_optional_metadata(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        with patch.object(
            benchmark_module,
            "solve_matpower_direct_disjunction",
            return_value=self._direct_result(),
        ):
            default_result = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_use_pobbt=False,
            )
            configured = run_pglib_publication_benchmark(
                study,
                methods=("B2",),
                direct_use_pobbt=False,
                run_configuration={
                    "placement_reference_artifact": "pilot.json",
                    "placement_reference_sha256": "a" * 64,
                    "luo_max_wall_seconds": 1800.0,
                    "oracle_ac_time_limit_seconds": 300.0,
                    "max_spatial_nodes_requested": 31,
                    "effective_main_loop_max_spatial_nodes_by_method": '{"B5":1}',
                    "effective_certificate_max_spatial_nodes_by_method": (
                        '{"B4":31,"M":31}'
                    ),
                },
            )

        default_record = json.loads(default_result.to_json())
        default_report = render_pglib_publication_benchmark_report(default_result)
        record = json.loads(configured.to_json())
        report = render_pglib_publication_benchmark_report(configured)
        roundtrip = replace(
            configured,
            run_configuration=tuple(record["run_configuration"].items()),
        )
        self.assertEqual(
            default_record["run_configuration"],
            {
                "direct_ac_parallel_backend": "sequential",
                "direct_ac_parallel_workers": 1,
                "direct_ac_solver_threads_per_worker": 1,
                "direct_ac_time_limit_seconds": 60.0,
                "direct_maximum_concurrent_solver_threads": 1,
                "direct_misocp_solver_threads": 1,
                "direct_relative_gap_tolerance": 1e-6,
                "direct_time_limit_seconds": 300.0,
                "perspective_anchor_interaction_order": 1,
            },
        )
        self.assertIn("## Run Configuration", default_report)
        self.assertIn("direct_ac_time_limit_seconds: `60.0`", default_report)
        self.assertEqual(
            record["run_configuration"]["max_spatial_nodes_requested"],
            31,
        )
        self.assertEqual(
            record["run_configuration"][
                "effective_main_loop_max_spatial_nodes_by_method"
            ],
            '{"B5":1}',
        )
        self.assertEqual(
            record["run_configuration"][
                "effective_certificate_max_spatial_nodes_by_method"
            ],
            '{"B4":31,"M":31}',
        )
        self.assertEqual(
            record["run_configuration"]["placement_reference_sha256"],
            "a" * 64,
        )
        self.assertIn("## Run Configuration", report)
        self.assertIn("placement_reference_artifact: `pilot.json`", report)
        self.assertIn("oracle_ac_time_limit_seconds: `300.0`", report)
        self.assertIn(
            'effective_main_loop_max_spatial_nodes_by_method: `{"B5":1}`',
            report,
        )
        self.assertIn(
            "effective_certificate_max_spatial_nodes_by_method: "
            '`{"B4":31,"M":31}`',
            report,
        )
        self.assertEqual(json.loads(roundtrip.to_json()), record)


if __name__ == "__main__":
    unittest.main()
