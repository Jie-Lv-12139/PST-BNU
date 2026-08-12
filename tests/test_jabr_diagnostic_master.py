import itertools
import unittest
from pathlib import Path

from pst_decomp.jabr_diagnostic_master import (
    JabrPointSupportMaster,
    build_jabr_analytic_feasibility_cuts,
    dispatch_cost_floor,
    point_support_cut,
)
from pst_decomp.jabr_public_case import (
    build_jabr_selector_study,
    load_jabr_case14_inputs,
)


ROOT = Path(__file__).resolve().parents[1]


class JabrDiagnosticMasterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        network, controls = load_jabr_case14_inputs(
            ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m",
            ROOT / "data/jabr/2024/case14_discrete_controls.json",
            ROOT / "data/jabr/2024/manifest.json",
        )
        cls.network = network
        cls.controls = controls
        cls.study = build_jabr_selector_study(network, controls)

    def test_point_support_cut_is_exact_at_anchor_and_floor_elsewhere(self):
        anchor = (1, 1, 1, 1, 1, 1, 1, 1)
        cut = point_support_cut(
            self.study,
            anchor,
            global_floor=0.0,
            point_lower_bound=243.7,
        )

        for tap in itertools.product((0, 1), repeat=8):
            value = cut.value(self.study.selector_layout.encode(tap))
            if tap == anchor:
                self.assertAlmostEqual(value, 243.7)
            else:
                self.assertLessEqual(value, 0.0 + 1e-10)

    def test_persistent_master_selects_new_point_after_support_cut(self):
        master = JabrPointSupportMaster(self.study, 0.0)
        first = master.select()
        master.add_evaluated_point(first.selected_tap_vector, 1.0, 2.0)
        second = master.select()

        self.assertNotEqual(first.selected_tap_vector, second.selected_tap_vector)
        self.assertEqual(master.record()["evaluated_configuration_count"], 1)
        self.assertFalse(master.record()["cartesian_configurations_materialized"])

    def test_initial_all_on_preference_does_not_import_objective_information(self):
        cuts = build_jabr_analytic_feasibility_cuts(
            self.network,
            self.controls,
            self.study,
        )
        master = JabrPointSupportMaster(
            self.study,
            dispatch_cost_floor(self.network),
            feasibility_cuts=cuts,
            initial_preference=(1,) * 8,
        )

        first = master.select()
        self.assertEqual(first.selected_tap_vector, (1,) * 8)
        self.assertEqual(first.lower_bound, dispatch_cost_floor(self.network))
        self.assertEqual(master.record()["evaluated_configuration_count"], 0)

    def test_analytic_capacity_cuts_are_global_over_all_256_points(self):
        cuts = build_jabr_analytic_feasibility_cuts(
            self.network,
            self.controls,
            self.study,
        )
        self.assertEqual(len(cuts), 2)
        feasible_count = 0
        for tap in itertools.product((0, 1), repeat=8):
            y = self.study.selector_layout.encode(tap)
            if all(cut.value(y) <= 1e-9 for cut in cuts):
                feasible_count += 1
        self.assertGreater(feasible_count, 0)
        self.assertLess(feasible_count, 256)
        all_on = (1,) * 8
        self.assertTrue(all(
            cut.value(self.study.selector_layout.encode(all_on)) <= 1e-9
            for cut in cuts
        ))

    def test_dispatch_floor_is_positive_and_below_paper_objective(self):
        floor = dispatch_cost_floor(self.network)

        self.assertAlmostEqual(floor, 231.413161, places=5)
        self.assertLess(floor, 243.9932158397)


if __name__ == "__main__":
    unittest.main()
