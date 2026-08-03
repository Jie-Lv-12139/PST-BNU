import inspect
import math
import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.matpower_luo as luo_module


def _spawned_cvxpy_probe():
    import cvxpy as cp

    value = cp.Variable()
    problem = cp.Problem(cp.Minimize(value), [value >= 1.0])
    problem.solve(solver="CLARABEL")
    return os.getpid(), value.id, problem.status, float(problem.value)


def _dual_node(*, lower_bound=98.0):
    return SimpleNamespace(
        lower_bound=lower_bound,
        constraint_inventory_count=4,
        missing_dual_constraint_count=0,
        dual_objective_gap=0.0,
        dual_objective_value=99.0,
        solver_status="optimal",
        dual_available=True,
    )


def _context(name="nominal"):
    return SimpleNamespace(
        name=name,
        load_multiplier=1.0,
        study=object(),
        floor=0.0,
        perspective=None,
        pobbt=None,
    )


class MatpowerLuoBudgetTests(unittest.TestCase):
    def test_public_defaults_and_oracle_budget_validation(self):
        signature = inspect.signature(luo_module.solve_matpower_luo_decomposition)

        self.assertEqual(signature.parameters["max_wall_seconds"].default, 1800.0)
        self.assertEqual(
            signature.parameters["oracle_ac_time_limit_seconds"].default,
            300.0,
        )
        self.assertEqual(
            signature.parameters["perspective_obbt_wall_fraction"].default,
            0.5,
        )
        self.assertEqual(
            signature.parameters["scenario_parallel_workers"].default,
            1,
        )
        self.assertEqual(
            signature.parameters["scenario_parallel_backend"].default,
            "auto",
        )
        self.assertIsNone(
            signature.parameters[
                "scenario_worker_max_tasks_per_child"
            ].default
        )
        self.assertEqual(
            signature.parameters["ac_solver_threads_per_worker"].default,
            1,
        )
        self.assertEqual(
            signature.parameters["obbt_solver_name"].default,
            "CLARABEL",
        )
        self.assertEqual(
            signature.parameters["obbt_solver_threads"].default,
            1,
        )
        self.assertIsNone(
            signature.parameters[
                "main_oracle_relative_gap_tolerance"
            ].default
        )
        for invalid in (None, True, 0.0, -1.0, math.inf, -math.inf, math.nan, "bad"):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "oracle AC time limit"):
                    luo_module.solve_matpower_luo_decomposition(
                        object(),
                        oracle_ac_time_limit_seconds=invalid,
                    )
        for invalid in (True, 0.0, -1.0, 1.0, math.inf, math.nan, "bad"):
            with self.subTest(invalid_fraction=invalid):
                with self.assertRaisesRegex(ValueError, "pOBBT wall fraction"):
                    luo_module.solve_matpower_luo_decomposition(
                        object(),
                        perspective_obbt_wall_fraction=invalid,
                    )

    def test_executor_threads_native_obbt_and_exploratory_gap_into_task(self):
        context = _context("scenario_0")
        captured = []
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="auto",
            ac_solver_threads_per_worker=1,
            obbt_solver_name="GUROBI_NATIVE",
            obbt_solver_threads=2,
            main_oracle_relative_gap_tolerance=1e-4,
        )

        def execute(task):
            captured.append(task)
            return luo_module._incomplete_scenario_oracle(
                task.context,
                task.tap_vector,
                task.method,
                status="TEST",
            )

        with patch.object(
            luo_module,
            "_execute_scenario_oracle_task",
            side_effect=execute,
        ):
            executor.solve_batch(
                (context,),
                (0,),
                "M",
                3,
                1.0,
                max_wall_seconds=1.0,
            )

        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0].obbt_solver_name, "GUROBI_NATIVE")
        self.assertEqual(captured[0].obbt_solver_threads, 2)
        self.assertEqual(
            captured[0].main_oracle_relative_gap_tolerance,
            1e-4,
        )

    def test_parallel_resource_contract_validation(self):
        for invalid in (None, True, False, 0, -1, 1.5, "2"):
            with self.subTest(invalid_worker_count=invalid):
                with self.assertRaisesRegex(ValueError, "positive integer"):
                    luo_module._normalise_parallel_worker_count(invalid)

        self.assertEqual(
            luo_module._normalise_parallel_backend("auto", 1),
            "sequential",
        )
        self.assertEqual(
            luo_module._normalise_parallel_backend("spawn_process", 1),
            "spawn_process",
        )
        self.assertEqual(
            luo_module._normalise_parallel_backend("auto", 2),
            "spawn_process",
        )
        with self.assertRaisesRegex(ValueError, "exactly one worker"):
            luo_module._normalise_parallel_backend("sequential", 2)
        with self.assertRaisesRegex(ValueError, "scenario parallel backend"):
            luo_module._normalise_parallel_backend("threads", 2)
        for invalid in (True, 0, -1, 1.5, "4"):
            with self.subTest(invalid_recycle_limit=invalid):
                with self.assertRaisesRegex(ValueError, "positive integer"):
                    luo_module._normalise_worker_recycle_limit(invalid)

    def test_sequential_oracle_waves_roll_unused_wall_budget_forward(self):
        contexts = tuple(_context(f"scenario_{index}") for index in range(3))
        task_budgets = []

        def execute(task):
            task_budgets.append(task.max_wall_seconds)
            base = luo_module._incomplete_scenario_oracle(
                task.context,
                task.tap_vector,
                task.method,
                status="TEST",
            )
            return replace(base, wall_seconds=(3.0, 4.0, 2.0)[len(task_budgets) - 1])

        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="auto",
            ac_solver_threads_per_worker=2,
        )
        with (
            patch.object(
                luo_module.time,
                "perf_counter",
                side_effect=(0.0, 0.0, 3.0, 7.0, 9.0),
            ),
            patch.object(
                luo_module,
                "_execute_scenario_oracle_task",
                side_effect=execute,
            ),
        ):
            batch = executor.solve_batch(
                contexts,
                (1,),
                "M",
                31,
                17.0,
                max_wall_seconds=30.0,
            )

        self.assertEqual(
            tuple(oracle.scenario_name for oracle in batch.oracles),
            ("scenario_0", "scenario_1", "scenario_2"),
        )
        self.assertEqual(task_budgets, [10.0, 13.5, 23.0])
        self.assertEqual(batch.wall_seconds, 9.0)
        self.assertEqual(batch.work_seconds, 9.0)
        self.assertEqual(batch.effective_workers, 1)
        self.assertEqual(batch.worker_failure_count, 0)

    def test_certificate_ac_objective_ceilings_are_width_and_scope_checked(self):
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="auto",
            ac_solver_threads_per_worker=1,
        )
        with self.assertRaisesRegex(ValueError, "ceiling width mismatch"):
            executor.solve_batch(
                (_context(),),
                (0,),
                "M",
                3,
                5.0,
                max_wall_seconds=1.0,
                branching_certificate=True,
                branching_certificate_ac_objective_ceilings=(),
            )
        with self.assertRaisesRegex(ValueError, "reserved"):
            executor.solve_batch(
                (_context(),),
                (0,),
                "M",
                3,
                5.0,
                max_wall_seconds=1.0,
                branching_certificate_ac_objective_ceilings=(100.0,),
            )
        with self.assertRaisesRegex(ValueError, "must be finite"):
            executor.solve_batch(
                (_context(),),
                (0,),
                "M",
                3,
                5.0,
                max_wall_seconds=1.0,
                branching_certificate=True,
                branching_certificate_ac_objective_ceilings=(math.inf,),
            )

    def test_expired_oracle_batch_preserves_declared_scenario_width(self):
        contexts = (_context("first"), _context("second"))
        executor = luo_module._ScenarioOracleExecutor(
            workers=2,
            backend="auto",
            ac_solver_threads_per_worker=1,
        )
        with patch.object(
            luo_module.time,
            "perf_counter",
            side_effect=(0.0, 1.0, 1.0),
        ):
            batch = executor.solve_batch(
                contexts,
                (0,),
                "B4",
                7,
                5.0,
                max_wall_seconds=0.5,
            )

        self.assertEqual(
            tuple(oracle.scenario_name for oracle in batch.oracles),
            ("first", "second"),
        )
        self.assertTrue(
            all(oracle.spatial_status == "WALL_TIME_LIMIT" for oracle in batch.oracles)
        )
        self.assertEqual(batch.effective_workers, 2)

    def test_process_pool_is_sized_to_active_scenarios_not_requested_ceiling(self):
        pool = SimpleNamespace(shutdown=lambda **_kwargs: None)
        executor = luo_module._ScenarioOracleExecutor(
            workers=8,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
        )
        with patch.object(
            luo_module,
            "ProcessPoolExecutor",
            return_value=pool,
        ) as process_pool:
            self.assertIs(executor._process_pool(2), pool)

        self.assertEqual(process_pool.call_args.kwargs["max_workers"], 2)
        self.assertIsNone(
            process_pool.call_args.kwargs["max_tasks_per_child"]
        )
        executor.close()

    def test_single_scenario_recycling_uses_spawn_pool_and_child_task_cap(self):
        pool = SimpleNamespace(shutdown=lambda **_kwargs: None)
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="auto",
            ac_solver_threads_per_worker=4,
            max_tasks_per_child=4,
        )
        with patch.object(
            luo_module,
            "ProcessPoolExecutor",
            return_value=pool,
        ) as process_pool:
            self.assertIs(executor._process_pool(1), pool)

        self.assertEqual(executor.backend, "spawn_process")
        self.assertEqual(process_pool.call_args.kwargs["max_workers"], 1)
        self.assertEqual(
            process_pool.call_args.kwargs["max_tasks_per_child"],
            4,
        )
        executor.close()

    def test_single_scenario_recycling_routes_oracle_through_process_pool(self):
        context = _context("isolated")
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="auto",
            ac_solver_threads_per_worker=4,
            max_tasks_per_child=4,
        )

        def execute(task):
            return luo_module._incomplete_scenario_oracle(
                task.context,
                task.tap_vector,
                task.method,
                status="ISOLATED_TEST",
            )

        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            patch.object(executor, "_process_pool", return_value=pool),
            patch.object(
                luo_module,
                "_execute_scenario_oracle_task",
                side_effect=execute,
            ),
        ):
            batch = executor.solve_batch(
                (context,),
                (0,),
                "M",
                3,
                5.0,
                max_wall_seconds=10.0,
            )

        self.assertEqual(batch.oracles[0].spatial_status, "ISOLATED_TEST")
        self.assertEqual(batch.effective_workers, 1)

    def test_recycled_spawn_worker_resets_cvxpy_process_lifecycle(self):
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
            max_tasks_per_child=1,
        )
        try:
            pool = executor._process_pool(1)
            first = pool.submit(_spawned_cvxpy_probe).result(timeout=30.0)
            second = pool.submit(_spawned_cvxpy_probe).result(timeout=30.0)
        finally:
            executor.close()

        self.assertNotEqual(first[0], second[0])
        for _pid, variable_id, status, objective in (first, second):
            self.assertLess(variable_id, 1_000_000)
            self.assertIn(status, {"optimal", "optimal_inaccurate"})
            self.assertAlmostEqual(objective, 1.0, places=6)

    def test_parallel_completion_order_cannot_reorder_scenario_aggregation(self):
        contexts = (_context("slow_first"), _context("fast_second"))
        second_finished = threading.Event()

        def execute(task):
            if task.context.name == "slow_first":
                self.assertTrue(second_finished.wait(timeout=1.0))
            else:
                second_finished.set()
            return luo_module._incomplete_scenario_oracle(
                task.context,
                task.tap_vector,
                task.method,
                status="TEST",
            )

        executor = luo_module._ScenarioOracleExecutor(
            workers=2,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
        )
        with (
            ThreadPoolExecutor(max_workers=2) as pool,
            patch.object(executor, "_process_pool", return_value=pool),
            patch.object(
                luo_module,
                "_execute_scenario_oracle_task",
                side_effect=execute,
            ),
        ):
            batch = executor.solve_batch(
                contexts,
                (0,),
                "M",
                3,
                5.0,
                max_wall_seconds=None,
            )

        self.assertEqual(
            tuple(oracle.scenario_name for oracle in batch.oracles),
            ("slow_first", "fast_second"),
        )

    def test_scenario_oracle_exceptions_propagate(self):
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="sequential",
            ac_solver_threads_per_worker=1,
        )
        with patch.object(
            luo_module,
            "_execute_scenario_oracle_task",
            side_effect=RuntimeError("modeling failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "modeling failure"):
                executor.solve_batch(
                    (_context(),),
                    (0,),
                    "B4",
                    3,
                    5.0,
                    max_wall_seconds=None,
                )

    def test_worker_startup_is_debited_from_the_wave_wall_budget(self):
        task = luo_module._ScenarioOracleTask(
            context=_context(),
            tap_vector=(0,),
            method="B4",
            max_spatial_nodes=3,
            oracle_ac_time_limit_seconds=5.0,
            max_wall_seconds=2.0,
            wall_deadline=10.0,
            ac_solver_threads=1,
            branching_certificate=False,
        )
        with (
            patch.object(luo_module.time, "perf_counter", return_value=10.1),
            patch.object(
                luo_module,
                "_solve_oracle",
                side_effect=AssertionError("expired task entered the solver"),
            ),
        ):
            oracle = luo_module._execute_scenario_oracle_task(task)

        self.assertEqual(oracle.spatial_status, "WALL_TIME_LIMIT")
        self.assertEqual(oracle.coverage_status, "PARTIAL")

    def test_final_master_ac_recovery_uses_only_residual_task_budget(self):
        warm_start = SimpleNamespace(name="root_warm_start")
        ac_result = SimpleNamespace(status="OPTIMAL", objective=99.0)
        task = luo_module._ScenarioACRecoveryTask(
            context=_context(),
            tap_vector=(1,),
            oracle_ac_time_limit_seconds=17.0,
            wall_deadline=10.0,
            ac_solver_threads=2,
            warm_start=warm_start,
        )
        with (
            patch.object(
                luo_module.time,
                "perf_counter",
                side_effect=(4.0, 5.0),
            ),
            patch.object(
                luo_module,
                "solve_fixed_tap_acopf",
                return_value=ac_result,
            ) as solve_ac,
        ):
            recovered = luo_module._execute_scenario_ac_recovery_task(task)

        self.assertIs(recovered.ac_result, ac_result)
        self.assertEqual(recovered.wall_seconds, 1.0)
        self.assertEqual(solve_ac.call_args.kwargs["time_limit_seconds"], 6.0)
        self.assertIs(solve_ac.call_args.kwargs["warm_start"], warm_start)
        options = solve_ac.call_args.kwargs["solve_options"]
        self.assertTrue(options.feasibility_focus)
        self.assertEqual(options.solution_limit, 1)
        self.assertEqual(options.threads, 2)

    def test_final_master_ac_quality_recovery_does_not_stop_at_first_solution(self):
        task = luo_module._ScenarioACRecoveryTask(
            context=_context(),
            tap_vector=(1,),
            oracle_ac_time_limit_seconds=17.0,
            wall_deadline=10.0,
            ac_solver_threads=2,
            warm_start=None,
            improve_upper_bound=True,
        )
        with (
            patch.object(
                luo_module.time,
                "perf_counter",
                side_effect=(4.0, 5.0),
            ),
            patch.object(
                luo_module,
                "solve_fixed_tap_acopf",
                return_value=SimpleNamespace(status="OPTIMAL", objective=99.0),
            ) as solve_ac,
        ):
            luo_module._execute_scenario_ac_recovery_task(task)

        options = solve_ac.call_args.kwargs["solve_options"]
        self.assertTrue(options.feasibility_focus)
        self.assertIsNone(options.solution_limit)
        self.assertEqual(options.threads, 2)

    def test_parallel_final_master_ac_recovery_preserves_scenario_order(self):
        contexts = (_context("slow_first"), _context("fast_second"))
        second_finished = threading.Event()

        def execute(task):
            if task.context.name == "slow_first":
                self.assertTrue(second_finished.wait(timeout=1.0))
            else:
                second_finished.set()
            return luo_module._ScenarioACRecoveryResult(
                scenario_name=task.context.name,
                ac_result=SimpleNamespace(
                    status="OPTIMAL",
                    objective=2.0 if task.improve_upper_bound else 1.0,
                ),
                wall_seconds=1.0,
            )

        executor = luo_module._ScenarioOracleExecutor(
            workers=2,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
        )
        with (
            ThreadPoolExecutor(max_workers=2) as pool,
            patch.object(executor, "_process_pool", return_value=pool),
            patch.object(
                luo_module,
                "_execute_scenario_ac_recovery_task",
                side_effect=execute,
            ),
        ):
            batch = executor.solve_ac_recovery_batch(
                contexts,
                (1,),
                5.0,
                max_wall_seconds=10.0,
                warm_starts=(None, None),
                improve_upper_bounds=(True, False),
            )

        self.assertEqual(
            tuple(result.scenario_name for result in batch.results),
            ("slow_first", "fast_second"),
        )
        self.assertEqual(batch.effective_workers, 2)
        self.assertEqual(batch.work_seconds, 2.0)
        self.assertEqual(
            tuple(result.ac_result.objective for result in batch.results),
            (2.0, 1.0),
        )

    def test_invalid_ac_recovery_cannot_replace_a_scenario_upper_bound(self):
        original = luo_module._incomplete_scenario_oracle(
            _context(),
            (1,),
            "M",
            status="WALL_TIME_LIMIT",
        )
        invalid = luo_module._ScenarioACRecoveryResult(
            scenario_name="nominal",
            ac_result=SimpleNamespace(
                status="SOLUTION_LIMIT_WITH_SOLUTION",
                objective=99.0,
                max_power_balance_residual_mva=1e-3,
                max_limit_violation=0.0,
            ),
            wall_seconds=1.0,
        )

        merged = luo_module._merge_final_master_ac_recovery(
            (original,),
            (0,),
            (invalid,),
        )

        self.assertIs(merged[0], original)
        self.assertTrue(math.isinf(merged[0].upper_bound))

    def test_worse_physical_ac_recovery_cannot_replace_an_existing_upper_bound(self):
        original = replace(
            luo_module._incomplete_scenario_oracle(
                _context(),
                (1,),
                "M",
                status="WALL_TIME_LIMIT",
            ),
            upper_bound=99.0,
            ac_status="OPTIMAL",
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
        )
        worse = luo_module._ScenarioACRecoveryResult(
            scenario_name="nominal",
            ac_result=SimpleNamespace(
                status="TIME_LIMIT_WITH_SOLUTION",
                objective=100.0,
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            ),
            wall_seconds=1.0,
        )

        merged = luo_module._merge_final_master_ac_recovery(
            (original,),
            (0,),
            (worse,),
        )

        self.assertIs(merged[0], original)
        self.assertEqual(merged[0].upper_bound, 99.0)

    def test_final_master_recovery_request_is_direction_independent(self):
        good = SimpleNamespace(
            lower_bound=100.0,
            upper_bound=100.001,
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
        )
        poor = SimpleNamespace(
            lower_bound=100.0,
            upper_bound=120.0,
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
        )
        missing = SimpleNamespace(
            lower_bound=100.0,
            upper_bound=math.inf,
            ac_balance_residual=math.inf,
            ac_limit_violation=math.inf,
        )

        requests = luo_module._final_master_ac_recovery_requests(
            (0, 1, 2),
            (good, poor, missing),
            1e-4,
        )

        self.assertEqual(
            requests,
            (
                (1, "LOW_QUALITY_FINITE_UPPER_BOUND"),
                (2, "MISSING_UPPER_BOUND"),
            ),
        )

    def test_context_reserves_outer_wall_time_after_perspective_floor(self):
        scenario_study = object()
        floor = SimpleNamespace(floor_value=0.0)
        pool = SimpleNamespace()
        with (
            patch.object(luo_module, "_scale_loads", return_value=scenario_study),
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(
                luo_module,
                "build_matpower_perspective_root_floor",
                return_value=floor,
            ),
            patch.object(
                luo_module,
                "build_matpower_perspective_obbt_pool",
                return_value=pool,
            ) as build_pool,
            patch.object(luo_module.time, "perf_counter", return_value=20.0),
        ):
            contexts = luo_module._build_scenario_contexts(
                object(),
                "M",
                (1.0,),
                0.9,
                ("cij_0",),
                deadline=100.0,
                perspective_obbt_wall_fraction=0.25,
            )

        self.assertEqual(contexts[0].pobbt, pool)
        self.assertEqual(
            build_pool.call_args.kwargs["max_wall_seconds"],
            20.0,
        )

    def test_scenarios_share_one_pobbt_budget_instead_of_compounding_it(self):
        scenario_study = object()
        floor = SimpleNamespace(floor_value=0.0)
        with (
            patch.object(luo_module, "_scale_loads", return_value=scenario_study),
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(
                luo_module,
                "build_matpower_perspective_root_floor",
                return_value=floor,
            ),
            patch.object(
                luo_module,
                "build_matpower_perspective_obbt_pool",
                side_effect=(SimpleNamespace(), SimpleNamespace()),
            ) as build_pool,
            patch.object(
                luo_module.time,
                "perf_counter",
                side_effect=(20.0, 20.0, 30.0),
            ),
        ):
            luo_module._build_scenario_contexts(
                object(),
                "M",
                (0.9, 1.1),
                0.9,
                ("cij_0",),
                deadline=100.0,
                perspective_obbt_wall_fraction=0.25,
            )

        self.assertEqual(
            tuple(
                call.kwargs["max_wall_seconds"]
                for call in build_pool.call_args_list
            ),
            (10.0, 10.0),
        )

    def test_single_scenario_pobbt_uses_full_stage_core_budget(self):
        prepared = luo_module._PreparedScenario(
            index=0,
            name="single",
            multiplier=1.0,
            study=object(),
            root_bounds={},
            perspective=SimpleNamespace(floor_value=0.0),
        )
        executor = luo_module._ScenarioOracleExecutor(
            workers=1,
            backend="sequential",
            ac_solver_threads_per_worker=4,
        )
        with patch.object(
            luo_module,
            "build_matpower_perspective_obbt_pool",
            return_value=SimpleNamespace(),
        ) as build_pool:
            luo_module._build_scenario_pobbt_pools(
                (prepared,),
                core_weight=0.9,
                anchor_interaction_order=2,
                variable_names=("cij_0",),
                deadline=None,
                scenario_executor=executor,
            )

        self.assertEqual(build_pool.call_args.kwargs["parallel_workers"], 4)

    def test_parallel_context_stages_preserve_declared_scenario_order(self):
        root_barrier = threading.Barrier(2)
        pobbt_barrier = threading.Barrier(2)
        floor = SimpleNamespace(floor_value=0.0)
        pools = {
            "load_0_0.9": SimpleNamespace(name="first_pool"),
            "load_1_1.1": SimpleNamespace(name="second_pool"),
        }

        def prepare(task):
            root_barrier.wait(timeout=1.0)
            return luo_module._PreparedScenario(
                index=task.index,
                name=task.name,
                multiplier=task.multiplier,
                study=f"study_{task.index}",
                root_bounds={},
                perspective=floor,
            )

        def prepare_pobbt(task):
            self.assertIsNone(task.max_wall_seconds)
            self.assertIsNotNone(task.wall_deadline)
            pobbt_barrier.wait(timeout=1.0)
            return pools[task.prepared.name]

        executor = luo_module._ScenarioOracleExecutor(
            workers=2,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
        )
        with (
            ThreadPoolExecutor(max_workers=2) as pool,
            patch.object(executor, "_process_pool", return_value=pool),
            patch.object(luo_module, "_prepare_scenario", side_effect=prepare),
            patch.object(
                luo_module,
                "_prepare_scenario_pobbt",
                side_effect=prepare_pobbt,
            ),
        ):
            contexts = luo_module._build_scenario_contexts(
                object(),
                "M",
                (0.9, 1.1),
                0.9,
                ("cij_0",),
                deadline=luo_module.time.perf_counter() + 10.0,
                perspective_obbt_wall_fraction=0.25,
                scenario_executor=executor,
            )

        self.assertEqual(
            tuple(context.name for context in contexts),
            ("load_0_0.9", "load_1_1.1"),
        )
        self.assertEqual(
            tuple(context.study for context in contexts),
            ("study_0", "study_1"),
        )
        self.assertEqual(
            tuple(context.pobbt.name for context in contexts),
            ("first_pool", "second_pool"),
        )

    def test_b3_fixed_ac_receives_per_solve_budget(self):
        node = _dual_node()
        ac = SimpleNamespace(
            status="OPTIMAL",
            objective=100.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )
        with (
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(luo_module, "solve_matpower_kocuk_node", return_value=node),
            patch.object(luo_module, "solve_fixed_tap_acopf", return_value=ac) as solve_ac,
        ):
            oracle = luo_module._solve_oracle(
                _context(),
                (0,),
                "B3",
                31,
                17.5,
                ac_solver_threads=2,
            )

        self.assertEqual(oracle.upper_bound, 100.0)
        self.assertEqual(solve_ac.call_args.kwargs["time_limit_seconds"], 17.5)
        self.assertEqual(
            solve_ac.call_args.kwargs["solve_options"].threads,
            2,
        )
        self.assertTrue(
            solve_ac.call_args.kwargs["solve_options"].feasibility_focus
        )
        self.assertEqual(
            solve_ac.call_args.kwargs["solve_options"].solution_limit,
            1,
        )

    def test_spatial_and_branch_certificate_receive_per_solve_budget(self):
        node = _dual_node()
        spatial = SimpleNamespace(
            lower_bound=98.0,
            upper_bound=100.0,
            status="PASS",
            solved_nodes=1,
            coverage=SimpleNamespace(status="PASS"),
            leaves=(SimpleNamespace(node=node),),
            obbt_problem_count=2,
            cycle_cut_count=3,
            edge_minor_cut_count=4,
            angle_envelope_count=5,
            parametric_obbt_cut_count=6,
            obbt_solver_failure_count=0,
            traces=(),
            ac_result=SimpleNamespace(
                status="OPTIMAL",
                max_power_balance_residual_mva=0.0,
                max_limit_violation=0.0,
            ),
        )
        with (
            patch.object(luo_module, "build_matpower_root_bounds", return_value={}),
            patch.object(
                luo_module,
                "solve_matpower_fixed_tap_spatial_bnb",
                return_value=spatial,
            ) as solve_spatial,
        ):
            luo_module._solve_oracle(
                _context(),
                (0,),
                "B5",
                1,
                19.0,
                max_wall_seconds=7.0,
                ac_solver_threads=2,
            )
            luo_module._solve_branching_certificate_oracle(
                _context(),
                (0,),
                "M",
                31,
                23.0,
                max_wall_seconds=11.0,
                ac_solver_threads=3,
                relative_gap_tolerance=0.01,
                ac_objective_ceiling=99.5,
            )

        self.assertEqual(solve_spatial.call_count, 2)
        self.assertEqual(
            [call.kwargs["ac_time_limit_seconds"] for call in solve_spatial.call_args_list],
            [19.0, 23.0],
        )
        self.assertEqual(
            [call.kwargs["max_wall_seconds"] for call in solve_spatial.call_args_list],
            [7.0, 11.0],
        )
        self.assertEqual(
            [
                call.kwargs["relative_gap_tolerance"]
                for call in solve_spatial.call_args_list
            ],
            [1e-7, 0.01],
        )
        self.assertEqual(
            [
                call.kwargs["ac_solve_options"].threads
                for call in solve_spatial.call_args_list
            ],
            [2, 3],
        )
        self.assertTrue(all(
            call.kwargs["ac_solve_options"].feasibility_focus
            for call in solve_spatial.call_args_list
        ))
        self.assertEqual(
            [
                call.kwargs["ac_solve_options"].solution_limit
                for call in solve_spatial.call_args_list
            ],
            [1, 1],
        )
        self.assertEqual(
            [
                call.kwargs["ac_solve_options"].objective_ceiling
                for call in solve_spatial.call_args_list
            ],
            [None, 99.5],
        )

    def test_declared_epsilon_reaches_branching_certificate_task(self):
        task = luo_module._ScenarioOracleTask(
            context=_context(),
            tap_vector=(0,),
            method="M",
            max_spatial_nodes=31,
            oracle_ac_time_limit_seconds=5.0,
            max_wall_seconds=None,
            wall_deadline=None,
            ac_solver_threads=1,
            branching_certificate=True,
            main_oracle_relative_gap_tolerance=0.01,
        )
        sentinel = object()
        with patch.object(
            luo_module,
            "_solve_branching_certificate_oracle",
            return_value=sentinel,
        ) as solve_certificate:
            result = luo_module._execute_scenario_oracle_task(task)

        self.assertIs(result, sentinel)
        self.assertEqual(
            solve_certificate.call_args.kwargs["relative_gap_tolerance"],
            0.01,
        )


if __name__ == "__main__":
    unittest.main()
