import math
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

import cvxpy as cp

import pst_decomp.matpower_direct_disjunction as direct_module
from pst_decomp.luo_mehrotra_decomposition import solve_worst_case_distribution
from pst_decomp.matpower_direct_disjunction import (
    _recover_scenario_ac_results,
    solve_matpower_direct_disjunction,
)
from pst_decomp.matpower_luo_support import scale_matpower_loads
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_uncertainty import (
    SpatialLoadGeneratorConfig,
    build_spatial_load_scenario_set,
)
from pst_decomp.matpower_perspective import (
    build_matpower_multiscenario_direct_disjunction_model,
)
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.total_variation import build_total_variation_worst_case_epigraph


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


class TotalVariationWorstCaseEpigraphTests(unittest.TestCase):
    def test_dual_epigraph_matches_existing_worst_case_probability_lp(self):
        cases = (
            ((2.0, 0.5), (0.5, 0.5), 0.4),
            ((1.0, 5.0, 3.0), (0.2, 0.5, 0.3), 0.1),
            ((1.0, 5.0, 3.0), (0.2, 0.5, 0.3), 2.0),
        )
        for values, nominal, radius in cases:
            with self.subTest(values=values, radius=radius):
                epigraph = build_total_variation_worst_case_epigraph(
                    tuple(cp.Constant(value) for value in values),
                    nominal_probabilities=nominal,
                    total_variation_radius=radius,
                )
                problem = cp.Problem(
                    cp.Minimize(epigraph.objective),
                    epigraph.constraints,
                )

                problem.solve(solver="CLARABEL")

                probabilities = solve_worst_case_distribution(
                    values,
                    nominal=nominal,
                    total_variation_radius=radius,
                )
                expected = sum(
                    probability * value
                    for probability, value in zip(probabilities, values)
                )
                self.assertIn(
                    problem.status,
                    {"optimal", "optimal_inaccurate"},
                )
                self.assertAlmostEqual(problem.value, expected, places=7)
                self.assertIsNotNone(epigraph.eta)
                self.assertIsNotNone(epigraph.lambda_variable)
                self.assertIsNotNone(epigraph.gamma)

    def test_zero_radius_reduces_exactly_to_nominal_expectation(self):
        values = (3.0, 7.0, 11.0)
        epigraph = build_total_variation_worst_case_epigraph(
            tuple(cp.Constant(value) for value in values),
            nominal_probabilities=(0.2, 0.3, 0.5),
            total_variation_radius=0.0,
        )

        self.assertAlmostEqual(float(epigraph.objective.value), 8.2, places=12)
        self.assertEqual(epigraph.constraints, ())
        self.assertIsNone(epigraph.eta)
        self.assertIsNone(epigraph.lambda_variable)
        self.assertIsNone(epigraph.gamma)


class MatpowerMultiScenarioDirectStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-1, 0, 1))
        cls.scenarios = (
            scale_matpower_loads(cls.study, 0.98),
            scale_matpower_loads(cls.study, 1.02),
        )

    def test_scenario_blocks_share_one_boolean_selector(self):
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("multi-scenario B2 enumerated tap vectors"),
        ):
            model = build_matpower_multiscenario_direct_disjunction_model(
                self.scenarios,
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
            )

        self.assertEqual(model.selector.shape, (3,))
        self.assertTrue(model.selector.attributes["boolean"])
        boolean_variables = tuple(
            variable
            for variable in model.problem.variables()
            if variable.attributes["boolean"]
        )
        self.assertEqual(len(boolean_variables), 1)
        self.assertIs(boolean_variables[0], model.selector)
        self.assertEqual(len(model.selector_constraints), 1)
        self.assertEqual(len(model.scenario_variables), 2)
        self.assertEqual(len(model.scenario_constraints), 2)
        self.assertIsNot(
            model.scenario_variables[0].v_sq,
            model.scenario_variables[1].v_sq,
        )
        for constraints in model.scenario_constraints:
            with self.subTest(block=len(constraints)):
                self.assertTrue(
                    any(
                        any(variable is model.selector for variable in row.variables())
                        for row in constraints
                    )
                )
        self.assertEqual(len(model.scenario_objectives), 2)
        self.assertEqual(model.parametric_obbt_cut_count, 0)
        self.assertIsNotNone(model.tv_epigraph.gamma)

    def test_scenario_layout_mismatch_is_rejected(self):
        mismatched = MatpowerPSTCase(
            network=self.study.network,
            pst_devices=(PSTDevice(5, (-2, 0, 2), 1.0),),
        )

        with self.assertRaisesRegex(ValueError, "selector layout"):
            build_matpower_multiscenario_direct_disjunction_model(
                (self.scenarios[0], mismatched),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
            )

    def test_same_layout_on_different_pst_branch_is_rejected(self):
        mismatched = MatpowerPSTCase(
            network=self.study.network,
            pst_devices=(PSTDevice(2, (-1, 0, 1), 1.0),),
        )

        with self.assertRaisesRegex(ValueError, "same PST devices"):
            build_matpower_multiscenario_direct_disjunction_model(
                (self.scenarios[0], mismatched),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
            )

    def test_solver_consumes_bus_profile_manifest_without_rescaling(self):
        scenario_set = build_spatial_load_scenario_set(
            self.study,
            role="INTEGRATION",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=37),
        )
        selector = self.study.selector_layout.encode((0,))
        solve_kwargs = {}

        class FakeProblem:
            status = "optimal"
            value = 10.0
            solver_stats = SimpleNamespace(
                extra_stats=SimpleNamespace(ObjBound=9.0)
            )

            def solve(self, **kwargs):
                solve_kwargs.update(kwargs)
                return None

        model = SimpleNamespace(
            problem=FakeProblem(),
            selector=SimpleNamespace(value=selector),
            scenario_objectives=(
                SimpleNamespace(value=9.5),
                SimpleNamespace(value=10.5),
            ),
            parametric_obbt_cut_count=0,
        )
        ac_results = tuple(
            SimpleNamespace(
                status="OPTIMAL",
                objective=12.0 + index,
                tap_vector=(0,),
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            )
            for index in range(2)
        )
        with (
            patch.object(cp, "installed_solvers", return_value=["GUROBI"]),
            patch.object(
                direct_module,
                "build_matpower_root_bounds",
                return_value=object(),
            ),
            patch.object(
                direct_module,
                "build_matpower_multiscenario_direct_disjunction_model",
                return_value=model,
            ) as build_model,
            patch.object(
                direct_module,
                "_recover_scenario_ac_batch",
                return_value=SimpleNamespace(
                    results=ac_results,
                    oracle_calls=2,
                    workers_requested=1,
                    workers_effective=1,
                    backend="sequential",
                    solver_threads_per_worker=1,
                    wall_seconds=0.01,
                    work_seconds=0.01,
                    worker_failure_count=0,
                ),
            ),
        ):
            result = solve_matpower_direct_disjunction(
                self.study,
                load_scenario_set=scenario_set,
                total_variation_radius=0.2,
                time_limit_seconds=1.0,
                ac_time_limit_seconds=1.0,
            )

        self.assertEqual(build_model.call_args.args[0], scenario_set.studies)
        self.assertEqual(result.scenario_names, scenario_set.scenario_names)
        self.assertEqual(result.scenario_definition_kind, "bus_profile")
        self.assertEqual(
            result.scenario_set_fingerprint,
            scenario_set.fingerprint,
        )
        self.assertEqual(result.status, "PASS")
        self.assertEqual(solve_kwargs["MIPGap"], 1e-6)
        self.assertEqual(solve_kwargs["MIQCPMethod"], 1)
        self.assertEqual(solve_kwargs["MIPFocus"], 1)
        self.assertEqual(solve_kwargs["FeasibilityTol"], 1e-8)
        self.assertEqual(solve_kwargs["IntFeasTol"], 1e-8)
        self.assertEqual(solve_kwargs["OptimalityTol"], 1e-8)


class MatpowerMultiScenarioDirectSolverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-1, 0, 1))
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("multi-scenario B2 enumerated tap vectors"),
        ):
            cls.result = solve_matpower_direct_disjunction(
                cls.study,
                scenario_load_multipliers=(0.98, 1.02),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
                time_limit_seconds=30.0,
                ac_time_limit_seconds=30.0,
            )

    def test_one_shared_selector_drives_two_ac_recourse_audits(self):
        result = self.result

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.scenario_count, 2)
        self.assertEqual(result.scenario_load_multipliers, (0.98, 1.02))
        self.assertEqual(result.nominal_probabilities, (0.5, 0.5))
        self.assertEqual(result.total_variation_radius, 0.2)
        self.assertNotEqual(result.selected_tap_vector, (0,))
        self.assertEqual(result.ac_oracle_calls, 2)
        self.assertEqual(len(result.ac_results), 2)
        self.assertTrue(
            all(
                ac.tap_vector == result.selected_tap_vector
                for ac in result.ac_results
            )
        )
        self.assertTrue(
            all(ac.max_power_balance_residual_mva <= 1e-6 for ac in result.ac_results)
        )
        self.assertTrue(
            all(ac.max_limit_violation <= 1e-6 for ac in result.ac_results)
        )
        self.assertAlmostEqual(
            sum(result.final_worst_case_probabilities),
            1.0,
            places=9,
        )
        misocp_probabilities = solve_worst_case_distribution(
            result.scenario_misocp_objectives,
            nominal=result.nominal_probabilities,
            total_variation_radius=result.total_variation_radius,
        )
        self.assertAlmostEqual(
            result.misocp_objective,
            sum(
                probability * objective
                for probability, objective in zip(
                    misocp_probabilities,
                    result.scenario_misocp_objectives,
                )
            ),
            delta=1e-5,
        )
        expected_upper = sum(
            probability * ac.objective
            for probability, ac in zip(
                result.final_worst_case_probabilities,
                result.ac_results,
            )
        )
        self.assertAlmostEqual(result.ac_upper_bound, expected_upper, places=6)
        self.assertLessEqual(result.lower_bound, result.ac_upper_bound + 1e-6)

    def test_zero_nominal_mass_scenario_is_pruned_only_at_zero_radius(self):
        zero_radius = solve_matpower_direct_disjunction(
            self.study,
            scenario_load_multipliers=(0.98, 1.02),
            nominal_probabilities=(1.0, 0.0),
            total_variation_radius=0.0,
            time_limit_seconds=30.0,
            ac_time_limit_seconds=30.0,
        )

        self.assertEqual(zero_radius.scenario_count, 1)
        self.assertEqual(zero_radius.scenario_names, ("load_0_0.98",))
        self.assertEqual(zero_radius.nominal_probabilities, (1.0,))
        self.assertEqual(zero_radius.ac_oracle_calls, 1)
        self.assertEqual(self.result.scenario_count, 2)

    def test_multiscenario_ac_recovery_spends_one_shared_wall_budget(self):
        scenarios = (
            scale_matpower_loads(self.study, 0.98),
            scale_matpower_loads(self.study, 1.02),
        )
        selected_tap = (0,)
        ac = SimpleNamespace(
            status="OPTIMAL",
            objective=1.0,
            tap_vector=selected_tap,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )
        with (
            patch.object(
                direct_module.time,
                "perf_counter",
                side_effect=(
                    100.0,
                    100.0,
                    100.0,
                    102.0,
                    102.0,
                    102.0,
                    104.0,
                    104.0,
                ),
            ),
            patch.object(
                direct_module,
                "solve_fixed_tap_acopf",
                return_value=ac,
            ) as solve_ac,
        ):
            results, calls = _recover_scenario_ac_results(
                scenarios,
                selected_tap,
                total_time_limit_seconds=10.0,
                relative_gap_tolerance=1e-6,
            )

        self.assertEqual(results, (ac, ac))
        self.assertEqual(calls, 2)
        solve_ac.assert_has_calls((
            call(
                scenarios[0],
                selected_tap,
                time_limit_seconds=5.0,
                relative_gap_tolerance=1e-6,
                solve_options=direct_module.MatpowerACOPFSolveOptions(threads=1),
            ),
            call(
                scenarios[1],
                selected_tap,
                time_limit_seconds=8.0,
                relative_gap_tolerance=1e-6,
                solve_options=direct_module.MatpowerACOPFSolveOptions(threads=1),
            ),
        ))

    def test_parallel_completion_cannot_reorder_scenario_results(self):
        scenarios = (
            scale_matpower_loads(self.study, 0.98),
            scale_matpower_loads(self.study, 1.02),
        )
        selected_tap = (0,)
        second_finished = threading.Event()

        def execute(task):
            if task.study is scenarios[0]:
                self.assertTrue(second_finished.wait(timeout=1.0))
            else:
                second_finished.set()
            return direct_module._DirectACRecoveryRecord(
                result=task.study,
                wall_seconds=0.01,
                solver_called=True,
            )

        pool = ThreadPoolExecutor(max_workers=2)
        with (
            patch.object(
                direct_module,
                "ProcessPoolExecutor",
                return_value=pool,
            ) as process_pool,
            patch.object(
                direct_module,
                "_execute_direct_ac_recovery_task",
                side_effect=execute,
            ),
        ):
            batch = direct_module._recover_scenario_ac_batch(
                scenarios,
                selected_tap,
                total_time_limit_seconds=5.0,
                relative_gap_tolerance=1e-6,
                parallel_workers=2,
                parallel_backend="spawn_process",
                solver_threads_per_worker=3,
            )

        self.assertEqual(batch.results, scenarios)
        self.assertEqual(batch.oracle_calls, 2)
        self.assertEqual(batch.workers_effective, 2)
        self.assertEqual(batch.backend, "spawn_process")
        self.assertEqual(batch.solver_threads_per_worker, 3)
        self.assertEqual(process_pool.call_args.kwargs["max_workers"], 2)

    def test_expired_worker_deadline_does_not_call_ac_solver(self):
        scenario = scale_matpower_loads(self.study, 0.98)
        task = direct_module._DirectACRecoveryTask(
            study=scenario,
            selected_tap=(0,),
            relative_gap_tolerance=1e-6,
            wall_deadline=9.0,
            solver_threads=2,
        )
        with (
            patch.object(
                direct_module.time,
                "perf_counter",
                return_value=10.0,
            ),
            patch.object(direct_module, "solve_fixed_tap_acopf") as solve_ac,
        ):
            record = direct_module._execute_direct_ac_recovery_task(task)

        solve_ac.assert_not_called()
        self.assertFalse(record.solver_called)
        self.assertFalse(math.isfinite(record.result.objective))


if __name__ == "__main__":
    unittest.main()
