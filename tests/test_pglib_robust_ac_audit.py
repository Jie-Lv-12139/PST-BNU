import unittest
from types import SimpleNamespace
from unittest.mock import call, patch

import pst_decomp.pglib_robust_ac_audit as audit_module
from pst_decomp.matpower_luo_support import scale_matpower_loads
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.pglib_robust_ac_audit import (
    build_pglib_robust_ac_audit,
    run_pglib_robust_ac_audit,
)


def _ac_result(tap, objective, lower_bound=None, *, status="OPTIMAL"):
    lower = objective if lower_bound is None else lower_bound
    return SimpleNamespace(
        status=status,
        tap_vector=tuple(tap),
        objective=float(objective),
        lower_bound=float(lower),
        runtime_seconds=0.1,
        max_power_balance_residual_mva=1e-10,
        max_limit_violation=0.0,
    )


class PGLibRobustACAuditTests(unittest.TestCase):
    def test_truth_aggregates_each_tap_before_certifying_identity(self):
        audit = build_pglib_robust_ac_audit(
            (
                (_ac_result((-1,), 10.0), _ac_result((-1,), 20.0)),
                (_ac_result((1,), 16.0), _ac_result((1,), 16.0)),
            ),
            scenario_names=("low", "high"),
            scenario_load_multipliers=(0.9, 1.1),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.4,
            audit_kind="TRUTH",
        )

        rows = {row.tap_vector: row for row in audit.tap_rows}
        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.best_feasible_tap_vector, (1,))
        self.assertEqual(audit.certified_truth_tap_vector, (1,))
        self.assertAlmostEqual(audit.certified_truth_objective, 16.0)
        self.assertAlmostEqual(rows[(-1,)].upper_bound, 17.0)
        self.assertAlmostEqual(rows[(-1,)].lower_bound, 17.0)
        self.assertEqual(rows[(-1,)].upper_worst_case_probabilities, (0.3, 0.7))
        self.assertAlmostEqual(rows[(1,)].upper_bound, 16.0)
        self.assertEqual(audit.surviving_tap_vectors, ((1,),))
        self.assertGreater(audit.winner_dominance_margin, 0.0)
        self.assertEqual(audit.coverage_status, "COMPLETE")
        self.assertTrue(audit.objective_gap_closed)
        self.assertTrue(audit.tap_identity_certified)

    def test_scenario_bounds_are_aggregated_with_their_own_worst_case_rows(self):
        audit = build_pglib_robust_ac_audit(
            (
                (
                    _ac_result((0,), 20.0, 19.0),
                    _ac_result((0,), 30.0, 8.0),
                ),
            ),
            scenario_names=("low", "high"),
            scenario_load_multipliers=(0.9, 1.1),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.4,
            audit_kind="BASELINE",
        )

        row, = audit.tap_rows
        self.assertEqual(audit.status, "PASS")
        self.assertAlmostEqual(row.upper_bound, 27.0)
        self.assertAlmostEqual(row.lower_bound, 15.7)
        self.assertEqual(row.upper_worst_case_probabilities, (0.3, 0.7))
        self.assertAlmostEqual(row.lower_worst_case_probabilities[0], 0.7)
        self.assertAlmostEqual(row.lower_worst_case_probabilities[1], 0.3)
        self.assertAlmostEqual(row.gap_percent, 100.0 * 11.3 / 27.0)
        self.assertIsNone(audit.certified_truth_tap_vector)

    def test_incomplete_scenario_cannot_create_a_truth_certificate(self):
        incomplete = _ac_result(
            (-1,),
            float("inf"),
            float("-inf"),
            status="TIME_LIMIT_NO_SOLUTION",
        )
        audit = build_pglib_robust_ac_audit(
            (
                (_ac_result((-1,), 10.0), incomplete),
                (_ac_result((1,), 12.0), _ac_result((1,), 12.0)),
            ),
            scenario_names=("low", "high"),
            scenario_load_multipliers=(0.9, 1.1),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.0,
            audit_kind="TRUTH",
        )

        self.assertEqual(audit.status, "PARTIAL")
        self.assertEqual(audit.coverage_status, "INCOMPLETE")
        self.assertIsNone(audit.certified_truth_tap_vector)
        self.assertEqual(audit.termination_reason, "incomplete_tap_coverage")

    def test_active_scenario_infeasibility_eliminates_the_whole_tap(self):
        infeasible = _ac_result(
            (-1,),
            float("inf"),
            float("inf"),
            status="INFEASIBLE",
        )
        audit = build_pglib_robust_ac_audit(
            (
                (_ac_result((-1,), 10.0), infeasible),
                (_ac_result((1,), 12.0), _ac_result((1,), 12.0)),
            ),
            scenario_names=("low", "high"),
            scenario_load_multipliers=(0.9, 1.1),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.0,
            audit_kind="TRUTH",
        )

        rows = {row.tap_vector: row for row in audit.tap_rows}
        self.assertEqual(rows[(-1,)].solver_status, "ROBUST_INFEASIBLE")
        self.assertEqual(rows[(-1,)].lower_bound, float("inf"))
        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.certified_truth_tap_vector, (1,))
        self.assertEqual(audit.eliminated_tap_vectors, ((-1,),))

    def test_equal_robust_taps_leave_identity_open(self):
        audit = build_pglib_robust_ac_audit(
            (
                (_ac_result((-1,), 10.0), _ac_result((-1,), 10.0)),
                (_ac_result((1,), 10.0), _ac_result((1,), 10.0)),
            ),
            scenario_names=("low", "high"),
            scenario_load_multipliers=(0.9, 1.1),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.2,
            audit_kind="TRUTH",
        )

        self.assertTrue(audit.objective_gap_closed)
        self.assertFalse(audit.tap_identity_certified)
        self.assertEqual(audit.status, "PARTIAL")
        self.assertIsNone(audit.certified_truth_tap_vector)
        self.assertEqual(audit.termination_reason, "tap_identity_open")

    def test_shared_total_budget_rolls_forward_between_b0_scenarios(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        scenarios = (
            scale_matpower_loads(study, 0.98),
            scale_matpower_loads(study, 1.02),
        )
        result = _ac_result((0,), 10.0)
        with (
            patch.object(
                audit_module.time,
                "perf_counter",
                side_effect=(100.0, 100.0, 102.0, 104.0),
            ),
            patch.object(
                audit_module,
                "solve_fixed_tap_acopf",
                return_value=result,
            ) as solve_ac,
        ):
            audit = run_pglib_robust_ac_audit(
                scenarios,
                tap_vectors=((0,),),
                scenario_names=("low", "high"),
                scenario_load_multipliers=(0.98, 1.02),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
                audit_kind="BASELINE",
                ac_time_limit_seconds=10.0,
                budget_policy="SHARED_TOTAL",
            )

        self.assertEqual(audit.ac_oracle_calls, 2)
        self.assertEqual(audit.wall_seconds, 4.0)
        solve_ac.assert_has_calls((
            call(scenarios[0], (0,), time_limit_seconds=5.0),
            call(scenarios[1], (0,), time_limit_seconds=8.0),
        ))

    def test_exhaustive_truth_budget_is_explicitly_per_tap_scenario(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        scenarios = (
            scale_matpower_loads(study, 0.98),
            scale_matpower_loads(study, 1.02),
        )

        def solve_ac(_study, tap, *, time_limit_seconds):
            self.assertEqual(time_limit_seconds, 7.0)
            return _ac_result(tap, 10.0 + abs(tap[0]))

        audit = run_pglib_robust_ac_audit(
            scenarios,
            tap_vectors=((-1,), (0,), (1,)),
            scenario_names=("low", "high"),
            scenario_load_multipliers=(0.98, 1.02),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.2,
            audit_kind="TRUTH",
            ac_time_limit_seconds=7.0,
            budget_policy="PER_TAP_SCENARIO",
            solve_ac=solve_ac,
        )

        self.assertEqual(audit.ac_oracle_calls, 6)
        self.assertEqual(audit.best_feasible_tap_vector, (0,))
        self.assertEqual(audit.certified_truth_tap_vector, (0,))

    def test_parallel_truth_preserves_tap_major_order_and_records_resources(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        scenarios = (
            scale_matpower_loads(study, 0.98),
            scale_matpower_loads(study, 1.02),
        )

        class InlinePool:
            def __init__(self, *, max_workers, mp_context):
                self.max_workers = max_workers

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def map(self, function, tasks):
                return tuple(function(task) for task in tasks)

        def solve_task(task):
            scenario_offset = (
                0.1 if task.study.network.buses[0].pd_mw
                < study.network.buses[0].pd_mw else 0.2
            )
            return _ac_result(
                task.tap_vector,
                10.0 + abs(task.tap_vector[0]) + scenario_offset,
            )

        with (
            patch.object(audit_module, "ProcessPoolExecutor", InlinePool),
            patch.object(
                audit_module,
                "_solve_parallel_ac_task",
                side_effect=solve_task,
            ),
        ):
            audit = run_pglib_robust_ac_audit(
                scenarios,
                tap_vectors=((-1,), (0,), (1,)),
                scenario_names=("low", "high"),
                scenario_load_multipliers=(0.98, 1.02),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
                audit_kind="TRUTH",
                ac_time_limit_seconds=7.0,
                budget_policy="PER_TAP_SCENARIO",
                parallel_workers=4,
                parallel_backend="spawn_process",
                solver_threads_per_worker=1,
            )

        self.assertEqual(
            tuple(row.tap_vector for row in audit.tap_rows),
            ((-1,), (0,), (1,)),
        )
        self.assertEqual(audit.parallel_workers_requested, 4)
        self.assertEqual(audit.parallel_workers_effective, 4)
        self.assertEqual(audit.parallel_backend, "spawn_process")
        self.assertEqual(audit.solver_threads_per_worker, 1)
        self.assertEqual(audit.ac_oracle_calls, 6)

    def test_parallel_truth_rejects_shared_budget_and_injected_solver(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        scenarios = (study,)
        common = {
            "scenario_studies": scenarios,
            "tap_vectors": ((0,),),
            "scenario_names": ("nominal",),
            "scenario_load_multipliers": (1.0,),
            "nominal_probabilities": (1.0,),
            "total_variation_radius": 0.2,
            "ac_time_limit_seconds": 7.0,
            "parallel_workers": 2,
        }
        with self.assertRaisesRegex(ValueError, "per-tap-scenario"):
            run_pglib_robust_ac_audit(
                **common,
                audit_kind="BASELINE",
                budget_policy="SHARED_TOTAL",
            )
        with self.assertRaisesRegex(ValueError, "injected solver"):
            run_pglib_robust_ac_audit(
                **common,
                audit_kind="TRUTH",
                budget_policy="PER_TAP_SCENARIO",
                solve_ac=lambda *_args, **_kwargs: None,
            )

    def test_expired_shared_budget_records_unsolved_rows_without_oracle_calls(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        scenarios = (
            scale_matpower_loads(study, 0.98),
            scale_matpower_loads(study, 1.02),
        )
        with (
            patch.object(
                audit_module.time,
                "perf_counter",
                side_effect=(100.0, 111.0, 112.0, 113.0),
            ),
            patch.object(
                audit_module,
                "solve_fixed_tap_acopf",
                side_effect=AssertionError("expired B0 started an AC solve"),
            ) as solve_ac,
        ):
            audit = run_pglib_robust_ac_audit(
                scenarios,
                tap_vectors=((0,),),
                scenario_names=("low", "high"),
                scenario_load_multipliers=(0.98, 1.02),
                nominal_probabilities=(0.5, 0.5),
                total_variation_radius=0.2,
                audit_kind="BASELINE",
                ac_time_limit_seconds=10.0,
                budget_policy="SHARED_TOTAL",
            )

        solve_ac.assert_not_called()
        self.assertEqual(audit.ac_oracle_calls, 0)
        self.assertEqual(audit.status, "PARTIAL")
        self.assertEqual(audit.coverage_status, "INCOMPLETE")

    def test_case5_solver_backed_robust_truth_closes_at_a_nonzero_tap(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        scenarios = (
            scale_matpower_loads(study, 0.98),
            scale_matpower_loads(study, 1.02),
        )

        audit = run_pglib_robust_ac_audit(
            scenarios,
            tap_vectors=tuple(study.tap_vectors()),
            scenario_names=("load_0_0.98", "load_1_1.02"),
            scenario_load_multipliers=(0.98, 1.02),
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.2,
            audit_kind="TRUTH",
            ac_time_limit_seconds=30.0,
            budget_policy="PER_TAP_SCENARIO",
        )

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.coverage_status, "COMPLETE")
        self.assertTrue(audit.objective_gap_closed)
        self.assertTrue(audit.tap_identity_certified)
        self.assertEqual(audit.certified_truth_tap_vector, (-2,))
        self.assertNotEqual(audit.certified_truth_tap_vector, (0,))
        self.assertEqual(audit.ac_oracle_calls, 6)
        self.assertLessEqual(audit.relative_gap, 1e-6)
        self.assertTrue(
            all(row.physical_status == "PASS" for row in audit.tap_rows)
        )


if __name__ == "__main__":
    unittest.main()
