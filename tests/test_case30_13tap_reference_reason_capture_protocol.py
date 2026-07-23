import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_reference_reason_capture import (
    REGISTRATION,
    _capture_status,
    _load_registration,
)


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_REGISTRATION_SHA256 = (
    "1fa2f7afa475bfc3151f399f6364ea1c4373be8d45e2012c6b1640d1f6b3b33a"
)


class Case30ReferenceReasonCaptureProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_protocol_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(),
            EXPECTED_REGISTRATION_SHA256,
        )
        registration, registration_sha, formal, amendment = _load_registration()
        self.assertEqual(registration_sha, EXPECTED_REGISTRATION_SHA256)
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_REASON_CAPTURE",
        )
        runner = ROOT / registration["runner"]["path"]
        self.assertEqual(
            hashlib.sha256(runner.read_bytes()).hexdigest(),
            registration["runner"]["sha256"],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )
        self.assertEqual(formal["formal_factor"]["role"], "FORMAL_TEST")
        self.assertEqual(
            amendment["interface_correction"]["optimizer_role_encoding"],
            "INTEGRATION",
        )

    def test_minimum_control_flow_and_resource_delta_are_frozen(self):
        config = self.registration["solver_configuration"]
        self.assertEqual(config["max_iterations"], 3)
        self.assertEqual(config["relative_gap_tolerance"], 0.01)
        self.assertEqual(config["max_wall_seconds"], 1200.0)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertFalse(config["require_branching_certificate"])
        isolation = self.registration["control_flow_isolation"]
        self.assertEqual(len(isolation["difference_from_prior_arm"]), 2)
        self.assertIn(
            "max_iterations increases from 2 to 3",
            isolation["difference_from_prior_arm"][0],
        )
        self.assertFalse(
            self.registration["post_result_authority"]["v5_authorized"]
        )
        self.assertFalse(
            self.registration["post_result_authority"][
                "algorithm_change_authorized"
            ]
        )

    def test_capture_gate_requires_two_rounds_zero_missing_duals(self):
        clean = {
            "partition_reference_round_count": 2,
            "missing_dual_leaf_count": 0,
            "missing_dual_row_count": 0,
            "partition_reference_failure_count": 0,
            "partition_reference_selection_failure_count": 0,
            "partition_reference_selection_fallback_count": 0,
            "partition_reference_failure_reasons": [],
            "partition_reference_selection_failure_reasons": [],
            "partition_reference_selection_fallback_reasons": [],
        }
        self.assertEqual(
            _capture_status(clean, 2),
            "CAPTURED_CLEAN_REQUIRED_REFERENCE_ROUNDS",
        )
        failed = {
            **clean,
            "partition_reference_failure_count": 1,
            "partition_reference_failure_reasons": ["failure"],
        }
        self.assertEqual(
            _capture_status(failed, 2),
            "CAPTURED_COMPLETE_REFERENCE_FAILURE_REASONS",
        )
        failed["missing_dual_leaf_count"] = 1
        self.assertEqual(_capture_status(failed, 2), "CAPTURE_INCOMPLETE")


if __name__ == "__main__":
    unittest.main()
