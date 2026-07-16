import unittest
from dataclasses import replace

from pst_decomp.matpower_congestion_stress import (
    CONGESTION_STRESS_GENERATOR,
    CongestionStressGeneratorConfig,
    build_congestion_stress_scenario_set,
)
from pst_decomp.matpower_network import PSTDevice
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


class MatpowerCongestionStressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        named = build_named_publication_study(
            "case30",
            pst_count=2,
            tap_values=(-1, 0, 1),
            placement_reference_artifact=(
                "results/experiments/pglib_case30_pst2_comparators_pilot.json"
            ),
        )
        cls.study = replace(
            named.study,
            pst_devices=tuple(
                PSTDevice(device.branch_index, device.tap_values, 1.75)
                for device in named.study.pst_devices
            ),
        )

    def test_generator_is_deterministic_bounded_and_total_preserving(self):
        first = build_congestion_stress_scenario_set(
            self.study,
            role="CALIBRATION",
        )
        second = build_congestion_stress_scenario_set(
            self.study,
            role="CALIBRATION",
        )

        self.assertEqual(first.generator_name, CONGESTION_STRESS_GENERATOR)
        self.assertEqual(first.fingerprint, second.fingerprint)
        self.assertEqual(len(first.scenarios), 4)
        self.assertEqual(len(set(first.scenario_names)), 4)
        self.assertEqual(
            len({scenario.factor_sha256 for scenario in first.scenarios}),
            4,
        )
        base_total = self.study.network.total_load_mw
        for scenario in first.scenarios:
            self.assertAlmostEqual(scenario.study.network.total_load_mw, base_total)
            for bus, factor in zip(
                self.study.network.buses,
                scenario.bus_load_multipliers,
            ):
                if bus.pd_mw > 0.0:
                    self.assertGreaterEqual(factor, 0.8 - 1e-12)
                    self.assertLessEqual(factor, 1.2 + 1e-12)
                else:
                    self.assertEqual(factor, 1.0)

    def test_invalid_profile_selection_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            CongestionStressGeneratorConfig(
                accepted_profile_a_index=4,
                accepted_profile_b_index=4,
            )


if __name__ == "__main__":
    unittest.main()
