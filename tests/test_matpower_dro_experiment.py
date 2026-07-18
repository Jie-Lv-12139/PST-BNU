import json
import math
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from pst_decomp.matpower_dro_experiment import (
    DROTrainingSolverConfiguration,
    MatpowerDROExperimentCheckpoint,
    render_matpower_dro_experiment_report,
    run_matpower_dro_experiment,
)
from pst_decomp.matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_batches,
    build_spatial_load_scenario_set,
)
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study


def _luo_result(tap_vector):
    return SimpleNamespace(
        status="PASS",
        strict_luo_status="PASS",
        integrated_kocuk_luo_status="PASS",
        best_tap_vector=tap_vector,
        lower_bound=99.0,
        upper_bound=100.0,
        relative_gap=0.01,
        master_iteration_count=1,
        oracles=(object(),),
        spatial_node_count=1,
        wall_seconds=0.1,
    )


def _ac_result(status, objective):
    feasible = math.isfinite(objective)
    return SimpleNamespace(
        status=status,
        objective=objective,
        lower_bound=objective if feasible else -math.inf,
        relative_gap=0.0 if feasible else math.inf,
        runtime_seconds=0.01,
        max_power_balance_residual_mva=0.0 if feasible else math.inf,
        max_limit_violation=0.0 if feasible else math.inf,
    )


class MatpowerDROExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-1, 0, 1))

    def test_end_to_end_split_calibration_and_held_out_gate(self):
        training = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=100),
        )
        calibration = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=200),
            batch_count=3,
        )
        tests = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=300),
            batch_count=3,
        )
        scenario_positions = {
            id(scenario.study): scenario_index
            for batch in calibration + tests
            for scenario_index, scenario in enumerate(batch.scenarios)
        }
        solve_calls = []

        def solve_luo(_study, **kwargs):
            solve_calls.append(kwargs)
            if "load_scenario_set" not in kwargs:
                return _luo_result((-1,))
            if kwargs["total_variation_radius"] == 0.0:
                return _luo_result((0,))
            return _luo_result((1,))

        def solve_ac(study, tap_vector, **_kwargs):
            scenario_index = scenario_positions[id(study)]
            if tap_vector in {(-1,), (0,)} and scenario_index == 0:
                return _ac_result("INFEASIBLE", math.inf)
            return _ac_result(
                "OPTIMAL",
                102.0 if tap_vector == (1,) else 100.0,
            )

        result = run_matpower_dro_experiment(
            self.study,
            training_scenario_set=training,
            calibration_batches=calibration,
            test_batches=tests,
            radius_candidates=(0.0, 0.1),
            maximum_mean_cost_increase_fraction=0.05,
            minimum_calibration_batch_count=3,
            minimum_test_batch_count=3,
            oos_ac_time_limit_seconds_per_solve=1.0,
            scenario_parallel_workers=2,
            scenario_parallel_backend="spawn_process",
            ac_solver_threads_per_worker=3,
            spatial_continuation_wall_fraction=0.5,
            branching_certificate_wall_fraction=0.2,
            luo_initial_tap_policy="zero_tap_then_master",
            partition_reference_max_rounds=3,
            use_leaf_parametric_cuts=True,
            leaf_parametric_wall_fraction=0.35,
            leaf_local_parametric_obbt_max_targets=2,
            solve_luo=solve_luo,
            solve_ac=solve_ac,
        )

        self.assertEqual(len(solve_calls), 3)
        self.assertTrue(
            all(call["scenario_parallel_workers"] == 2 for call in solve_calls)
        )
        self.assertTrue(
            all(
                call["scenario_parallel_backend"] == "spawn_process"
                for call in solve_calls
            )
        )
        self.assertTrue(
            all(call["ac_solver_threads_per_worker"] == 3 for call in solve_calls)
        )
        self.assertTrue(
            all(
                call["spatial_continuation_wall_fraction"] == 0.5
                for call in solve_calls
            )
        )
        self.assertTrue(
            all(
                call["branching_certificate_wall_fraction"] == 0.2
                for call in solve_calls
            )
        )
        self.assertTrue(
            all(call["initial_tap_vector"] == (0,) for call in solve_calls)
        )
        self.assertTrue(
            all(call["use_leaf_parametric_cuts"] for call in solve_calls)
        )
        self.assertTrue(
            all(
                call["partition_reference_max_rounds"] == 3
                for call in solve_calls
            )
        )
        self.assertTrue(
            all(
                call["leaf_parametric_wall_fraction"] == 0.35
                for call in solve_calls
            )
        )
        self.assertTrue(
            all(
                call["leaf_local_parametric_obbt_max_targets"] == 2
                for call in solve_calls
            )
        )
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.radius_decision.selected_total_variation_radius, 0.1)
        self.assertEqual(result.dro_vs_saa_assessment.status, "PASS")
        self.assertEqual(result.dro_vs_deterministic_assessment.status, "PASS")
        self.assertEqual(result.oos_parallel_workers_requested, 1)
        self.assertEqual(result.oos_parallel_backend_requested, "auto")
        self.assertEqual(result.test_evaluation.parallel_backend, "sequential")
        self.assertEqual(result.test_evaluation.parallel_workers_effective, 1)
        self.assertTrue(
            result.training_solver_configuration.use_leaf_parametric_cuts
        )
        self.assertEqual(
            result.training_solver_configuration.partition_reference_max_rounds,
            3,
        )
        solver_record = result.training_solver_configuration.to_record()
        self.assertEqual(solver_record["partition_reference_max_rounds"], 3)
        self.assertEqual(
            DROTrainingSolverConfiguration.from_record(solver_record),
            result.training_solver_configuration,
        )
        self.assertEqual(
            result.training_solver_configuration.initial_tap_policy,
            "zero_tap_then_master",
        )
        self.assertEqual(
            result.training_solver_configuration.branching_certificate_wall_fraction,
            0.2,
        )
        self.assertEqual(
            result.termination_reason,
            "held_out_dro_benefit_certified",
        )
        rendered = render_matpower_dro_experiment_report(result)
        self.assertIn("dro_rho0p1", rendered)
        self.assertIn("OOS TEST wall/work/concurrency", rendered)
        json.loads(result.to_json())

    def test_split_factor_reuse_is_rejected_before_training(self):
        shared_config = SpatialLoadGeneratorConfig(scenario_count=2, seed=400)
        training = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=shared_config,
        )
        calibration = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=shared_config,
            batch_count=1,
        )
        tests = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=500),
            batch_count=1,
        )

        with self.assertRaisesRegex(ValueError, "must be disjoint"):
            run_matpower_dro_experiment(
                self.study,
                training_scenario_set=training,
                calibration_batches=calibration,
                test_batches=tests,
                radius_candidates=(0.0, 0.1),
                solve_luo=lambda *_args, **_kwargs: _luo_result((0,)),
            )

    def test_invalid_oos_resource_contract_fails_before_training(self):
        training = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=550),
        )
        calibration = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=560),
            batch_count=1,
        )
        tests = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=570),
            batch_count=1,
        )
        solve_luo = Mock()

        with self.assertRaisesRegex(ValueError, "sequential OOS backend"):
            run_matpower_dro_experiment(
                self.study,
                training_scenario_set=training,
                calibration_batches=calibration,
                test_batches=tests,
                oos_parallel_workers=2,
                oos_parallel_backend="sequential",
                solve_luo=solve_luo,
            )

        with self.assertRaisesRegex(ValueError, "certificate wall fraction"):
            run_matpower_dro_experiment(
                self.study,
                training_scenario_set=training,
                calibration_batches=calibration,
                test_batches=tests,
                branching_certificate_wall_fraction=1.0,
                solve_luo=solve_luo,
            )

        solve_luo.assert_not_called()

    def test_uncertified_calibration_cost_stops_before_test(self):
        training = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=600),
        )
        calibration = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=610),
            batch_count=2,
        )
        tests = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=620),
            batch_count=2,
        )
        test_study_ids = {
            id(scenario.study)
            for batch in tests
            for scenario in batch.scenarios
        }
        test_call_count = 0

        def solve_ac(study, _tap_vector, **_kwargs):
            nonlocal test_call_count
            if id(study) in test_study_ids:
                test_call_count += 1
            return SimpleNamespace(
                status="TIME_LIMIT_WITH_SOLUTION",
                objective=100.0,
                lower_bound=90.0,
                relative_gap=0.1,
                runtime_seconds=1.0,
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            )

        result = run_matpower_dro_experiment(
            self.study,
            training_scenario_set=training,
            calibration_batches=calibration,
            test_batches=tests,
            radius_candidates=(0.0, 0.1),
            minimum_calibration_batch_count=2,
            minimum_test_batch_count=2,
            oos_ac_time_limit_seconds_per_solve=1.0,
            solve_luo=lambda *_args, **_kwargs: _luo_result((1,)),
            solve_ac=solve_ac,
        )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(
            result.termination_reason,
            "calibration_ac_contract_incomplete",
        )
        self.assertEqual(result.calibration_evaluation.uncertified_cost_row_count, 4)
        self.assertIsNone(result.radius_decision)
        self.assertIsNone(result.test_evaluation)
        self.assertEqual(test_call_count, 0)

    def test_statistical_benefit_with_zero_selected_tap_remains_partial(self):
        training = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=700),
        )
        calibration = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=710),
            batch_count=3,
        )
        tests = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=720),
            batch_count=3,
        )

        def solve_luo(_study, **kwargs):
            if kwargs.get("total_variation_radius") == 0.1:
                return _luo_result((0,))
            return _luo_result((1,))

        def solve_ac(_study, tap_vector, **_kwargs):
            return _ac_result(
                "OPTIMAL",
                98.0 if tuple(tap_vector) == (0,) else 100.0,
            )

        result = run_matpower_dro_experiment(
            self.study,
            training_scenario_set=training,
            calibration_batches=calibration,
            test_batches=tests,
            radius_candidates=(0.0, 0.1),
            maximum_mean_cost_increase_fraction=0.05,
            minimum_calibration_batch_count=3,
            minimum_test_batch_count=3,
            oos_ac_time_limit_seconds_per_solve=1.0,
            solve_luo=solve_luo,
            solve_ac=solve_ac,
        )

        self.assertEqual(result.dro_vs_saa_assessment.status, "PASS")
        self.assertEqual(result.dro_vs_deterministic_assessment.status, "PASS")
        self.assertEqual(result.selected_dro_tap_vector, (0,))
        self.assertFalse(result.selected_dro_tap_nonzero)
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.termination_reason, "selected_dro_tap_is_zero")
        record = json.loads(result.to_json())
        self.assertFalse(record["selected_dro_tap_nonzero"])

    def test_solver_certified_training_prefix_resumes_without_reexecution(self):
        training = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=800),
        )
        calibration = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=810),
            batch_count=3,
        )
        tests = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=820),
            batch_count=3,
        )
        positions = {
            id(scenario.study): scenario_index
            for batch in calibration + tests
            for scenario_index, scenario in enumerate(batch.scenarios)
        }

        def solve_policy(_study, **kwargs):
            radius = kwargs.get("total_variation_radius")
            if radius is None:
                return _luo_result((-1,))
            return _luo_result((0,) if radius == 0.0 else (1,))

        def solve_scenario(study, tap_vector, **_kwargs):
            scenario_index = positions[id(study)]
            if tuple(tap_vector) in {(-1,), (0,)} and scenario_index == 0:
                return _ac_result("INFEASIBLE", math.inf)
            return _ac_result(
                "OPTIMAL",
                102.0 if tuple(tap_vector) == (1,) else 100.0,
            )

        common = {
            "training_scenario_set": training,
            "calibration_batches": calibration,
            "test_batches": tests,
            "radius_candidates": (0.0, 0.1),
            "maximum_mean_cost_increase_fraction": 0.05,
            "minimum_calibration_batch_count": 3,
            "minimum_test_batch_count": 3,
            "oos_ac_time_limit_seconds_per_solve": 1.0,
            "solve_ac": solve_scenario,
        }
        full = run_matpower_dro_experiment(
            self.study,
            solve_luo=solve_policy,
            **common,
        )

        saved = []

        def stop_after_deterministic(value):
            saved.append(value)
            raise RuntimeError("synthetic training interruption")

        interrupted_solver = Mock(side_effect=solve_policy)
        with self.assertRaisesRegex(
            RuntimeError,
            "synthetic training interruption",
        ):
            run_matpower_dro_experiment(
                self.study,
                solve_luo=interrupted_solver,
                progress_callback=stop_after_deterministic,
                **common,
            )
        self.assertEqual(interrupted_solver.call_count, 1)
        self.assertEqual(
            tuple(run.policy_name for run in saved[0].training_runs),
            ("deterministic",),
        )
        restored = MatpowerDROExperimentCheckpoint.from_record(
            json.loads(saved[0].to_json())
        )

        resumed_solver = Mock(side_effect=solve_policy)
        resumed_checkpoints = []
        resumed = run_matpower_dro_experiment(
            self.study,
            solve_luo=resumed_solver,
            checkpoint=restored,
            progress_callback=resumed_checkpoints.append,
            **common,
        )

        self.assertEqual(resumed_solver.call_count, 2)
        self.assertTrue(
            all(
                "total_variation_radius" in call.kwargs
                for call in resumed_solver.call_args_list
            )
        )
        self.assertEqual(resumed.status, full.status)
        self.assertEqual(resumed.training_runs, full.training_runs)
        self.assertEqual(
            resumed.calibration_evaluation.scenario_rows,
            full.calibration_evaluation.scenario_rows,
        )
        self.assertEqual(
            resumed.test_evaluation.scenario_rows,
            full.test_evaluation.scenario_rows,
        )
        self.assertEqual(resumed.radius_decision, full.radius_decision)
        self.assertEqual(
            resumed.dro_vs_saa_assessment,
            full.dro_vs_saa_assessment,
        )
        self.assertIsNotNone(resumed_checkpoints[-1].test_checkpoint)
        self.assertEqual(
            len(resumed_checkpoints[-1].test_checkpoint.scenario_rows),
            resumed.test_evaluation.ac_oracle_calls,
        )

        tampered_record = restored.to_record()
        tampered_record["training_runs"][0]["policy_name"] = "changed"
        tampered = MatpowerDROExperimentCheckpoint.from_record(
            tampered_record
        )
        rejected_solver = Mock(side_effect=solve_policy)
        with self.assertRaisesRegex(ValueError, "training prefix mismatch"):
            run_matpower_dro_experiment(
                self.study,
                solve_luo=rejected_solver,
                checkpoint=tampered,
                **common,
            )
        rejected_solver.assert_not_called()


if __name__ == "__main__":
    unittest.main()
