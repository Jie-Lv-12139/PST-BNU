import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_profile_a_deterministic_m_v1.json"
)
EXPECTED_SHA256 = (
    "5479e2b3d88351ccec8eaf38fc4655fd26775ca69ef063bf0aab15b219370364"
)


class Case30ProfileADeterministicArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_artifact_is_hash_locked_to_both_frozen_protocols(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.payload["preregistration_sha256"],
            "0df5dec965f24e11b0430c9ee0f7732c0d50c842754029b478f09a7300fadf2f",
        )
        self.assertEqual(
            self.payload["execution_amendment_sha256"],
            "2d985ae319beb938a23361edf83a362aee1d53b5ca16963116d949299bdaac53",
        )

    def test_partial_label_is_caused_by_exactly_one_failed_hard_gate(self):
        self.assertEqual(
            self.payload["status"], "PARTIAL_DETERMINISTIC_M_NO_GO"
        )
        failed = sorted(
            key
            for key, value in self.payload["scientific_checks"].items()
            if not value
        )
        self.assertEqual(failed, ["benchmark_method_status"])
        diagnostics = self.payload["diagnostics"]
        self.assertEqual(diagnostics["benchmark_row_status"], "PARTIAL")
        self.assertEqual(diagnostics["partition_reference_failures"], 2)
        self.assertEqual(diagnostics["leaf_parametric_time_limits"], 0)

    def test_all_named_mathematical_and_physical_certificates_pass(self):
        row = self.payload["benchmark"]["rows"][0]
        self.assertEqual(row["tap_vector"], [4, 0])
        self.assertLessEqual(row["gap_percent"], 0.5)
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(row["branching_certificate_status"], "PASS")
        self.assertEqual(row["selector_binary_count"], 26)
        self.assertFalse(row["active_path_materialized_tap_vectors"])
        self.assertFalse(row["active_path_uses_exhaustive_truth"])
        self.assertEqual(row["full_oracle_and_reference_distinct_taps"], 39)
        self.assertLessEqual(row["full_oracle_and_reference_tap_fraction"], 0.5)
        self.assertEqual(row["scenario_parallel_worker_failure_count"], 0)
        self.assertEqual(row["tap_cost"], 0.0)

        audit = self.payload["selected_tap_original_ac_audit"]
        self.assertEqual(audit["status"], "PASS")
        self.assertEqual(audit["coverage_status"], "COMPLETE")
        self.assertLessEqual(audit["gap_percent"], 0.5)
        self.assertEqual(audit["tap_rows"][0]["physical_status"], "PASS")

    def test_acceleration_paths_were_exercised_without_changing_scope(self):
        row = self.payload["benchmark"]["rows"][0]
        self.assertEqual(row["master_model_build_count"], 1)
        self.assertEqual(row["master_logical_solve_count"], 43)
        self.assertEqual(row["master_reoptimization_count"], 86)
        self.assertEqual(row["perspective_obbt_workers_requested"], 4)
        self.assertEqual(row["perspective_obbt_workers_effective"], 4)
        configuration = self.payload["benchmark"]["run_configuration"]
        self.assertEqual(configuration["scenario_count_active"], 1)
        self.assertEqual(configuration["total_variation_radius"], 0.0)
        self.assertEqual(configuration["m_reads_prior_robust_m_artifact"], "false")
        self.assertEqual(
            configuration["m_reads_benefit_or_comparator_artifact"], "false"
        )


if __name__ == "__main__":
    unittest.main()
