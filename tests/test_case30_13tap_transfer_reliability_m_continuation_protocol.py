import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments/case30_13tap_transfer_reliability_m_continuation_preregistration.json"
AMENDMENT = ROOT / "experiments/case30_13tap_transfer_reliability_m_continuation_execution_amendment.json"
EXPECTED_SHA256 = "d42af2b9ff424a8575a575b904759d7721ddf72711686b519475dd7c1d0d181c"


class Case30TransferReliabilityMContinuationProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_registration_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(), EXPECTED_SHA256)
        self.assertEqual(self.registration["status"], "FROZEN_BEFORE_EXECUTION")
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
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )

    def test_single_fifteen_percent_row_and_unchanged_v4_are_frozen(self):
        factor = self.registration["training_factor"]
        self.assertEqual(factor["total_load_share"], 0.15)
        self.assertEqual(
            factor["factor_sha256"],
            "2d66e6e203ef4103b63c161e2acc352c2706f7a19190e86e84b729ac9a3ebee6",
        )
        config = self.registration["m_configuration"]
        self.assertEqual(config["wall_seconds"], 1800.0)
        self.assertEqual(config["relative_gap_tolerance"], 0.02)
        self.assertEqual(config["max_spatial_nodes"], 7)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertEqual(config["partition_transfer_mode"], "full")
        self.assertTrue(config["use_leaf_parametric_cuts"])

    def test_formal_is_fixed_firewalled_and_unexecuted(self):
        formal = self.registration["formal_holdout"]
        self.assertEqual(formal["formal_total_load_share"], 0.147)
        self.assertEqual(
            formal["factor_sha256"],
            "e5ec3634072677d4b8c5aa0bc25918df753a9245eeb0fb35e62516eff163c95e",
        )
        self.assertEqual(formal["execution_in_this_stage"], "forbidden")
        self.assertTrue(
            self.registration["stopping_rule"][
                "no_time_expansion_solver_change_or_additional_transfer"
            ]
        )


if __name__ == "__main__":
    unittest.main()
