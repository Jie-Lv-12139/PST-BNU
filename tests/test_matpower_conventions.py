import math
import unittest
from dataclasses import replace
from pathlib import Path

from pst_decomp.matpower_case import load_pglib_case, parse_matpower_text
from pst_decomp.matpower_network import branch_admittance
from pst_decomp.matpower_semantics import (
    dispatchable_load_power_factor_ratio,
    evaluate_generator_costs,
    generator_capability_lines,
    supported_angle_interval,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


class MatpowerConventionTests(unittest.TestCase):
    def test_angle_sentinels_are_unconstrained_and_partial_sentinel_is_explicit(self):
        case = load_pglib_case(CASE_PATH)
        branch = case.branches[0]

        self.assertIsNone(
            supported_angle_interval(replace(branch, angle_min_deg=0.0, angle_max_deg=0.0))
        )
        self.assertIsNone(
            supported_angle_interval(
                replace(branch, angle_min_deg=-360.0, angle_max_deg=360.0)
            )
        )
        with self.assertRaisesRegex(NotImplementedError, "one-sided"):
            supported_angle_interval(
                replace(branch, angle_min_deg=-360.0, angle_max_deg=30.0)
            )
        self.assertEqual(supported_angle_interval(branch), (-30.0, 30.0))

    def test_parser_preserves_extended_generator_columns(self):
        source = """
function mpc = extended_gen
mpc.version = '2';
mpc.baseMVA = 100;
mpc.bus = [1 3 0 0 0 0 1 1 0 230 1 1.1 0.9;];
mpc.gen = [1 1 2 30 -20 1 100 1 40 -10 -10 40 -4 8 -7 9 1 2 3 4 0.5;];
mpc.gencost = [2 0 0 3 0 1 0;];
mpc.branch = [1 1 0.01 0.1 0 0 0 0 1 0 0 0 0;];
"""
        generator = parse_matpower_text(source).generators[0]

        self.assertEqual(generator.pc1_mw, -10.0)
        self.assertEqual(generator.pc2_mw, 40.0)
        self.assertEqual(generator.qc1_min_mvar, -4.0)
        self.assertEqual(generator.qc2_max_mvar, 9.0)
        self.assertEqual(generator.ramp_q_mvar_per_min, 4.0)
        self.assertEqual(generator.area_participation_factor, 0.5)

    def test_capability_curve_and_dispatchable_load_semantics(self):
        case = load_pglib_case(CASE_PATH)
        base = case.generators[0]
        capable = replace(
            base,
            pc1_mw=0.0,
            pc2_mw=40.0,
            qc1_min_mvar=-10.0,
            qc1_max_mvar=20.0,
            qc2_min_mvar=-5.0,
            qc2_max_mvar=10.0,
        )
        upper, lower = generator_capability_lines(capable)

        self.assertAlmostEqual(upper.value(20.0), 15.0)
        self.assertAlmostEqual(lower.value(20.0), -7.5)

        dispatchable = replace(
            base,
            pmin_mw=-100.0,
            pmax_mw=0.0,
            qmin_mvar=-30.0,
            qmax_mvar=0.0,
        )
        self.assertAlmostEqual(dispatchable_load_power_factor_ratio(dispatchable), 0.3)

    def test_active_and_reactive_generator_cost_rows_are_both_evaluated(self):
        case = load_pglib_case(CASE_PATH)
        reactive_costs = tuple(
            replace(cost, coefficients=(0.01, 0.0, 0.0))
            for cost in case.generator_costs
        )
        case = replace(case, generator_costs=case.generator_costs + reactive_costs)
        pg = tuple(generator.pg_mw for generator in case.generators)
        qg = (1.0, -2.0, 3.0, -4.0, 5.0)

        expected = sum(
            cost.evaluate(value)
            for cost, value in zip(case.generator_costs[:5], pg)
        ) + 0.01 * sum(value * value for value in qg)
        self.assertAlmostEqual(evaluate_generator_costs(case, pg, qg), expected)

    def test_nontrivial_transformer_ratio_and_shift_follow_matpower_ybr(self):
        branch = replace(
            load_pglib_case(CASE_PATH).branches[0],
            ratio=1.1,
            angle_deg=10.0,
        )
        admittance = branch_admittance(branch, shift_deg=branch.angle_deg)
        series = 1.0 / complex(branch.r_pu, branch.x_pu)
        tap = 1.1 * complex(math.cos(math.radians(10.0)), math.sin(math.radians(10.0)))

        self.assertAlmostEqual(admittance.yft.real, (-series / tap.conjugate()).real)
        self.assertAlmostEqual(admittance.yft.imag, (-series / tap.conjugate()).imag)
        self.assertAlmostEqual(admittance.ytf.real, (-series / tap).real)
        self.assertAlmostEqual(admittance.ytf.imag, (-series / tap).imag)


if __name__ == "__main__":
    unittest.main()
