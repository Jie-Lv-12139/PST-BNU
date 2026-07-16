import json
import math
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.matpower_oos_evaluation as oos_module

from pst_decomp.matpower_oos_evaluation import (
    FixedTapPolicy,
    OutOfSampleEvaluationCheckpoint,
    assess_dro_benefit_on_test,
    compare_policies_by_paired_batches,
    evaluate_fixed_tap_policies,
    select_total_variation_radius_on_calibration,
)
from pst_decomp.matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_batches,
)
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study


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


class MatpowerOutOfSampleEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-1, 0, 1))

    def test_common_random_numbers_statistics_and_radius_calibration(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(
                scenario_count=2,
                seed=700,
            ),
            batch_count=3,
        )
        locations = {
            id(scenario.study): (batch_index, scenario_index)
            for batch_index, batch in enumerate(batches)
            for scenario_index, scenario in enumerate(batch.scenarios)
        }
        calls = []

        def solve_ac(study, tap_vector, **kwargs):
            batch_index, scenario_index = locations[id(study)]
            calls.append((batch_index, scenario_index, tuple(tap_vector), kwargs))
            if tap_vector == (0,) and batch_index in {0, 2} and scenario_index == 0:
                return _ac_result("INFEASIBLE", math.inf)
            base_cost = 100.0 + batch_index + 0.1 * scenario_index
            return _ac_result(
                "OPTIMAL",
                base_cost + (2.0 if tap_vector == (1,) else 0.0),
            )

        policies = (
            FixedTapPolicy(
                name="saa_rho0",
                tap_vector=(0,),
                source_method="M",
                source_total_variation_radius=0.0,
            ),
            FixedTapPolicy(
                name="dro_rho10",
                tap_vector=(1,),
                source_method="M",
                source_total_variation_radius=0.1,
            ),
        )
        evaluation = evaluate_fixed_tap_policies(
            self.study,
            policies,
            batches,
            evaluation_role="CALIBRATION",
            ac_time_limit_seconds_per_solve=5.0,
            minimum_batch_count=3,
            solve_ac=solve_ac,
        )

        self.assertEqual(evaluation.status, "PASS")
        self.assertTrue(evaluation.common_random_numbers)
        self.assertEqual(evaluation.ac_oracle_calls, 12)
        self.assertEqual(len(calls), 12)
        self.assertTrue(
            all(call[3]["time_limit_seconds"] == 5.0 for call in calls)
        )
        summaries = evaluation.summaries_by_policy
        self.assertAlmostEqual(
            summaries["saa_rho0"].mean_batch_ac_failure_rate,
            1.0 / 3.0,
        )
        self.assertEqual(
            summaries["dro_rho10"].mean_batch_ac_failure_rate,
            0.0,
        )

        comparison = compare_policies_by_paired_batches(
            evaluation,
            baseline_policy_name="saa_rho0",
            candidate_policy_name="dro_rho10",
            metric="ac_failure_rate",
        )
        self.assertAlmostEqual(
            comparison.mean_candidate_minus_baseline,
            -1.0 / 3.0,
        )
        self.assertLess(comparison.confidence_interval_lower, 0.0)
        self.assertIsNotNone(comparison.paired_standardized_effect_dz)

        decision = select_total_variation_radius_on_calibration(
            evaluation,
            policy_radii={"saa_rho0": 0.0, "dro_rho10": 0.1},
            radius_zero_policy_name="saa_rho0",
            maximum_mean_cost_increase_fraction=0.05,
        )
        self.assertEqual(decision.selected_policy_name, "dro_rho10")
        self.assertEqual(decision.selected_total_variation_radius, 0.1)
        self.assertEqual(
            decision.status,
            "SELECTED_NONZERO_RISK_IMPROVING",
        )
        self.assertTrue(decision.selected_risk_improves_over_radius_zero)
        json.loads(evaluation.to_json())
        json.loads(decision.to_json())

    def test_cost_cap_can_retain_radius_zero_without_claiming_g4_benefit(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="CALIBRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=800),
            batch_count=2,
        )

        def solve_ac(_study, tap_vector, **_kwargs):
            return _ac_result(
                "OPTIMAL",
                100.0 if tap_vector == (0,) else 110.0,
            )

        evaluation = evaluate_fixed_tap_policies(
            self.study,
            (
                FixedTapPolicy("rho0", (0,), "M", 0.0),
                FixedTapPolicy("rho20", (1,), "M", 0.2),
            ),
            batches,
            evaluation_role="CALIBRATION",
            ac_time_limit_seconds_per_solve=1.0,
            minimum_batch_count=2,
            solve_ac=solve_ac,
        )
        decision = select_total_variation_radius_on_calibration(
            evaluation,
            policy_radii={"rho0": 0.0, "rho20": 0.2},
            radius_zero_policy_name="rho0",
            maximum_mean_cost_increase_fraction=0.02,
        )

        self.assertEqual(decision.selected_policy_name, "rho0")
        self.assertEqual(decision.status, "NO_CALIBRATED_DRO_BENEFIT")
        candidate = next(
            row for row in decision.candidates if row.policy_name == "rho20"
        )
        self.assertFalse(candidate.eligible)
        self.assertEqual(candidate.rejection_reason, "mean_cost_cap_exceeded")

    def test_unresolved_ac_and_too_few_test_batches_remain_partial(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=900),
            batch_count=2,
        )
        call_count = 0

        def solve_ac(_study, _tap_vector, **_kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return _ac_result("WALL_TIME_LIMIT_NO_SOLUTION", math.inf)
            return _ac_result("OPTIMAL", 100.0)

        evaluation = evaluate_fixed_tap_policies(
            self.study,
            (FixedTapPolicy("deterministic", (0,), "B0"),),
            batches,
            evaluation_role="TEST",
            ac_time_limit_seconds_per_solve=1.0,
            minimum_batch_count=20,
            solve_ac=solve_ac,
        )

        self.assertEqual(evaluation.status, "PARTIAL")
        self.assertFalse(evaluation.batch_requirement_met)
        self.assertEqual(
            evaluation.summaries_by_policy["deterministic"].unresolved_count,
            1,
        )
        record = json.loads(evaluation.to_json())
        self.assertIsNone(record["scenario_rows"][0]["objective"])
        with self.assertRaisesRegex(ValueError, "CALIBRATION"):
            select_total_variation_radius_on_calibration(
                evaluation,
                policy_radii={"deterministic": 0.0},
                radius_zero_policy_name="deterministic",
                maximum_mean_cost_increase_fraction=0.02,
            )

    def test_feasible_time_limit_without_global_cost_gap_is_partial(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=950),
            batch_count=2,
        )

        def solve_ac(_study, _tap_vector, **_kwargs):
            return SimpleNamespace(
                status="TIME_LIMIT_WITH_SOLUTION",
                objective=100.0,
                lower_bound=90.0,
                relative_gap=0.1,
                runtime_seconds=1.0,
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            )

        evaluation = evaluate_fixed_tap_policies(
            self.study,
            (FixedTapPolicy("dro", (1,), "M", 0.1),),
            batches,
            evaluation_role="TEST",
            ac_time_limit_seconds_per_solve=1.0,
            ac_relative_gap_tolerance=1e-6,
            minimum_batch_count=2,
            solve_ac=solve_ac,
        )

        self.assertEqual(evaluation.status, "PARTIAL")
        self.assertFalse(evaluation.cost_certification_complete)
        self.assertEqual(evaluation.uncertified_cost_row_count, 2)
        self.assertEqual(evaluation.policy_summaries[0].feasible_count, 2)
        self.assertEqual(
            evaluation.policy_summaries[0].cost_uncertified_feasible_count,
            2,
        )
        self.assertTrue(
            all(row.outcome == "AC_FEASIBLE" for row in evaluation.scenario_rows)
        )
        self.assertTrue(
            all(not row.cost_certified for row in evaluation.scenario_rows)
        )
        self.assertIsNone(
            evaluation.policy_summaries[0].pooled_conditional_mean_cost
        )

    def test_time_limit_cost_with_closed_global_gap_is_certified(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=975),
            batch_count=2,
        )

        def solve_ac(_study, _tap_vector, **_kwargs):
            return SimpleNamespace(
                status="TIME_LIMIT_WITH_SOLUTION",
                objective=100.0,
                lower_bound=99.99995,
                relative_gap=5e-7,
                runtime_seconds=1.0,
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            )

        evaluation = evaluate_fixed_tap_policies(
            self.study,
            (FixedTapPolicy("dro", (1,), "M", 0.1),),
            batches,
            evaluation_role="TEST",
            ac_time_limit_seconds_per_solve=1.0,
            ac_relative_gap_tolerance=1e-6,
            minimum_batch_count=2,
            solve_ac=solve_ac,
        )

        self.assertEqual(evaluation.status, "PASS")
        self.assertTrue(evaluation.cost_certification_complete)
        self.assertEqual(evaluation.uncertified_cost_row_count, 0)
        self.assertTrue(all(row.cost_certified for row in evaluation.scenario_rows))
        self.assertEqual(
            evaluation.policy_summaries[0].pooled_conditional_mean_cost,
            100.0,
        )

    def test_parallel_completion_preserves_oos_row_order_and_resources(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=980),
            batch_count=2,
        )
        policies = (
            FixedTapPolicy("saa", (0,), "M", 0.0),
            FixedTapPolicy("dro", (1,), "M", 0.1),
        )
        order = {
            (id(batch.scenarios[0].study), policy.tap_vector): (
                2 * batch_index + policy_index
            )
            for batch_index, batch in enumerate(batches)
            for policy_index, policy in enumerate(policies)
        }
        second_finished = threading.Event()
        task_threads = []

        def execute(task):
            index = order[(id(task.study), task.tap_vector)]
            task_threads.append(task.solver_threads)
            if index == 0:
                self.assertTrue(second_finished.wait(timeout=1.0))
            elif index == 1:
                second_finished.set()
            return oos_module._OOSACRecord(
                result=_ac_result("OPTIMAL", 100.0 + index),
                wall_seconds=0.1,
            )

        pool = ThreadPoolExecutor(max_workers=2)
        with (
            patch.object(
                oos_module,
                "ProcessPoolExecutor",
                return_value=pool,
            ) as process_pool,
            patch.object(
                oos_module,
                "_execute_oos_ac_task",
                side_effect=execute,
            ),
        ):
            evaluation = evaluate_fixed_tap_policies(
                self.study,
                policies,
                batches,
                evaluation_role="TEST",
                ac_time_limit_seconds_per_solve=1.0,
                minimum_batch_count=2,
                parallel_workers=2,
                parallel_backend="spawn_process",
                ac_solver_threads_per_worker=3,
            )

        self.assertEqual(
            tuple(row.objective for row in evaluation.scenario_rows),
            (100.0, 101.0, 102.0, 103.0),
        )
        self.assertEqual(evaluation.parallel_workers_requested, 2)
        self.assertEqual(evaluation.parallel_workers_effective, 2)
        self.assertEqual(evaluation.parallel_backend, "spawn_process")
        self.assertEqual(evaluation.ac_solver_threads_per_worker, 3)
        self.assertEqual(evaluation.parallel_worker_failure_count, 0)
        self.assertAlmostEqual(evaluation.ac_solver_work_seconds, 0.4)
        self.assertEqual(task_threads, [3, 3, 3, 3])
        self.assertEqual(process_pool.call_args.kwargs["max_workers"], 2)

    def test_parallel_oos_worker_exception_propagates(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=990),
            batch_count=2,
        )
        pool = ThreadPoolExecutor(max_workers=2)
        with (
            patch.object(
                oos_module,
                "ProcessPoolExecutor",
                return_value=pool,
            ),
            patch.object(
                oos_module,
                "_execute_oos_ac_task",
                side_effect=RuntimeError("OOS worker failure"),
            ),
        ):
            with self.assertRaisesRegex(RuntimeError, "OOS worker failure"):
                evaluate_fixed_tap_policies(
                    self.study,
                    (FixedTapPolicy("dro", (1,), "M", 0.1),),
                    batches,
                    evaluation_role="TEST",
                    ac_time_limit_seconds_per_solve=1.0,
                    minimum_batch_count=2,
                    parallel_workers=2,
                    parallel_backend="spawn_process",
                )

    def test_complete_batch_checkpoint_resumes_without_duplicate_ac_calls(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=995),
            batch_count=3,
        )
        policies = (
            FixedTapPolicy("saa", (0,), "M", 0.0),
            FixedTapPolicy("dro", (1,), "M", 0.1),
        )
        locations = {
            id(scenario.study): (batch_index, scenario_index)
            for batch_index, batch in enumerate(batches)
            for scenario_index, scenario in enumerate(batch.scenarios)
        }

        def objective(study, tap_vector):
            batch_index, scenario_index = locations[id(study)]
            return (
                100.0
                + 10.0 * batch_index
                + scenario_index
                + (0.5 if tap_vector == (1,) else 0.0)
            )

        def full_solver(study, tap_vector, **_kwargs):
            return _ac_result("OPTIMAL", objective(study, tap_vector))

        full = evaluate_fixed_tap_policies(
            self.study,
            policies,
            batches,
            evaluation_role="TEST",
            ac_time_limit_seconds_per_solve=1.0,
            minimum_batch_count=3,
            solve_ac=full_solver,
        )

        interrupted_calls = []
        saved = []

        def interrupted_solver(study, tap_vector, **_kwargs):
            interrupted_calls.append((id(study), tuple(tap_vector)))
            return _ac_result("OPTIMAL", objective(study, tap_vector))

        def stop_after_first_batch(checkpoint):
            saved.append(checkpoint)
            raise RuntimeError("synthetic interruption")

        with self.assertRaisesRegex(RuntimeError, "synthetic interruption"):
            evaluate_fixed_tap_policies(
                self.study,
                policies,
                batches,
                evaluation_role="TEST",
                ac_time_limit_seconds_per_solve=1.0,
                minimum_batch_count=3,
                solve_ac=interrupted_solver,
                progress_callback=stop_after_first_batch,
            )

        self.assertEqual(len(interrupted_calls), 4)
        self.assertEqual(len(saved[0].scenario_rows), 4)
        restored = OutOfSampleEvaluationCheckpoint.from_record(
            json.loads(json.dumps(saved[0].to_record()))
        )
        resumed_calls = []
        resumed_checkpoints = []

        def resumed_solver(study, tap_vector, **_kwargs):
            resumed_calls.append((id(study), tuple(tap_vector)))
            return _ac_result("OPTIMAL", objective(study, tap_vector))

        resumed = evaluate_fixed_tap_policies(
            self.study,
            policies,
            batches,
            evaluation_role="TEST",
            ac_time_limit_seconds_per_solve=1.0,
            minimum_batch_count=3,
            solve_ac=resumed_solver,
            checkpoint=restored,
            progress_callback=resumed_checkpoints.append,
        )

        self.assertEqual(len(resumed_calls), 8)
        self.assertTrue(all(
            locations[study_id][0] in {1, 2}
            for study_id, _tap in resumed_calls
        ))
        self.assertEqual(
            tuple(len(item.scenario_rows) for item in resumed_checkpoints),
            (8, 12),
        )
        self.assertEqual(resumed.scenario_rows, full.scenario_rows)
        self.assertEqual(resumed.batch_metrics, full.batch_metrics)
        self.assertEqual(resumed.policy_summaries, full.policy_summaries)
        self.assertEqual(resumed.ac_oracle_calls, 12)

        changed = restored.to_record()
        changed["scenario_rows"][0]["scenario_factor_sha256"] = "0" * 64
        tampered = OutOfSampleEvaluationCheckpoint.from_record(changed)
        with self.assertRaisesRegex(ValueError, "row identity mismatch"):
            evaluate_fixed_tap_policies(
                self.study,
                policies,
                batches,
                evaluation_role="TEST",
                ac_time_limit_seconds_per_solve=1.0,
                minimum_batch_count=3,
                solve_ac=resumed_solver,
                checkpoint=tampered,
            )

    def test_oos_worker_applies_declared_solver_thread_cap(self):
        task = oos_module._OOSACTask(
            study=self.study,
            tap_vector=(1,),
            time_limit_seconds=7.0,
            relative_gap_tolerance=1e-5,
            solver_threads=3,
        )
        with patch.object(
            oos_module,
            "solve_fixed_tap_acopf",
            return_value=_ac_result("OPTIMAL", 100.0),
        ) as solve_ac:
            record = oos_module._execute_oos_ac_task(task)

        solve_ac.assert_called_once_with(
            self.study,
            (1,),
            time_limit_seconds=7.0,
            relative_gap_tolerance=1e-5,
            solve_options=oos_module.MatpowerACOPFSolveOptions(threads=3),
        )
        self.assertEqual(record.result.objective, 100.0)

    def test_held_out_g4_rule_falls_back_to_cvar_when_failures_are_zero(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=1000),
            batch_count=3,
        )
        batch_positions = {
            id(batch.scenarios[0].study): index
            for index, batch in enumerate(batches)
        }

        def solve_ac(study, tap_vector, **_kwargs):
            batch_index = batch_positions[id(study)]
            baseline_cost = 100.0 + batch_index
            return _ac_result(
                "OPTIMAL",
                baseline_cost - (2.0 if tap_vector == (1,) else 0.0),
            )

        evaluation = evaluate_fixed_tap_policies(
            self.study,
            (
                FixedTapPolicy("saa", (0,), "M", 0.0),
                FixedTapPolicy("dro", (1,), "M", 0.1),
            ),
            batches,
            evaluation_role="TEST",
            ac_time_limit_seconds_per_solve=1.0,
            minimum_batch_count=3,
            solve_ac=solve_ac,
        )
        assessment = assess_dro_benefit_on_test(
            evaluation,
            baseline_policy_name="saa",
            dro_policy_name="dro",
        )

        self.assertEqual(assessment.status, "PASS")
        self.assertEqual(assessment.declared_metric, "conditional_cvar_cost")
        self.assertAlmostEqual(
            assessment.paired_comparison.confidence_interval_upper,
            -2.0,
        )
        json.loads(assessment.to_json())


if __name__ == "__main__":
    unittest.main()
