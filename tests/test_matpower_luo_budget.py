import inspect
import math
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.matpower_luo as luo_module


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


def _context():
    return SimpleNamespace(
        name="nominal",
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
            )

        self.assertEqual(oracle.upper_bound, 100.0)
        self.assertEqual(solve_ac.call_args.kwargs["time_limit_seconds"], 17.5)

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
            )
            luo_module._solve_branching_certificate_oracle(
                _context(),
                (0,),
                "M",
                31,
                23.0,
                max_wall_seconds=11.0,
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


if __name__ == "__main__":
    unittest.main()
