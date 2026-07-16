import unittest
from dataclasses import replace

from experiments.run_pglib_case30_congestion_stress_screen import _radius_rows
from experiments.run_pglib_case30_congestion_stress_training import (
    DEFAULT_CERTIFICATE_RESERVE_SECONDS,
    DEFAULT_WALL_SECONDS,
    _default_output,
    _load_and_validate_screen,
)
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

    def test_radius_rows_execute_and_detect_a_positive_radius_switch(self):
        taps = ((-1, 0), (1, 0))
        ac_rows = (
            {"scenario_index": 0, "tap_vector": [-1, 0], "objective": 1.0},
            {"scenario_index": 1, "tap_vector": [-1, 0], "objective": 3.0},
            {"scenario_index": 0, "tap_vector": [1, 0], "objective": 2.01},
            {"scenario_index": 1, "tap_vector": [1, 0], "objective": 2.01},
        )

        rows = _radius_rows(ac_rows, taps, 2, (0.5, 0.5))

        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0]["best_tap_vector"], [-1, 0])
        self.assertEqual(rows[-1]["best_tap_vector"], [1, 0])
        self.assertGreater(rows[0]["runner_up_margin"], 0.0)
        self.assertGreater(rows[-1]["runner_up_margin"], 0.0)

    def test_positive_screen_authorizes_only_the_two_pilot_radii(self):
        path = (
            "results/experiments/"
            "pglib_case30_pst2_congestion_stress_ac_screen-s1710.json"
        )

        nominal = _load_and_validate_screen(path, radius=0.0)
        robust = _load_and_validate_screen(path, radius=0.2)

        self.assertEqual(nominal["expected_tap_vector"], (1, -1))
        self.assertEqual(robust["expected_tap_vector"], (1, 0))
        self.assertEqual(nominal["sha256"], robust["sha256"])

    def test_training_default_preserves_main_budget_and_names_reserve(self):
        self.assertEqual(
            DEFAULT_WALL_SECONDS - DEFAULT_CERTIFICATE_RESERVE_SECONDS,
            1950.0,
        )
        self.assertEqual(DEFAULT_CERTIFICATE_RESERVE_SECONDS, 500.0)
        self.assertEqual(
            _default_output(
                0.0,
                DEFAULT_WALL_SECONDS,
                DEFAULT_CERTIFICATE_RESERVE_SECONDS,
            ).name,
            "pglib_case30_pst2_congestion_stress_m_training-"
            "rho0p0-main1950-certreserve500-s1710.json",
        )


if __name__ == "__main__":
    unittest.main()
