import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_benefit_preregistration.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30ProfileABenefitProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        sources = cls.registration["source_artifacts"]
        cls.m_result = json.loads(
            (ROOT / sources["profile_a_m"]["path"]).read_text(
                encoding="utf-8"
            )
        )
        cls.zero_result = json.loads(
            (ROOT / sources["zero_feasibility"]["path"]).read_text(
                encoding="utf-8"
            )
        )

    def test_runner_and_all_inputs_are_hash_locked(self):
        registration = self.registration
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_BENEFIT_CERTIFICATE",
        )
        self.assertEqual(
            _sha256(ROOT / registration["runner"]["path"]),
            registration["runner"]["sha256"],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(_sha256(ROOT / item["path"]), item["sha256"])

    def test_five_percent_ceiling_is_frozen_before_the_ac_solve(self):
        evidence = self.registration["frozen_evidence"]
        certificate = self.registration["certificate"]
        beta = certificate["relative_benefit_threshold"]
        self.assertEqual(beta, 0.05)
        self.assertAlmostEqual(
            certificate["zero_tap_objective_ceiling"],
            evidence["selected_ac_upper_bound"] / (1.0 - beta),
            places=9,
        )
        self.assertEqual(
            certificate["required_solver_status"],
            "OBJECTIVE_CEILING_SET_INFEASIBLE",
        )
        self.assertTrue(certificate["no_fallback_or_second_ceiling"])

    def test_source_m_has_every_algorithmic_and_physical_core_certificate(self):
        row = self.m_result["benchmark"]["rows"][0]
        evidence = self.registration["frozen_evidence"]
        self.assertEqual(row["tap_vector"], evidence["selected_tap"])
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(row["branching_certificate_status"], "PASS")
        self.assertLessEqual(row["gap_percent"], 0.5)
        self.assertEqual(row["selector_binary_count"], 26)
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertFalse(row["active_path_uses_exhaustive_truth"])
        self.assertEqual(row["full_oracle_and_reference_distinct_taps"], 39)
        self.assertLessEqual(
            row["full_oracle_and_reference_tap_fraction"],
            0.5,
        )
        self.assertEqual(row["tap_cost"], 0.0)
        self.assertEqual(
            self.m_result["selected_tap_original_ac_audit"]["status"],
            "PASS",
        )

    def test_zero_physical_evidence_and_post_m_boundary_are_explicit(self):
        factor_sha = self.registration["scenario_identity"]["factor_sha256"]
        rows = [
            row for row in self.zero_result["ac_rows"]
            if row["tap_vector"] == [0, 0]
            and row["scenario_factor_sha256"] == factor_sha
        ]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["physical_status"], "PASS")
        self.assertLessEqual(rows[0]["max_power_balance_residual_mva"], 1e-6)
        self.assertEqual(rows[0]["max_limit_violation"], 0.0)
        boundary = self.registration["information_boundary"]
        self.assertEqual(boundary["timing"], "post-M validation only")
        forbidden = " ".join(boundary["forbidden"])
        self.assertIn("rerun or alter M", forbidden)
        self.assertIn("second ceiling", forbidden)
        self.assertIn("complete B2 comparator", forbidden)


if __name__ == "__main__":
    unittest.main()
