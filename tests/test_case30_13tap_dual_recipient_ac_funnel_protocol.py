import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments/case30_13tap_dual_recipient_ac_funnel_preregistration.json"
AMENDMENT = ROOT / "experiments/case30_13tap_dual_recipient_ac_funnel_execution_amendment.json"
EXPECTED_SHA256 = "d9be34b6f808a02b08b0510339a3dd2226d4e7126684278e9fdb81f12fb57730"


class Case30DualRecipientACFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_registration_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(), EXPECTED_SHA256)
        amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
        self.assertEqual(amendment["base_preregistration_sha256"], EXPECTED_SHA256)
        self.assertEqual(amendment["status"], "FROZEN_BEFORE_CORRECTED_EXECUTION")
        runner = self.registration["runner"]
        self.assertEqual(runner["sha256"], amendment["original_runner_sha256"])
        self.assertEqual(
            hashlib.sha256((ROOT / runner["path"]).read_bytes()).hexdigest(),
            amendment["corrected_runner_sha256"],
        )
        for item in self.registration["frozen_inputs"]:
            self.assertEqual(hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(), item["sha256"])

    def test_direction_reduces_concentration_without_changing_physics(self):
        rows = self.registration["candidate_transfers"]
        self.assertEqual([row["total_load_share"] for row in rows], [0.125, 0.15])
        self.assertTrue(all(row["recipient_bus_2_weight"] == 0.75 for row in rows))
        self.assertTrue(all(row["recipient_bus_5_weight"] == 0.25 for row in rows))
        self.assertTrue(all(row["maximum_bus_multiplier"] < 2.4 for row in rows))
        self.assertTrue(all(row["minimum_bus_multiplier"] > 0.59 for row in rows))
        physics = self.registration["fixed_physics"]
        self.assertEqual(physics["pst_branch_indices"], [0, 5])
        self.assertEqual(physics["direct_tap_cost"], 0.0)
        self.assertTrue(physics["network_topology_lines_generators_costs_unchanged"])

    def test_probe_is_nonenumerative_and_formal_is_closed(self):
        probes = tuple(tuple(row) for row in self.registration["ac_probe"]["probe_tap_vectors"])
        self.assertEqual(len(probes), 45)
        self.assertEqual(len(frozenset(probes)), 45)
        self.assertLess(len(probes), 169)
        self.assertGreaterEqual(self.registration["training_acceptance"]["minimum_far_over_inner_margin"], 0.025)
        self.assertEqual(self.registration["formal_holdout_rule"]["execution_in_this_stage"], "forbidden")
        amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
        self.assertEqual(
            amendment["corrected_formal_scenario_set_fingerprints"]["0.15"],
            self.registration["candidate_transfers"][1][
                "formal_scenario_set_fingerprint"
            ],
        )


if __name__ == "__main__":
    unittest.main()
