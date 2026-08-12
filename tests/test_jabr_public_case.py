import json
import math
import unittest
from pathlib import Path

from pst_decomp.jabr_public_case import (
    JabrDiscreteConfiguration,
    apply_jabr_configuration,
    build_jabr_selector_study,
    configuration_from_selector_tap,
    load_jabr_case14_inputs,
    load_jabr_inputs,
    selector_tap_from_configuration,
)
from pst_decomp.matpower_acopf import MatpowerACOPFSolveOptions, _limit_violations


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

    def test_generic_loader_cross_checks_author_case4_companion(self):
        network, controls = load_jabr_inputs(
            ROOT / "data/nesta/v0.7.0/nesta_case4_gs.m",
            ROOT / "data/jabr/2024/table_v_discrete_controls.json",
            ROOT / "data/jabr/2024/manifest.json",
            case_key="nesta_case4_gs",
        )

        self.assertEqual(len(network.buses), 4)
        self.assertEqual(controls.capacitor_bus_ids, (2,))
        self.assertEqual(
            controls.capacitor_domains_mvar,
            ((0.0, 155.0),),
        )
        self.assertEqual(controls.inductor_domains_mvar, ())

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

    def test_off_generator_does_not_inherit_online_positive_qmin(self):
        network, controls = load_jabr_inputs(
            ROOT / "data/nesta/v0.7.0/nesta_case29_edin.m",
            ROOT / "data/jabr/2024/table_v_discrete_controls.json",
            ROOT / "data/jabr/2024/manifest.json",
            case_key="nesta_case29_edin",
        )
        target = next(
            index
            for index, generator in enumerate(network.generators)
            if generator.qmin_mvar > 0.0
        )
        configuration = JabrDiscreteConfiguration(
            generator_on=tuple(
                0 if index == target else 1
                for index in range(len(network.generators))
            ),
            capacitor_mvar_at_1pu=(0.0,),
            inductor_mvar_at_1pu=(0.0,),
        )
        fixed = apply_jabr_configuration(network, controls, configuration)
        pg = tuple(
            0.0 if index == target else generator.pg_mw
            for index, generator in enumerate(fixed.generators)
        )
        qg = tuple(
            0.0 if index == target else generator.qg_mvar
            for index, generator in enumerate(fixed.generators)
        )
        voltages = tuple(
            bus.vm
            * complex(
                math.cos(math.radians(bus.va_deg)),
                math.sin(math.radians(bus.va_deg)),
            )
            for bus in fixed.buses
        )
        violations = _limit_violations(
            fixed,
            pg,
            qg,
            voltages,
            (0.0j,) * len(fixed.branches),
            (0.0j,) * len(fixed.branches),
            thermal_limit_model="active_power",
        )

        self.assertGreater(fixed.generators[target].qmin_mvar, 0.0)
        self.assertEqual(violations[len(fixed.buses) + target], 0.0)


if __name__ == "__main__":
    unittest.main()
