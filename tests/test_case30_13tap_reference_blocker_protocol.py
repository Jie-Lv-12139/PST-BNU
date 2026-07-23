import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_reference_blocker_current import (
    REGISTRATION,
    _load_registration,
    _matches_registered_blocker,
)


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_REGISTRATION_SHA256 = (
    "31f99dfec2aa8f8755112be3e113d97dc2232aaf0ad4c0e79d5321bf7ea7923d"
)


class Case30ReferenceBlockerProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_protocol_runner_and_current_inputs_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(),
            EXPECTED_REGISTRATION_SHA256,
        )
        registration, registration_sha, formal, amendment = _load_registration()
        self.assertEqual(registration_sha, EXPECTED_REGISTRATION_SHA256)
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_CURRENT_REPRODUCTION",
        )
        runner = ROOT / registration["current_arm"]["runner_path"]
        self.assertEqual(
            hashlib.sha256(runner.read_bytes()).hexdigest(),
            registration["current_arm"]["runner_sha256"],
        )
        for item in registration["current_arm"]["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )
        shared = registration["shared_formal_factor"]
        self.assertEqual(
            hashlib.sha256(
                (ROOT / shared["preregistration_path"]).read_bytes()
            ).hexdigest(),
            shared["preregistration_sha256"],
        )
        self.assertEqual(
            hashlib.sha256(
                (ROOT / shared["execution_amendment_path"]).read_bytes()
            ).hexdigest(),
            shared["execution_amendment_sha256"],
        )
        self.assertEqual(formal["formal_factor"]["role"], "FORMAL_TEST")
        self.assertEqual(
            amendment["interface_correction"]["optimizer_role_encoding"],
            "INTEGRATION",
        )

    def test_diagnostic_budget_physics_and_nonclaims_are_frozen(self):
        shared = self.registration["shared_formal_factor"]
        self.assertEqual(shared["placement"], [0, 5])
        self.assertEqual(shared["tap_values"], list(range(-6, 7)))
        self.assertEqual(shared["step_degrees"], 2.5)
        self.assertEqual(shared["direct_tap_cost"], 0.0)
        config = self.registration["current_arm"]["solver_configuration"]
        self.assertEqual(config["max_iterations"], 2)
        self.assertEqual(config["max_wall_seconds"], 900.0)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["relative_gap_tolerance"], 0.0)
        self.assertFalse(config["require_branching_certificate"])
        self.assertIn(
            "Neither arm is FORMAL paper evidence.",
            self.registration["non_claims"],
        )

    def test_v5_is_conditional_and_cannot_be_merged_before_gate(self):
        v5 = self.registration["v5_counterfactual_arm"]
        self.assertEqual(
            v5["authorization_condition"],
            "current_arm.v5_counterfactual_authorized must be true",
        )
        self.assertIn("temporary detached worktree", v5["execution_mode"])
        self.assertIn("never merge or cherry-pick", v5["execution_mode"])
        self.assertIn(
            "partition_reference_selection_fallback_count_zero",
            v5["success_gate"],
        )
        self.assertIn(
            "source_seed_reference_not_solved",
            v5["stop_rule"],
        )

    def test_exact_reason_match_is_the_only_v5_authorization(self):
        expected = self.registration["current_arm"]["expected_reproduction"]
        summary = {
            **expected,
            "partition_reference_failure_reasons": list(
                reversed(expected["partition_reference_failure_reasons"])
            ),
            "partition_reference_selection_failure_reasons": list(
                reversed(
                    expected[
                        "partition_reference_selection_failure_reasons"
                    ]
                )
            ),
        }
        self.assertTrue(
            _matches_registered_blocker(summary, self.registration)
        )
        summary["partition_reference_selection_failure_reasons"] = [
            "current_master:different_failure"
        ]
        self.assertFalse(
            _matches_registered_blocker(summary, self.registration)
        )


if __name__ == "__main__":
    unittest.main()
