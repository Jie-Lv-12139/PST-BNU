import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT / "results/experiments/case30_13tap_profile_a_benefit_v1.json"
)
EXPECTED_SHA256 = (
    "95eaa8d6a213e12d1dcc5307e4fa1c95dc16b7470f09b3ea1cc0df7151279c15"
)


class Case30ProfileABenefitArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_artifact_is_hash_locked_and_passes(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.payload["status"],
            "PASS_CASE30_PROFILE_A_BENEFIT_CERTIFICATE",
        )
        self.assertTrue(all(self.payload["scientific_checks"].values()))

    def test_objective_ceiling_certifies_material_value(self):
        solve = self.payload["zero_ceiling_solve"]
        benefit = self.payload["certified_benefit"]
        self.assertEqual(
            solve["status"],
            "OBJECTIVE_CEILING_SET_INFEASIBLE",
        )
        self.assertIsNone(solve["objective"])
        self.assertEqual(benefit["relative_lower_bound"], 0.05)
        self.assertTrue(benefit["strict_inequality"])
        self.assertGreater(
            benefit["absolute_lower_bound"],
            benefit["m_certificate_width"],
        )
        self.assertGreater(benefit["benefit_to_m_width_ratio"], 900.0)
        self.assertEqual(self.payload["selected_tap_vector"], [4, 0])


if __name__ == "__main__":
    unittest.main()
