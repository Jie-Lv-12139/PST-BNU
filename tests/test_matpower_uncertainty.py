import json
import unittest
from dataclasses import replace

import numpy as np

from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.matpower_uncertainty import (
    SPATIAL_LOAD_GENERATOR,
    SpatialLoadGeneratorConfig,
    apply_bus_load_multipliers,
    build_load_scenario_set_from_bus_factors,
    build_spatial_load_scenario_batches,
    build_spatial_load_scenario_set,
    resolve_matpower_load_scenarios,
    spatial_load_correlation_matrix,
    validate_load_scenario_set,
)


class MatpowerUncertaintyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-1, 0, 1))

    def test_spatial_generator_is_reproducible_and_manifested(self):
        config = SpatialLoadGeneratorConfig(
            scenario_count=5,
            seed=20260716,
            global_log_sigma=0.02,
            local_log_sigma=0.04,
        )

        first = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=config,
        )
        second = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=config,
        )
        different = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=replace(config, seed=config.seed + 1),
        )

        self.assertEqual(first.generator_name, SPATIAL_LOAD_GENERATOR)
        self.assertEqual(first.fingerprint, second.fingerprint)
        self.assertEqual(first.to_json(), second.to_json())
        self.assertNotEqual(first.fingerprint, different.fingerprint)
        record = json.loads(first.to_json())
        self.assertEqual(record["role"], "TRAIN")
        self.assertEqual(record["generator_configuration"]["seed"], 20260716)
        self.assertEqual(record["scenario_set_fingerprint"], first.fingerprint)
        self.assertEqual(len(record["scenarios"]), 5)

    def test_spatial_scenarios_preserve_power_factor_and_only_change_loads(self):
        config = SpatialLoadGeneratorConfig(
            scenario_count=4,
            seed=17,
            minimum_multiplier=0.9,
            maximum_multiplier=1.1,
        )
        scenario_set = build_spatial_load_scenario_set(
            self.study,
            role="CALIBRATION",
            config=config,
        )

        validate_load_scenario_set(self.study, scenario_set)
        for scenario in scenario_set.scenarios:
            self.assertTrue(
                all(
                    0.9 <= factor <= 1.1
                    for factor in scenario.bus_load_multipliers
                )
            )
            for base_bus, scenario_bus, factor in zip(
                self.study.network.buses,
                scenario.study.network.buses,
                scenario.bus_load_multipliers,
            ):
                self.assertAlmostEqual(
                    scenario_bus.pd_mw,
                    factor * base_bus.pd_mw,
                )
                self.assertAlmostEqual(
                    scenario_bus.qd_mvar,
                    factor * base_bus.qd_mvar,
                )
            self.assertEqual(
                scenario.study.network.branches,
                self.study.network.branches,
            )
            self.assertEqual(
                scenario.study.network.generators,
                self.study.network.generators,
            )

    def test_graph_smoothing_produces_a_valid_spatial_correlation(self):
        correlation = spatial_load_correlation_matrix(
            self.study,
            smoothing_weight=0.6,
            smoothing_steps=2,
        )

        np.testing.assert_allclose(correlation, correlation.T, atol=1e-12)
        np.testing.assert_allclose(
            np.diag(correlation),
            np.ones(len(self.study.network.buses)),
            atol=1e-12,
        )
        self.assertGreaterEqual(np.linalg.eigvalsh(correlation).min(), -1e-12)
        bus_positions = {
            bus.bus_id: index
            for index, bus in enumerate(self.study.network.buses)
        }
        branch = next(
            branch for branch in self.study.network.branches
            if branch.status > 0
        )
        self.assertGreater(
            correlation[
                bus_positions[branch.from_bus],
                bus_positions[branch.to_bus],
            ],
            0.0,
        )

    def test_explicit_factor_scenarios_support_nonuniform_probabilities(self):
        bus_count = len(self.study.network.buses)
        factors = (
            tuple(0.95 if index % 2 == 0 else 1.05 for index in range(bus_count)),
            tuple(1.05 if index % 2 == 0 else 0.95 for index in range(bus_count)),
        )
        scenario_set = build_load_scenario_set_from_bus_factors(
            self.study,
            role="INTEGRATION",
            scenario_names=("west_high", "east_high"),
            bus_load_multiplier_rows=factors,
            nominal_probabilities=(0.4, 0.6),
            generator_name="explicit_test_profiles_v1",
            generator_configuration={"profile_source": "unit_test"},
        )

        self.assertEqual(scenario_set.scenario_names, ("west_high", "east_high"))
        self.assertEqual(scenario_set.nominal_probabilities, (0.4, 0.6))
        self.assertEqual(scenario_set.studies[0].pst_devices, self.study.pst_devices)
        self.assertNotEqual(
            scenario_set.scenarios[0].factor_sha256,
            scenario_set.scenarios[1].factor_sha256,
        )

    def test_invalid_factor_and_nonload_mutation_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "finite and positive"):
            apply_bus_load_multipliers(
                self.study,
                (1.0,) * (len(self.study.network.buses) - 1) + (0.0,),
            )

        scenario_set = build_spatial_load_scenario_set(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(scenario_count=1, seed=9),
        )
        scenario = scenario_set.scenarios[0]
        changed_network = replace(
            scenario.study.network,
            base_mva=scenario.study.network.base_mva + 1.0,
        )
        changed_scenario = replace(
            scenario,
            study=replace(scenario.study, network=changed_network),
        )
        changed_set = replace(scenario_set, scenarios=(changed_scenario,))
        with self.assertRaisesRegex(ValueError, "non-load"):
            validate_load_scenario_set(self.study, changed_set)

    def test_resolver_preserves_legacy_contract_and_accepts_manifest(self):
        legacy = resolve_matpower_load_scenarios(
            self.study,
            scenario_load_multipliers=(0.95, 1.05),
            nominal_probabilities=(0.4, 0.6),
        )
        self.assertEqual(legacy.definition_kind, "uniform_scalar")
        self.assertEqual(legacy.scenario_names, ("load_0_0.95", "load_1_1.05"))
        self.assertEqual(legacy.nominal_probabilities, (0.4, 0.6))
        self.assertIsNone(legacy.scenario_set_fingerprint)

        scenario_set = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=19),
        )
        resolved = resolve_matpower_load_scenarios(
            self.study,
            load_scenario_set=scenario_set,
        )
        self.assertEqual(resolved.definition_kind, "bus_profile")
        self.assertEqual(resolved.scenario_names, scenario_set.scenario_names)
        self.assertEqual(resolved.studies, scenario_set.studies)
        self.assertEqual(resolved.scenario_set_fingerprint, scenario_set.fingerprint)

    def test_resolver_rejects_manifest_overrides(self):
        scenario_set = build_spatial_load_scenario_set(
            self.study,
            role="TRAIN",
            config=SpatialLoadGeneratorConfig(scenario_count=2, seed=23),
        )
        with self.assertRaisesRegex(ValueError, "legacy load multipliers"):
            resolve_matpower_load_scenarios(
                self.study,
                scenario_load_multipliers=(0.9, 1.1),
                load_scenario_set=scenario_set,
            )
        with self.assertRaisesRegex(ValueError, "cannot override"):
            resolve_matpower_load_scenarios(
                self.study,
                nominal_probabilities=(0.2, 0.8),
                load_scenario_set=scenario_set,
            )
        test_set = replace(scenario_set, role="TEST")
        with self.assertRaisesRegex(ValueError, "must be TRAIN or INTEGRATION"):
            resolve_matpower_load_scenarios(
                self.study,
                load_scenario_set=test_set,
            )

    def test_batch_builder_uses_distinct_predeclared_seeds(self):
        batches = build_spatial_load_scenario_batches(
            self.study,
            role="TEST",
            config=SpatialLoadGeneratorConfig(
                scenario_count=3,
                seed=100,
            ),
            batch_count=4,
            seed_stride=7,
        )

        self.assertEqual(
            tuple(dict(batch.generator_configuration)["seed"] for batch in batches),
            (100, 107, 114, 121),
        )
        self.assertEqual(len({batch.fingerprint for batch in batches}), 4)


if __name__ == "__main__":
    unittest.main()
