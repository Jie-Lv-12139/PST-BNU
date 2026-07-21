from __future__ import annotations

import unittest

from pst_decomp.case14_congestion_protocol import (
    CASE14_STEP_DEG,
    CASE14_TAP_COUNT,
    CASE14_TAP_VALUES,
    build_case14_study,
    build_held_out_pressure_scenario_set,
    build_random_pressure_profiles,
    build_structured_pressure_profiles,
    case14_cycle_branches,
    load_case14_network,
    non_load_case_fingerprint,
    rescale_pressure_profile,
)


class Case14CongestionProtocolTests(unittest.TestCase):
    def test_case14_study_is_four_by_thirteen_zero_cost_on_cycles(self):
        branches = case14_cycle_branches()[:4]
        study = build_case14_study(branches)

        self.assertEqual(study.selector_layout.block_sizes, (13, 13, 13, 13))
        self.assertEqual(study.tap_vector_count, CASE14_TAP_COUNT)
        self.assertEqual(CASE14_TAP_VALUES, tuple(range(-6, 7)))
        self.assertEqual(CASE14_STEP_DEG, 2.5)
        self.assertEqual(study.tap_cost((0, 0, 0, 0)), 0.0)
        self.assertTrue(all(
            device.branch_index in frozenset(case14_cycle_branches())
            for device in study.pst_devices
        ))

    def test_pressure_profiles_change_only_load_and_preserve_power_factor(self):
        network = load_case14_network()
        profile, = build_structured_pressure_profiles(
            network,
            load_scales=(1.1,),
            redistribution_amplitudes=(0.4,),
            target_bus_sets=((9, 10, 14),),
        )
        study = build_case14_study(case14_cycle_branches()[:4])
        scenarios = build_held_out_pressure_scenario_set(
            study,
            role="TRAIN",
            anchor_factors=profile.bus_load_multipliers,
            seed=2026072191,
            scenario_count=3,
            jitter_weight=0.05,
            minimum_spatial_factor=0.7,
            maximum_spatial_factor=1.3,
        )

        self.assertEqual(len(scenarios.scenarios), 3)
        self.assertEqual(
            non_load_case_fingerprint(network),
            non_load_case_fingerprint(scenarios.scenarios[1].study.network),
        )
        for scenario in scenarios.scenarios:
            for base_bus, stressed_bus, factor in zip(
                network.buses,
                scenario.study.network.buses,
                scenario.bus_load_multipliers,
            ):
                self.assertAlmostEqual(stressed_bus.pd_mw, base_bus.pd_mw * factor)
                self.assertAlmostEqual(stressed_bus.qd_mvar, base_bus.qd_mvar * factor)

    def test_random_pressure_profiles_are_seed_reproducible(self):
        network = load_case14_network()
        kwargs = dict(
            seed=2026072101,
            profile_count=8,
            minimum_scale=0.96,
            maximum_scale=1.18,
            spatial_log_sigma=0.5,
            minimum_spatial_factor=0.35,
            maximum_spatial_factor=2.5,
        )
        first = build_random_pressure_profiles(network, **kwargs)
        second = build_random_pressure_profiles(network, **kwargs)

        self.assertEqual(first, second)
        self.assertGreater(len(first), 0)
        rescaled = rescale_pressure_profile(first[0], 1.18)
        self.assertAlmostEqual(rescaled.load_scale, 1.18)
        ratios = tuple(
            new / old
            for new, old in zip(
                rescaled.bus_load_multipliers,
                first[0].bus_load_multipliers,
            )
        )
        self.assertTrue(all(abs(value - ratios[0]) <= 1e-12 for value in ratios))


if __name__ == "__main__":
    unittest.main()
