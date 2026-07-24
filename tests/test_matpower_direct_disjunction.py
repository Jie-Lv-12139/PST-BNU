import itertools
import inspect
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pst_decomp.matpower_direct_disjunction as direct_disjunction
from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_direct_disjunction import (
    _selector_values,
    solve_matpower_direct_disjunction,
)
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_node
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


class _UnreadableSelector:
    @property
    def value(self):
        raise AssertionError("selector.value was read before status validation")


def fake_direct_model(*, status, objective, selector, lower_bound=None):
    problem = SimpleNamespace(
        status=status,
        value=objective,
        solve=Mock(),
        solver_stats=SimpleNamespace(
            extra_stats=SimpleNamespace(
                ObjBound=objective if lower_bound is None else lower_bound,
            ),
        ),
    )
    return SimpleNamespace(
        problem=problem,
        selector=selector,
        parametric_obbt_cut_count=0,
    )


def build_two_pst_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


class MatpowerDirectDisjunctionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-2, 0, 2))
        cls.direct = solve_matpower_direct_disjunction(
            cls.study,
            ac_time_limit_seconds=300.0,
        )
        bounds = build_matpower_root_bounds(cls.study)
        cls.fixed = tuple(
            solve_matpower_kocuk_node(cls.study, tap_vector, bounds)
            for tap_vector in cls.study.tap_vectors()
        )

    def test_one_misocp_matches_fixed_tap_root_truth(self):
        fixed_best = min(self.fixed, key=lambda row: row.lower_bound)

        self.assertEqual(self.direct.status, "PASS")
        self.assertEqual(self.direct.solver_name, "GUROBI")
        self.assertEqual(self.direct.model_solve_count, 1)
        self.assertEqual(self.direct.ac_oracle_calls, 1)
        self.assertFalse(self.direct.active_path_uses_exhaustive_truth)
        self.assertEqual(
            sum(value >= 0.5 for value in self.direct.selector_values),
            1,
        )
        selected_fixed = next(
            row
            for row in self.fixed
            if row.tap_vector == self.direct.selected_tap_vector
        )
        self.assertLessEqual(
            selected_fixed.lower_bound,
            fixed_best.lower_bound + 2e-4,
        )
        self.assertAlmostEqual(
            self.direct.lower_bound,
            fixed_best.lower_bound,
            delta=1e-3,
        )
        self.assertGreaterEqual(
            self.direct.ac_upper_bound,
            self.direct.lower_bound - 1e-6,
        )

    def test_selector_and_selected_ac_solution_are_independently_audited(self):
        tap_vectors = self.study.tap_vectors()
        selected_index = tap_vectors.index(self.direct.selected_tap_vector)

        self.assertLessEqual(self.direct.selector_integrality_residual, 1e-7)
        self.assertGreaterEqual(self.direct.selector_values[selected_index], 1.0 - 1e-7)
        self.assertEqual(self.direct.ac_result.tap_vector, self.direct.selected_tap_vector)
        self.assertLessEqual(self.direct.ac_result.max_power_balance_residual_mva, 1e-6)
        self.assertLessEqual(self.direct.ac_result.max_limit_violation, 1e-6)

    def test_invalid_time_limit_fails_fast(self):
        for invalid in (0.0, math.nan, math.inf):
            with self.subTest(phase="misocp", invalid=invalid):
                with self.assertRaisesRegex(ValueError, "time limit"):
                    solve_matpower_direct_disjunction(
                        self.study,
                        time_limit_seconds=invalid,
                        ac_time_limit_seconds=300.0,
                    )
            with self.subTest(phase="ac", invalid=invalid):
                with self.assertRaisesRegex(ValueError, "AC recovery time limit"):
                    solve_matpower_direct_disjunction(
                        self.study,
                        ac_time_limit_seconds=invalid,
                    )

    def test_ac_recovery_budget_is_required_at_the_low_level_boundary(self):
        parameter = inspect.signature(
            solve_matpower_direct_disjunction
        ).parameters["ac_time_limit_seconds"]

        self.assertIs(parameter.default, inspect.Parameter.empty)

    def test_parallel_resource_contract_validation(self):
        parameter_cases = (
            ("misocp_solver_threads", "MISOCP solver threads"),
            ("ac_parallel_workers", "AC parallel workers"),
            ("ac_solver_threads_per_worker", "AC solver threads per worker"),
        )
        for parameter, message in parameter_cases:
            for invalid in (None, True, False, 0, -1, 1.5, "2"):
                with self.subTest(parameter=parameter, invalid=invalid):
                    with self.assertRaisesRegex(ValueError, message):
                        solve_matpower_direct_disjunction(
                            self.study,
                            ac_time_limit_seconds=5.0,
                            **{parameter: invalid},
                        )

        with self.assertRaisesRegex(ValueError, "exactly one worker"):
            solve_matpower_direct_disjunction(
                self.study,
                ac_time_limit_seconds=5.0,
                ac_parallel_workers=2,
                ac_parallel_backend="sequential",
            )
        with self.assertRaisesRegex(ValueError, "parallel backend"):
            solve_matpower_direct_disjunction(
                self.study,
                ac_time_limit_seconds=5.0,
                ac_parallel_backend="threads",
            )

    def test_misocp_and_ac_recovery_receive_separate_time_limits(self):
        layout = self.study.selector_layout
        selector = [0.0] * layout.width
        for device_index in range(len(layout.block_sizes)):
            selector[layout.block_slice(device_index).start] = 1.0
        selected_tap = layout.decode(selector)
        ac_result = SimpleNamespace(
            status="OPTIMAL",
            objective=15_000.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
            tap_vector=selected_tap,
        )
        model = fake_direct_model(
            status="optimal",
            objective=14_999.0,
            selector=SimpleNamespace(value=selector),
        )

        with (
            patch.object(
                direct_disjunction.cp,
                "installed_solvers",
                return_value=("GUROBI",),
            ),
            patch.object(
                direct_disjunction,
                "build_matpower_root_bounds",
                return_value={},
            ),
            patch.object(
                direct_disjunction,
                "build_matpower_direct_disjunction_model",
                return_value=model,
            ),
            patch.object(
                direct_disjunction,
                "solve_fixed_tap_acopf",
                return_value=ac_result,
            ) as ac_recovery,
        ):
            result = solve_matpower_direct_disjunction(
                self.study,
                time_limit_seconds=17.0,
                ac_time_limit_seconds=5.0,
                misocp_solver_threads=3,
                ac_solver_threads_per_worker=2,
            )

        self.assertEqual(result.selected_tap_vector, selected_tap)
        self.assertEqual(model.problem.solve.call_args.kwargs["TimeLimit"], 17.0)
        self.assertEqual(model.problem.solve.call_args.kwargs["Threads"], 3)
        self.assertEqual(model.problem.solve.call_args.kwargs["OutputFlag"], 0)
        self.assertNotIn("LogFile", model.problem.solve.call_args.kwargs)
        self.assertNotIn("BestBdStop", model.problem.solve.call_args.kwargs)
        self.assertNotIn("NumericFocus", model.problem.solve.call_args.kwargs)
        self.assertEqual(ac_recovery.call_count, 1)
        self.assertEqual(ac_recovery.call_args.args, (self.study, selected_tap))
        self.assertAlmostEqual(
            ac_recovery.call_args.kwargs["time_limit_seconds"],
            5.0,
            delta=0.01,
        )
        self.assertEqual(
            ac_recovery.call_args.kwargs["solve_options"].threads,
            2,
        )
        self.assertEqual(result.misocp_solver_threads, 3)
        self.assertEqual(result.ac_solver_threads_per_worker, 2)
        self.assertEqual(result.ac_parallel_backend, "sequential")

    def test_registered_bound_stop_and_log_path_only_change_solver_options(self):
        layout = self.study.selector_layout
        selector = [0.0] * layout.width
        for device_index in range(len(layout.block_sizes)):
            selector[layout.block_slice(device_index).start] = 1.0
        selected_tap = layout.decode(selector)
        ac_result = SimpleNamespace(
            status="OPTIMAL",
            objective=15_000.0,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
            tap_vector=selected_tap,
        )
        model = fake_direct_model(
            status="optimal",
            objective=14_999.0,
            selector=SimpleNamespace(value=selector),
        )

        with (
            patch.object(
                direct_disjunction.cp,
                "installed_solvers",
                return_value=("GUROBI",),
            ),
            patch.object(
                direct_disjunction,
                "build_matpower_root_bounds",
                return_value={},
            ),
            patch.object(
                direct_disjunction,
                "build_matpower_direct_disjunction_model",
                return_value=model,
            ),
            patch.object(
                direct_disjunction,
                "solve_fixed_tap_acopf",
                return_value=ac_result,
            ),
        ):
            solve_matpower_direct_disjunction(
                self.study,
                time_limit_seconds=17.0,
                ac_time_limit_seconds=5.0,
                solver_log_path="diagnostic.log",
                best_bound_stop=14_500.0,
                numeric_focus=3,
            )

        options = model.problem.solve.call_args.kwargs
        self.assertEqual(options["LogFile"], "diagnostic.log")
        self.assertEqual(options["LogToConsole"], 0)
        self.assertEqual(options["OutputFlag"], 1)
        self.assertEqual(options["BestBdStop"], 14_500.0)
        self.assertEqual(options["NumericFocus"], 3)

    def test_invalid_log_path_and_best_bound_stop_fail_fast(self):
        for value in ("", "   ", 3):
            with self.subTest(log_path=value):
                with self.assertRaisesRegex(ValueError, "log path"):
                    solve_matpower_direct_disjunction(
                        self.study,
                        ac_time_limit_seconds=5.0,
                        solver_log_path=value,
                    )
        for value in (True, math.nan, math.inf, "14500"):
            with self.subTest(best_bound_stop=value):
                with self.assertRaisesRegex(ValueError, "best-bound stop"):
                    solve_matpower_direct_disjunction(
                        self.study,
                        ac_time_limit_seconds=5.0,
                        best_bound_stop=value,
                    )
        for value in (True, -1, 4, 1.0, "3"):
            with self.subTest(numeric_focus=value):
                with self.assertRaisesRegex(ValueError, "numeric focus"):
                    solve_matpower_direct_disjunction(
                        self.study,
                        ac_time_limit_seconds=5.0,
                        numeric_focus=value,
                    )


class MatpowerFactorizedDirectDisjunctionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_two_pst_case5_study()
        cls.layout = cls.study.selector_layout
        bounds = build_matpower_root_bounds(cls.study)
        cls.fixed = tuple(
            solve_matpower_kocuk_node(cls.study, taps, bounds)
            for taps in itertools.product((-1, 0, 1), repeat=2)
        )
        cls.fixed_best = min(cls.fixed, key=lambda row: row.lower_bound)

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("direct B2 materialized Cartesian tap vectors"),
        ):
            cls.direct = solve_matpower_direct_disjunction(
                cls.study,
                ac_time_limit_seconds=300.0,
            )

    def test_two_pst_direct_b2_uses_factorized_selector_without_materialization(self):
        direct = self.direct

        self.assertEqual(direct.status, "PASS")
        self.assertEqual(direct.model_solve_count, 1)
        self.assertEqual(direct.ac_oracle_calls, 1)
        self.assertFalse(direct.active_path_uses_exhaustive_truth)
        self.assertEqual(direct.selector_encoding, "factorized_per_pst_one_hot")
        self.assertEqual(direct.selector_binary_count, 6)
        self.assertEqual(direct.cartesian_tap_vector_count, 9)
        self.assertFalse(direct.active_path_materialized_tap_vectors)
        self.assertEqual(len(direct.selector_values), self.layout.width)
        self.assertLessEqual(direct.selector_integrality_residual, 1e-7)
        for device_index in range(len(self.layout.block_sizes)):
            block = self.layout.block_slice(device_index)
            with self.subTest(device_index=device_index):
                self.assertEqual(
                    sum(value >= 0.5 for value in direct.selector_values[block]),
                    1,
                )

        selected_fixed = next(
            row
            for row in self.fixed
            if row.tap_vector == direct.selected_tap_vector
        )
        self.assertLessEqual(
            selected_fixed.lower_bound,
            self.fixed_best.lower_bound + 2e-4,
        )
        self.assertAlmostEqual(
            direct.lower_bound,
            self.fixed_best.lower_bound,
            delta=1e-3,
        )
        self.assertLessEqual(direct.lower_bound, direct.ac_upper_bound + 1e-6)
        self.assertEqual(direct.ac_result.tap_vector, direct.selected_tap_vector)
        self.assertLessEqual(direct.ac_result.max_power_balance_residual_mva, 1e-6)
        self.assertLessEqual(direct.ac_result.max_limit_violation, 1e-6)


class MatpowerDirectIncumbentStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_two_pst_case5_study()
        cls.layout = cls.study.selector_layout

    def _solve_with_model(self, model, ac_result=None):
        with (
            patch.object(
                direct_disjunction.cp,
                "installed_solvers",
                return_value=("GUROBI",),
            ),
            patch.object(
                direct_disjunction,
                "build_matpower_root_bounds",
                return_value={},
            ),
            patch.object(
                direct_disjunction,
                "build_matpower_direct_disjunction_model",
                return_value=model,
            ),
            patch.object(
                direct_disjunction,
                "solve_fixed_tap_acopf",
                return_value=ac_result,
            ) as ac_recovery,
        ):
            try:
                outcome = solve_matpower_direct_disjunction(
                    self.study,
                    ac_time_limit_seconds=300.0,
                )
            except Exception as exc:
                outcome = exc
        return outcome, ac_recovery.call_count

    def test_nonfinite_or_missing_incumbent_never_reads_selector_or_calls_ac(self):
        cases = (
            ("infeasible", None, _UnreadableSelector()),
            ("unbounded", -math.inf, _UnreadableSelector()),
            ("optimal", math.nan, _UnreadableSelector()),
            ("optimal", 14999.0, SimpleNamespace(value=None)),
            ("user_limit", 14999.0, SimpleNamespace(value=None)),
        )
        for status, objective, selector in cases:
            with self.subTest(status=status, objective=objective):
                model = fake_direct_model(
                    status=status,
                    objective=objective,
                    selector=selector,
                )

                outcome, ac_calls = self._solve_with_model(model)

                self.assertIsInstance(outcome, ValueError)
                self.assertIn(status, str(outcome))
                self.assertEqual(ac_calls, 0)

    def test_optimal_invalid_or_fractional_block_selector_never_calls_ac(self):
        invalid_selectors = (
            (1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
            (1.0, 0.0, 0.0, 0.5, 0.5, 0.0),
        )
        for selector_values in invalid_selectors:
            with self.subTest(selector_values=selector_values):
                model = fake_direct_model(
                    status="optimal",
                    objective=14999.0,
                    selector=SimpleNamespace(value=selector_values),
                )

                outcome, ac_calls = self._solve_with_model(model)

                self.assertIsInstance(outcome, ValueError)
                self.assertEqual(ac_calls, 0)

    def test_user_limit_with_valid_incumbent_performs_one_ac_recovery(self):
        selected_tap = (-1, 1)
        model = fake_direct_model(
            status="user_limit",
            objective=14999.75,
            lower_bound=14999.5,
            selector=SimpleNamespace(value=self.layout.encode(selected_tap)),
        )
        ac_result = SimpleNamespace(
            status="OPTIMAL",
            objective=15000.0,
            tap_vector=selected_tap,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
        )

        outcome, ac_calls = self._solve_with_model(model, ac_result)

        self.assertNotIsInstance(outcome, Exception)
        self.assertEqual(ac_calls, 1)
        self.assertEqual(outcome.status, "PARTIAL")
        self.assertEqual(outcome.solver_status, "user_limit")
        self.assertEqual(outcome.selected_tap_vector, selected_tap)


class MatpowerDirectSelectorHelperTests(unittest.TestCase):
    def test_selector_values_rejects_invalid_width_and_nonfinite_entries(self):
        invalid = (
            ((1.0, 0.0), 3),
            ((1.0, 0.0, float("nan")), 3),
            ((1.0, 0.0, float("inf")), 3),
        )
        for values, expected_width in invalid:
            with self.subTest(values=values):
                with self.assertRaisesRegex(ValueError, "selector is invalid"):
                    _selector_values(values, expected_width)


if __name__ == "__main__":
    unittest.main()
