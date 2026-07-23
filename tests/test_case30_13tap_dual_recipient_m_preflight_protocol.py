import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_dual_recipient_m_preflight import (
    _scenario_set,
)
from pst_decomp.pst_13tap_physical import build_preregistered_physical_bundle


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_m_preflight_preregistration.json"
)
EXPECTED_SHA256 = (
    "880d83dbf4763fb37c0ee1c521433a685476e5b3b2f59f766ac1e9a49fa5b371"
)


class Case30DualRecipientMPreflightProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.source = json.loads(
            (
                ROOT
                / cls.registration["training_factor"]["source_artifact_path"]
            ).read_text(encoding="utf-8")
        )
        cls.physical = build_preregistered_physical_bundle()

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

    def test_ac_selected_factor_reconstructs_exactly(self):
        self.assertEqual(self.source["selected_training_share"], 0.125)
        study, scenario_set, _ = _scenario_set(
            self.physical,
            self.registration,
            self.source,
        )
        self.assertEqual(
            tuple(device.branch_index for device in study.pst_devices),
            (0, 5),
        )
        config = self.registration["training_factor"]
        self.assertEqual(
            scenario_set.scenarios[0].factor_sha256,
            config["factor_sha256"],
        )
        self.assertEqual(
            scenario_set.fingerprint,
            config["scenario_set_fingerprint"],
        )

    def test_far_materiality_and_unchanged_v4_are_hard_gates(self):
        physics = self.registration["fixed_physics"]
        self.assertEqual(len(physics["tap_values"]), 13)
        self.assertEqual(physics["step_degrees"], 2.5)
        config = self.registration["m_configuration"]
        self.assertEqual(config["wall_seconds"], 1800.0)
        self.assertEqual(config["max_spatial_nodes"], 7)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertEqual(config["partition_transfer_mode"], "full")
        self.assertTrue(config["use_leaf_parametric_cuts"])
        gates = self.registration["scientific_acceptance"]
        self.assertEqual(gates["far_tap_minimum_index"], 4)
        self.assertEqual(gates["minimum_relative_improvement"], 0.05)
        self.assertEqual(gates["minimum_benefit_to_gap_ratio"], 5.0)
        self.assertIn("missing_dual_leaves_zero", gates["hard_gates"])

    def test_formal_input_is_frozen_and_firewalled(self):
        formal = self.registration["formal_holdout"]
        source_formal = self.source["selected_formal_input"]
        self.assertEqual(
            source_formal["formal_factor_sha256"],
            formal["factor_sha256"],
        )
        self.assertEqual(
            source_formal["formal_scenario_set_fingerprint"],
            formal["scenario_set_fingerprint"],
        )
        self.assertEqual(formal["execution_in_this_stage"], "forbidden")
        forbidden = " ".join(
            self.registration["information_firewall"]["formal_M_may_not_read"]
        )
        self.assertIn("TRAIN M tap", forbidden)
        self.assertIn("exhaustive 169-vector truth", forbidden)


if __name__ == "__main__":
    unittest.main()
