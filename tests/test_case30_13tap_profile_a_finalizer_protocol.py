import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_finalizer_preregistration.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30ProfileAFinalizerProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_runner_and_all_source_artifacts_are_hash_locked(self):
        registration = self.registration
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_FINALIZATION",
        )
        self.assertTrue(registration["no_solver_execution"])
        self.assertEqual(
            _sha256(ROOT / registration["runner"]["path"]),
            registration["runner"]["sha256"],
        )
        for item in registration["source_artifacts"].values():
            self.assertEqual(_sha256(ROOT / item["path"]), item["sha256"])

    def test_policy_matches_the_frozen_user_acceptance_boundary(self):
        policy = self.registration["adjudication_policy"]
        self.assertEqual(policy["maximum_m_gap_percent"], 0.5)
        self.assertEqual(policy["maximum_ac_gap_percent"], 0.5)
        self.assertEqual(policy["maximum_access_fraction"], 0.5)
        self.assertEqual(policy["minimum_relative_benefit"], 0.05)
        self.assertEqual(
            policy["pareto_and_reference_strengthening"],
            "diagnostic_only",
        )
        self.assertIn("strict Luo", policy["accepted_cut_validity"])
        self.assertEqual(
            policy["b2_policy"],
            "Independent B2 completion is reported separately and is not inferred from M. Its frozen numerical error remains PARTIAL.",
        )

    def test_publication_claims_separate_core_closure_from_b2(self):
        boundary = self.registration["publication_boundary"]
        may_claim = " ".join(boundary["may_claim"])
        may_not = " ".join(boundary["may_not_claim"])
        self.assertIn("complete deterministic two-PST", may_claim)
        self.assertIn("39 of 169", may_claim)
        self.assertIn("complete or agreeing same-factor B2", may_not)
        self.assertIn("four-PST 13-position", may_not)
        self.assertIn("project or manuscript completion", may_not)


if __name__ == "__main__":
    unittest.main()
