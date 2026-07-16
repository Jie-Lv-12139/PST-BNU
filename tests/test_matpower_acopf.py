import unittest
from dataclasses import replace
from pathlib import Path

from pst_decomp.matpower_acopf import (
    MatpowerACOPFSolveOptions,
    MatpowerACOPFWarmStart,
    solve_fixed_tap_acopf,
)
from pst_decomp.matpower_case import (
    MatpowerBranch,
    MatpowerBus,
    MatpowerCase,
    MatpowerGenerator,
    MatpowerGeneratorCost,
    load_pglib_case,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_socp import solve_fixed_tap_socp_relaxation
from pst_decomp.matpower_semantics import evaluate_generator_costs


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")
PGLIB_AC_BASELINE = 1.7552e4


def build_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(5, (-1, 0, 1), 1.0),),
    )


def build_unlimited_parallel_study() -> MatpowerPSTCase:
    buses = (
        MatpowerBus(1, 3, 0.0, 0.0, 0.0, 0.0, 1, 1.0, 0.0, 230.0, 1, 1.1, 0.9),
        MatpowerBus(2, 1, 100.0, 20.0, 0.0, 0.0, 1, 1.0, 0.0, 230.0, 1, 1.1, 0.9),
    )
    generators = (
        MatpowerGenerator(1, 100.0, 20.0, 200.0, -200.0, 1.0, 100.0, 1, 200.0, 0.0),
    )
    branches = (
        MatpowerBranch(1, 2, 0.01, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1, -30.0, 30.0),
        MatpowerBranch(1, 2, 10.0, 100.0, 0.0, 1.0, 1.0, 1.0, 0.0, 0.0, 1, -30.0, 30.0),
    )
    network = MatpowerCase(
        name="unlimited_parallel",
        matpower_version="2",
        base_mva=100.0,
        buses=buses,
        generators=generators,
        generator_costs=(MatpowerGeneratorCost(2, 0.0, 0.0, (0.0, 1.0, 0.0)),),
        branches=branches,
    )
    return MatpowerPSTCase(network, (PSTDevice(0, (-1, 0, 1), 1.0),))


class MatpowerACOPFTests(unittest.TestCase):
    def test_best_bound_stop_returns_a_solver_backed_bound_without_incumbent(self):
        result = solve_fixed_tap_acopf(
            build_case5_study(),
            (0,),
            time_limit_seconds=60.0,
            solve_options=MatpowerACOPFSolveOptions(best_bound_stop=0.0),
        )

        self.assertEqual(result.status, "BOUND_TARGET_REACHED_NO_SOLUTION")
        self.assertEqual(result.solver_status_code, 15)
        self.assertGreaterEqual(result.lower_bound, 0.0)
        self.assertEqual(result.objective, float("inf"))

    def test_objective_cutoff_proves_no_better_solution_without_incumbent(self):
        result = solve_fixed_tap_acopf(
            build_case5_study(),
            (0,),
            time_limit_seconds=60.0,
            solve_options=MatpowerACOPFSolveOptions(objective_cutoff=0.0),
        )

        self.assertEqual(result.status, "CUTOFF_PROVEN_NO_BETTER_SOLUTION")
        self.assertEqual(result.solver_status_code, 6)
        self.assertGreaterEqual(result.lower_bound, 0.0)
        self.assertEqual(result.objective, float("inf"))

    def test_objective_ceiling_infeasibility_returns_the_certified_threshold(self):
        result = solve_fixed_tap_acopf(
            build_case5_study(),
            (0,),
            time_limit_seconds=60.0,
            solve_options=MatpowerACOPFSolveOptions(objective_ceiling=0.0),
        )

        self.assertEqual(
            result.status,
            "OBJECTIVE_CEILING_SET_INFEASIBLE",
        )
        self.assertEqual(result.solver_status_code, 3)
        self.assertGreaterEqual(result.lower_bound, 0.0)
        self.assertEqual(result.objective, float("inf"))

    def test_zero_tap_acopf_matches_pglib_case5_reference_and_limits(self):
        result = solve_fixed_tap_acopf(
            build_case5_study(),
            (0,),
            time_limit_seconds=60.0,
        )

        self.assertIn(result.status, {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"})
        self.assertAlmostEqual(result.objective, PGLIB_AC_BASELINE, delta=20.0)
        self.assertLessEqual(result.max_power_balance_residual_mva, 1e-5)
        self.assertLessEqual(result.max_limit_violation, 1e-6)
        self.assertLessEqual(result.lower_bound, result.objective + 1e-6)
        self.assertEqual(result.tap_vector, (0,))
        self.assertEqual(len(result.pg_mw), 5)
        self.assertEqual(len(result.vm), 5)
        self.assertEqual(len(result.branch_from_mva), 6)

    def test_feasibility_recovery_accepts_audited_polar_warm_start(self):
        study = build_case5_study()
        result = solve_fixed_tap_acopf(
            study,
            (0,),
            time_limit_seconds=30.0,
            solve_options=MatpowerACOPFSolveOptions(
                feasibility_focus=True,
                solution_limit=1,
                threads=1,
            ),
            warm_start=MatpowerACOPFWarmStart(
                pg_mw=tuple(gen.pg_mw for gen in study.network.generators),
                qg_mvar=tuple(gen.qg_mvar for gen in study.network.generators),
                vm=tuple(bus.vm for bus in study.network.buses),
                va_deg=tuple(bus.va_deg for bus in study.network.buses),
            ),
        )

        self.assertIn(
            result.status,
            {"OPTIMAL", "SOLUTION_LIMIT_WITH_SOLUTION"},
        )
        self.assertLessEqual(result.max_power_balance_residual_mva, 1e-5)
        self.assertLessEqual(result.max_limit_violation, 1e-6)

    def test_socp_is_a_valid_case5_lower_bound_with_expected_pglib_gap_scale(self):
        ac = solve_fixed_tap_acopf(
            build_case5_study(),
            (0,),
            time_limit_seconds=60.0,
        )
        socp = solve_fixed_tap_socp_relaxation(build_case5_study(), (0,))

        relative_gap = 100.0 * (ac.objective - socp.lower_bound) / ac.objective
        self.assertIn(socp.status, {"optimal", "optimal_inaccurate"})
        self.assertLessEqual(socp.lower_bound, ac.objective + 1e-5)
        self.assertGreater(relative_gap, 10.0)
        self.assertLess(relative_gap, 20.0)
        self.assertLessEqual(socp.max_constraint_violation, 1e-5)

    def test_matpower_angle_sentinels_are_not_converted_to_zero_angle_rows(self):
        study = build_case5_study()
        network = replace(
            study.network,
            branches=(
                replace(
                    study.network.branches[0],
                    angle_min_deg=0.0,
                    angle_max_deg=0.0,
                ),
            ) + study.network.branches[1:],
        )
        sentinel_study = replace(study, network=network)

        ac = solve_fixed_tap_acopf(sentinel_study, (0,), time_limit_seconds=60.0)
        socp = solve_fixed_tap_socp_relaxation(sentinel_study, (0,))

        self.assertIn(ac.status, {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"})
        self.assertIn(socp.status, {"optimal", "optimal_inaccurate"})
        self.assertLessEqual(socp.lower_bound, ac.objective + 1e-5)

    def test_reactive_cost_rows_and_capability_curve_enter_both_models(self):
        study = build_case5_study()
        reactive_costs = tuple(
            replace(cost, coefficients=(0.01, 0.0, 0.0))
            for cost in study.network.generator_costs
        )
        first_generator = replace(
            study.network.generators[0],
            pc1_mw=0.0,
            pc2_mw=40.0,
            qc1_min_mvar=0.0,
            qc1_max_mvar=0.0,
            qc2_min_mvar=0.0,
            qc2_max_mvar=0.0,
        )
        network = replace(
            study.network,
            generators=(first_generator,) + study.network.generators[1:],
            generator_costs=study.network.generator_costs + reactive_costs,
        )
        constrained_study = replace(study, network=network)

        ac = solve_fixed_tap_acopf(constrained_study, (0,), time_limit_seconds=60.0)
        socp = solve_fixed_tap_socp_relaxation(constrained_study, (0,))

        self.assertIn(ac.status, {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"})
        self.assertAlmostEqual(ac.qg_mvar[0], 0.0, delta=1e-5)
        self.assertAlmostEqual(
            ac.objective,
            evaluate_generator_costs(network, ac.pg_mw, ac.qg_mvar),
            delta=1e-5,
        )
        self.assertLessEqual(socp.lower_bound, ac.objective + 1e-4)

    def test_rate_a_zero_branch_is_not_given_a_synthetic_flow_bound(self):
        study = build_unlimited_parallel_study()

        ac = solve_fixed_tap_acopf(study, (0,), time_limit_seconds=60.0)
        socp = solve_fixed_tap_socp_relaxation(study, (0,))

        self.assertIn(ac.status, {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"})
        self.assertGreater(ac.branch_from_mva[0], 50.0)
        self.assertLessEqual(ac.branch_from_mva[1], 1.0 + 1e-6)
        self.assertLessEqual(socp.lower_bound, ac.objective + 1e-5)

    def test_nontrivial_transformer_ratio_shift_is_consistent_end_to_end(self):
        study = build_case5_study()
        network = replace(
            study.network,
            branches=(
                replace(study.network.branches[0], ratio=1.05, angle_deg=5.0),
            ) + study.network.branches[1:],
        )
        transformer_study = replace(study, network=network)

        ac = solve_fixed_tap_acopf(transformer_study, (0,), time_limit_seconds=60.0)
        socp = solve_fixed_tap_socp_relaxation(transformer_study, (0,))

        self.assertIn(ac.status, {"OPTIMAL", "TIME_LIMIT_WITH_SOLUTION"})
        self.assertLessEqual(ac.max_power_balance_residual_mva, 1e-5)
        self.assertLessEqual(ac.max_limit_violation, 1e-6)
        self.assertLessEqual(socp.lower_bound, ac.objective + 1e-4)
        self.assertLessEqual(socp.max_constraint_violation, 1e-5)


if __name__ == "__main__":
    unittest.main()
