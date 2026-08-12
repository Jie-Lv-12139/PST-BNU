import json
import unittest
from pathlib import Path

from pst_decomp.jabr_public_case import (
    JabrDiscreteConfiguration,
    apply_jabr_configuration,
    build_jabr_selector_study,
    configuration_from_selector_tap,
    load_jabr_case14_inputs,
    selector_tap_from_configuration,
)
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions


ROOT = Path(__file__).resolve().parents[1]
NETWORK = ROOT / "data/nesta/v0.7.0/nesta_case14_ieee.m"
CONTROLS = ROOT / "data/jabr/2024/case14_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"


class JabrPublicCaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.network, cls.controls = load_jabr_case14_inputs(
            NETWORK,
            CONTROLS,
            MANIFEST,
        )

    def test_loads_frozen_case14_companion_endpoints(self):
        self.assertEqual(len(self.network.buses), 14)
        self.assertEqual(len(self.network.branches), 20)
        self.assertEqual(len(self.network.generators), 5)
        self.assertEqual(self.network.cycle_rank, 7)
        self.assertEqual(self.controls.capacitor_bus_ids, (4, 14))
        self.assertEqual(
            self.controls.capacitor_domains_mvar,
            ((0.0, 10.0), (0.0, 12.0)),
        )
        self.assertEqual(self.controls.inductor_bus_ids, (10,))
        self.assertEqual(self.controls.inductor_domains_mvar, ((-11.0, 0.0),))

    def test_factorized_selector_has_eight_two_state_blocks(self):
        study = build_jabr_selector_study(self.network, self.controls)

        self.assertEqual(study.selector_layout.block_sizes, (2,) * 8)
        self.assertEqual(study.selector_layout.width, 16)
        self.assertEqual(study.tap_vector_count, 256)
        self.assertFalse(hasattr(study, "tap_vectors"))

    def test_selector_configuration_round_trip_is_physical(self):
        expected = JabrDiscreteConfiguration(
            generator_on=(1, 1, 1, 1, 1),
            capacitor_mvar_at_1pu=(10.0, 12.0),
            inductor_mvar_at_1pu=(0.0,),
        )
        tap = selector_tap_from_configuration(expected, self.controls)

        self.assertEqual(tap, (1, 1, 1, 1, 1, 1, 1, 1))
        self.assertEqual(
            configuration_from_selector_tap(tap, self.network, self.controls),
            expected,
        )

    def test_fixed_case_preserves_native_shunt_and_applies_paper_pmin(self):
        configuration = JabrDiscreteConfiguration(
            generator_on=(1, 1, 1, 1, 1),
            capacitor_mvar_at_1pu=(10.0, 12.0),
            inductor_mvar_at_1pu=(0.0,),
        )
        fixed = apply_jabr_configuration(
            self.network,
            self.controls,
            configuration,
        )

        self.assertAlmostEqual(fixed.bus_by_id(4).bs_mvar_at_1pu, 10.0)
        self.assertAlmostEqual(fixed.bus_by_id(9).bs_mvar_at_1pu, 19.0)
        self.assertAlmostEqual(fixed.bus_by_id(10).bs_mvar_at_1pu, 0.0)
        self.assertAlmostEqual(fixed.bus_by_id(14).bs_mvar_at_1pu, 12.0)
        self.assertEqual(
            tuple(generator.pmin_mw for generator in fixed.generators),
            tuple(0.2 * generator.pmax_mw for generator in self.network.generators),
        )

    def test_manifest_records_user_supplied_companion_hash(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(
            manifest["files"]["nesta_case14_ieee_lc"]["sha256"],
            self.controls.source_sha256,
        )

    def test_ac_audit_exposes_jabr_active_flow_semantics(self):
        options = MatpowerACOPFSolveOptions(thermal_limit_model="active_power")

        self.assertEqual(options.thermal_limit_model, "active_power")
        with self.assertRaisesRegex(ValueError, "thermal limit model"):
            MatpowerACOPFSolveOptions(thermal_limit_model="unspecified")


if __name__ == "__main__":
    unittest.main()
