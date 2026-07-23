import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_transfer_reliability_ac_continuation_preregistration.json"
)
EXPECTED_SHA256 = (
    "a5a4554f45faeca41a8120c6fc1d547f881d780ee0b14dc4cddcd50e8468f207"
)


class Case30TransferReliabilityACContinuationProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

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

    def test_only_preexisting_lower_transfers_are_eligible(self):
        candidates = self.registration["candidate_transfers"]
        self.assertEqual(
            [row["total_load_share"] for row in candidates],
            [0.1, 0.15],
        )
        self.assertTrue(all(row["prior_fixed_gate_pass"] for row in candidates))
        self.assertTrue(
            all(row["prior_fixed_far_over_inner_margin"] > 0.015 for row in candidates)
        )
        self.assertEqual(
            self.registration["selection_rule"]["winner"],
            "lowest total-load transfer that passes every confirmed AC gate",
        )

    def test_probe_and_gates_are_material_and_nonenumerative(self):
        probes = tuple(
            tuple(row) for row in self.registration["ac_probe"]["probe_tap_vectors"]
        )
        self.assertEqual(len(probes), 45)
        self.assertEqual(len(frozenset(probes)), 45)
        self.assertLess(len(probes), 169)
        gates = self.registration["training_acceptance"]
        self.assertEqual(gates["far_tap_minimum_index"], 4)
        self.assertGreaterEqual(gates["minimum_relative_improvement"], 0.05)
        self.assertGreaterEqual(gates["minimum_far_over_inner_margin"], 0.02)
        physics = self.registration["fixed_physics"]
        self.assertEqual(physics["pst_branch_indices"], [0, 5])
        self.assertEqual(physics["direct_tap_cost"], 0.0)

    def test_both_future_train_and_formal_inputs_are_precomputed(self):
        rows = self.registration["future_input_map"]
        self.assertEqual([row["training_total_load_share"] for row in rows], [0.1, 0.15])
        for row in rows:
            self.assertAlmostEqual(
                row["formal_total_load_share"],
                0.98 * row["training_total_load_share"],
            )
            self.assertEqual(len(row["training_factor_sha256"]), 64)
            self.assertEqual(len(row["training_scenario_set_fingerprint"]), 64)
            self.assertEqual(len(row["formal_factor_sha256"]), 64)
            self.assertEqual(len(row["formal_scenario_set_fingerprint"]), 64)
        self.assertEqual(
            self.registration["formal_holdout_rule"]["execution_in_this_stage"],
            "forbidden",
        )


if __name__ == "__main__":
    unittest.main()
