import unittest
from dataclasses import replace
from unittest.mock import patch

from experiments.run_pglib_case30_congestion_stress_screen import _radius_rows
from experiments.run_pglib_case30_congestion_stress_oos_design_screen import (
    _empirical_cvar,
    _paired_interval,
    _paired_quality_keys,
    _prefer_lower_physical_row,
    _source_taps,
)
from experiments.run_pglib_case30_congestion_stress_training import (
    DEFAULT_CERTIFICATE_RESERVE_SECONDS,
    DEFAULT_DESIGN_SCREEN_SHA256,
    DEFAULT_WALL_SECONDS,
    REQUIRED_ZERO_FIELDS,
    _parse_args,
    _default_output,
    _default_distribution_output,
    _load_and_validate_screen,
    _load_and_validate_design_screen,
)
from pst_decomp.matpower_congestion_stress import (
    CONGESTION_STRESS_DISTRIBUTION_GENERATOR,
    CONGESTION_STRESS_GENERATOR,
    CongestionStressDistributionConfig,
    CongestionStressGeneratorConfig,
    build_congestion_stress_distribution_batches,
    build_congestion_stress_distribution_scenario_set,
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

    def test_distribution_is_balanced_unique_and_split_reproducible(self):
        config = CongestionStressDistributionConfig(
            scenario_count=20,
            seed=2026071811,
        )
        first = build_congestion_stress_distribution_scenario_set(
            self.study,
            role="TRAIN",
            config=config,
        )
        second = build_congestion_stress_distribution_scenario_set(
            self.study,
            role="TRAIN",
            config=config,
        )
        held_out = build_congestion_stress_distribution_scenario_set(
            self.study,
            role="TEST",
            config=replace(config, seed=config.seed + 1000),
        )

        self.assertEqual(
            first.generator_name,
            CONGESTION_STRESS_DISTRIBUTION_GENERATOR,
        )
        self.assertEqual(first.fingerprint, second.fingerprint)
        self.assertNotEqual(first.fingerprint, held_out.fingerprint)
        self.assertEqual(len(first.scenarios), 20)
        self.assertEqual(
            len({scenario.factor_sha256 for scenario in first.scenarios}),
            20,
        )
        self.assertFalse(
            {scenario.factor_sha256 for scenario in first.scenarios}
            & {scenario.factor_sha256 for scenario in held_out.scenarios}
        )
        for regime in (
            "nominal",
            "profile_a",
            "profile_a_interpolated",
            "profile_b",
        ):
            self.assertEqual(
                sum(name.endswith(regime) for name in first.scenario_names),
                5,
            )
        base_total = self.study.network.total_load_mw
        for scenario in first.scenarios + held_out.scenarios:
            self.assertAlmostEqual(
                scenario.study.network.total_load_mw,
                base_total,
            )
            for bus, factor in zip(
                self.study.network.buses,
                scenario.bus_load_multipliers,
            ):
                if bus.pd_mw > 0.0:
                    self.assertGreaterEqual(factor, 0.8 - 1e-12)
                    self.assertLessEqual(factor, 1.2 + 1e-12)
                else:
                    self.assertEqual(factor, 1.0)

    def test_distribution_batches_have_disjoint_factor_rows(self):
        batches = build_congestion_stress_distribution_batches(
            self.study,
            role="CALIBRATION",
            config=CongestionStressDistributionConfig(
                scenario_count=4,
                seed=2026071911,
            ),
            batch_count=3,
        )

        self.assertEqual(len({batch.fingerprint for batch in batches}), 3)
        hashes = [
            {scenario.factor_sha256 for scenario in batch.scenarios}
            for batch in batches
        ]
        self.assertFalse(hashes[0] & hashes[1])
        self.assertFalse(hashes[0] & hashes[2])
        self.assertFalse(hashes[1] & hashes[2])

    def test_distribution_rejects_non_stratified_width(self):
        with self.assertRaisesRegex(ValueError, "multiple of four"):
            CongestionStressDistributionConfig(
                scenario_count=18,
                seed=1,
            )

    def test_design_screen_statistics_and_source_policies_are_fixed(self):
        self.assertAlmostEqual(_empirical_cvar((1.0, 2.0, 3.0, 4.0)), 4.0)
        interval = _paired_interval((-0.2, -0.1, -0.3, -0.2))
        self.assertLess(interval["mean_candidate_minus_baseline"], 0.0)
        self.assertLess(interval["confidence_interval_upper"], 0.0)

        nominal_tap, robust_tap, hashes = _source_taps()

        self.assertEqual(nominal_tap, (1, -1))
        self.assertEqual(robust_tap, (1, 0))
        self.assertEqual(len(hashes), 3)

    def test_design_screen_quality_retry_is_direction_independent(self):
        rows = (
            {
                "batch_index": 0,
                "scenario_index": 0,
                "tap_vector": [1, -1],
                "objective": 100.0,
                "physical_status": "PASS",
            },
            {
                "batch_index": 0,
                "scenario_index": 0,
                "tap_vector": [1, 0],
                "objective": 110.0,
                "physical_status": "PASS",
            },
            {
                "batch_index": 0,
                "scenario_index": 1,
                "tap_vector": [1, -1],
                "objective": 110.0,
                "physical_status": "PASS",
            },
            {
                "batch_index": 0,
                "scenario_index": 1,
                "tap_vector": [1, 0],
                "objective": 100.0,
                "physical_status": "PASS",
            },
        )

        flagged, maximum = _paired_quality_keys(
            rows,
            ((1, -1), (1, 0)),
            1.0,
        )

        self.assertEqual(flagged, {(0, 0), (0, 1)})
        self.assertEqual(maximum, 10.0)
        self.assertEqual(
            _prefer_lower_physical_row(
                rows[0],
                {**rows[0], "objective": 99.0},
            )["objective"],
            99.0,
        )
        self.assertEqual(
            _prefer_lower_physical_row(
                rows[0],
                {**rows[0], "objective": 101.0},
            )["objective"],
            100.0,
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
            2100.0,
        )
        self.assertEqual(DEFAULT_CERTIFICATE_RESERVE_SECONDS, 500.0)
        self.assertIn(
            "cut_backing_missing_dual_leaf_count",
            REQUIRED_ZERO_FIELDS,
        )
        self.assertNotIn("missing_dual_leaf_count", REQUIRED_ZERO_FIELDS)
        self.assertIn(
            "partition_reference_failure_count",
            REQUIRED_ZERO_FIELDS,
        )
        self.assertIn(
            "partition_reanchor_solver_recovery_failure_count",
            REQUIRED_ZERO_FIELDS,
        )
        self.assertEqual(
            _default_output(
                0.0,
                DEFAULT_WALL_SECONDS,
                DEFAULT_CERTIFICATE_RESERVE_SECONDS,
            ).name,
            "pglib_case30_pst2_congestion_stress_m_training-"
            "rho0p0-main2100-certreserve500-s1710.json",
        )

    def test_training_parser_threads_pure_transfer_controls(self):
        with patch("sys.argv", ("runner", "--radius", "0.2")):
            defaults = _parse_args()
        self.assertEqual(defaults.perspective_anchor_interaction_order, 1)
        self.assertEqual(defaults.perspective_obbt_wall_fraction, 0.06)
        self.assertIsNone(defaults.fractional_reanchor_interaction_order)
        self.assertEqual(defaults.partition_reference_max_rounds, 0)
        self.assertEqual(defaults.partition_transfer_mode, "full")
        self.assertIsNone(defaults.max_iterations)

        with patch("sys.argv", (
            "runner",
            "--radius",
            "0.2",
            "--perspective-anchor-interaction-order",
            "1",
            "--perspective-obbt-wall-fraction",
            "0.2",
            "--fractional-reanchor-interaction-order",
            "1",
            "--partition-reference-max-rounds",
            "1",
            "--partition-transfer-mode",
            "fractional",
            "--max-iterations",
            "2",
        )):
            configured = _parse_args()
        self.assertEqual(configured.perspective_anchor_interaction_order, 1)
        self.assertEqual(configured.perspective_obbt_wall_fraction, 0.2)
        self.assertEqual(configured.fractional_reanchor_interaction_order, 1)
        self.assertEqual(configured.partition_reference_max_rounds, 1)
        self.assertEqual(configured.partition_transfer_mode, "fractional")
        self.assertEqual(configured.max_iterations, 2)

    def test_distribution_training_preflight_is_bound_to_design_screen(self):
        nominal = _load_and_validate_design_screen(
            (
                "results/experiments/"
                "pglib_case30_pst2_congestion_stress_oos_design_screen-"
                "cal12x20-s2026071811.json"
            ),
            radius=0.0,
        )
        robust = _load_and_validate_design_screen(
            (
                "results/experiments/"
                "pglib_case30_pst2_congestion_stress_oos_design_screen-"
                "cal12x20-s2026071811.json"
            ),
            radius=0.2,
        )

        self.assertEqual(nominal["expected_tap_vector"], (1, -1))
        self.assertEqual(robust["expected_tap_vector"], (1, 0))
        self.assertEqual(nominal["sha256"], DEFAULT_DESIGN_SCREEN_SHA256)
        self.assertEqual(
            _default_distribution_output(
                0.2,
                8,
                2026071911,
                5200.0,
                500.0,
            ).name,
            "pglib_case30_pst2_congestion_stress_distribution_m_training-"
            "n8-s2026071911-rho0p2-main4700-certreserve500.json",
        )


if __name__ == "__main__":
    unittest.main()
