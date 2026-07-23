import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _build_study,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_pressure_continuation_ac_funnel_preregistration.json"
)
EXPECTED_SHA256 = (
    "09934f4ae31f0113f854142d87bb140d8f51360d7c10a05b2355611716ed32e3"
)


class Case30PressureContinuationACFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.physical = build_preregistered_physical_bundle()
        cls.source = cls.physical.scenarios.scenarios[1]
        cls.study = _build_study(cls.physical.study.network, (0, 5))

    def test_registration_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.registration["status"], "FROZEN_BEFORE_EXECUTION"
        )
        runner = self.registration["runner"]
        self.assertEqual(
            hashlib.sha256((ROOT / runner["path"]).read_bytes()).hexdigest(),
            runner["sha256"],
        )
        for item in self.registration["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )

    def test_only_load_distribution_changes_and_total_load_is_preserved(self):
        self.assertEqual(
            self.registration["fixed_placement_and_physics"][
                "pst_branch_indices"
            ],
            [0, 5],
        )
        self.assertEqual(
            self.registration["fixed_placement_and_physics"][
                "direct_tap_cost"
            ],
            0.0,
        )
        base_total = sum(bus.pd_mw for bus in self.study.network.buses)
        for candidate in self.registration["candidate_pressures"]:
            alpha = float(candidate["alpha"])
            factors = tuple(
                1.0 + alpha * (float(value) - 1.0)
                for value in self.source.bus_load_multipliers
            )
            self.assertTrue(all(value > 0.0 for value in factors))
            stressed_total = sum(
                bus.pd_mw * factor
                for bus, factor in zip(self.study.network.buses, factors)
            )
            self.assertAlmostEqual(stressed_total, base_total, places=8)
            scenario_set = build_load_scenario_set_from_bus_factors(
                self.study,
                role="TRAIN",
                scenario_names=(f"pressure_alpha_{alpha:.1f}",),
                bus_load_multiplier_rows=(factors,),
                nominal_probabilities=(1.0,),
                generator_name="case30_profile_a_pressure_continuation_v1",
                generator_configuration={"alpha": alpha},
            )
            self.assertEqual(
                scenario_set.scenarios[0].factor_sha256,
                candidate["factor_sha256"],
            )
            self.assertEqual(
                scenario_set.fingerprint,
                candidate["scenario_set_fingerprint"],
            )

    def test_probe_is_fixed_nonenumerative_and_compares_inner_with_far(self):
        probes = tuple(
            tuple(row)
            for row in self.registration["ac_screen"]["probe_tap_vectors"]
        )
        self.assertEqual(len(probes), 45)
        self.assertEqual(len(frozenset(probes)), 45)
        self.assertIn((0, 0), probes)
        self.assertTrue(
            any(max(abs(value) for value in tap) <= 3 for tap in probes)
        )
        self.assertTrue(
            any(max(abs(value) for value in tap) >= 4 for tap in probes)
        )
        self.assertLess(len(probes), 169)
        self.assertGreaterEqual(
            self.registration["training_acceptance"][
                "minimum_relative_improvement"
            ],
            0.05,
        )
        self.assertGreater(
            self.registration["training_acceptance"][
                "minimum_far_over_inner_margin"
            ],
            0.0,
        )

    def test_formal_holdout_rule_is_precomputed_and_firewalled(self):
        rule = self.registration["formal_holdout_rule"]
        self.assertEqual(rule["status"], "RULE_FROZEN_BEFORE_TRAINING_NOT_YET_EXECUTED")
        for expected in rule["candidate_map"]:
            alpha = float(expected["training_alpha"])
            formal_alpha = 1.0 + float(rule["shrink_weight"]) * (alpha - 1.0)
            self.assertAlmostEqual(formal_alpha, expected["formal_alpha"])
            factors = tuple(
                1.0 + formal_alpha * (float(value) - 1.0)
                for value in self.source.bus_load_multipliers
            )
            scenario_set = build_load_scenario_set_from_bus_factors(
                self.study,
                role="TEST",
                scenario_names=(f"formal_pressure_alpha_{formal_alpha:.3f}",),
                bus_load_multiplier_rows=(factors,),
                nominal_probabilities=(1.0,),
                generator_name="case30_profile_a_pressure_holdout_v1",
                generator_configuration={
                    "training_alpha": alpha,
                    "shrink_weight": float(rule["shrink_weight"]),
                    "formal_alpha": formal_alpha,
                },
            )
            self.assertEqual(
                scenario_set.scenarios[0].factor_sha256,
                expected["formal_factor_sha256"],
            )
            self.assertEqual(
                scenario_set.fingerprint,
                expected["formal_scenario_set_fingerprint"],
            )
        forbidden = " ".join(
            self.registration["information_firewall"][
                "future_formal_M_may_not_read"
            ]
        )
        self.assertIn("TRAIN M tap", forbidden)
        self.assertIn("exhaustive 169-vector truth", forbidden)


if __name__ == "__main__":
    unittest.main()
