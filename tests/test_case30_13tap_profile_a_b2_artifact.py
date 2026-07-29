import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT / "results/experiments/case30_13tap_profile_a_b2_v1.json"
)
LOG = ARTIFACT.with_suffix(".gurobi.log")
EXPECTED_SHA256 = (
    "69312594a03af5872c42a7d6b49711ca1621351c25a9018a9c051fd86f0f6a2f"
)


class Case30ProfileAB2ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_artifact_and_solver_log_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(LOG.read_bytes()).hexdigest(),
            self.payload["solver_log"]["sha256"],
        )

    def test_result_is_partial_and_never_claims_a_b2_interval(self):
        self.assertEqual(
            self.payload["status"],
            "PARTIAL_CASE30_PROFILE_A_INDEPENDENT_B2_NUMERIC_ERROR",
        )
        audit = self.payload["solver_audit"]
        self.assertEqual(audit["termination"], "NUMERIC")
        self.assertEqual(audit["solution_count"], 0)
        self.assertIsNone(audit["incumbent"])
        self.assertIsNone(audit["relative_gap"])
        self.assertFalse(audit["original_ac_recovery_run"])
        self.assertFalse(
            self.payload["adjudication"]["b2_comparator_complete"]
        )
        self.assertFalse(self.payload["case_closed"])

    def test_information_firewall_and_factorization_survived_failure(self):
        firewall = self.payload["information_firewall"]
        self.assertFalse(firewall["m_artifact_opened"])
        self.assertFalse(firewall["m_tap_bound_cut_or_state_injected"])
        self.assertFalse(firewall["warm_start_used"])
        self.assertFalse(firewall["cartesian_tap_vectors_materialized"])
        audit = self.payload["solver_audit"]
        self.assertEqual(audit["binary_variables"], 26)
        self.assertEqual(audit["model_fingerprint"], "0xdedaad05")
        self.assertEqual(audit["explored_nodes"], 2427)
        self.assertAlmostEqual(
            audit["best_bound_at_termination"],
            6681.52864811,
        )
        self.assertFalse(
            self.payload["adjudication"]["retry_or_retuning_authorized"]
        )


if __name__ == "__main__":
    unittest.main()
