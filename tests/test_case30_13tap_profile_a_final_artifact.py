import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT / "results/experiments/case30_13tap_profile_a_final_v1.json"
)
EXPECTED_SHA256 = (
    "f18e41128df61e0ec88b5ddc41f83cc7f99a57b42d3d658ffecd493ecb2f2cee"
)


class Case30ProfileAFinalArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_artifact_is_hash_locked_and_core_closure_passes(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.payload["status"],
            "PASS_CASE30_PROFILE_A_CORE_CLOSURE__B2_COMPARATOR_PARTIAL",
        )
        self.assertTrue(self.payload["core_case_closed"])
        self.assertFalse(self.payload["project_complete"])
        self.assertTrue(
            all(self.payload["core_scientific_checks"].values())
        )

    def test_core_contains_every_requested_physical_and_theory_gate(self):
        evidence = self.payload["evidence_summary"]
        self.assertEqual(evidence["selected_tap"], [4, 0])
        self.assertEqual(evidence["maximum_phase_shift_degrees"], 10.0)
        self.assertLessEqual(evidence["m_gap_percent"], 0.5)
        self.assertEqual(evidence["strict_luo_status"], "PASS")
        self.assertEqual(
            evidence["integrated_kocuk_luo_status"],
            "PASS",
        )
        self.assertEqual(
            evidence["final_spatial_certificate_status"],
            "PASS",
        )
        self.assertGreaterEqual(
            evidence["relative_benefit_lower_bound"],
            0.05,
        )
        self.assertGreater(
            evidence["absolute_benefit_lower_bound"],
            evidence["m_certificate_width"],
        )
        self.assertEqual(evidence["combined_tap_access"], 39)
        self.assertEqual(evidence["analytical_cartesian_count"], 169)
        self.assertLess(evidence["combined_access_fraction"], 0.3)

    def test_b2_partial_boundary_is_preserved_without_weakening_core(self):
        self.assertEqual(
            self.payload["independent_b2_comparator"],
            "PARTIAL_NUMERIC_ERROR",
        )
        self.assertTrue(all(self.payload["b2_boundary_checks"].values()))
        may_not = " ".join(
            self.payload["publication_boundary"]["may_not_claim"]
        )
        self.assertIn("complete or agreeing same-factor B2", may_not)
        self.assertIn("project or manuscript completion", may_not)


if __name__ == "__main__":
    unittest.main()
