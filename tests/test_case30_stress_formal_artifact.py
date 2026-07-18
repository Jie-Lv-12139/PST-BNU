import hashlib
import json
import unittest
from pathlib import Path

from pst_decomp.case30_stress_oos import summarize_case30_stress_oos
from pst_decomp.case30_stress_protocol import (
    Case30StressProtocolConfig,
    build_case30_stress_protocol_plan,
)


ROOT = Path(__file__).resolve().parents[1]
STEM = (
    ROOT
    / "results/experiments/"
    "pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111"
)
RAW = STEM.with_suffix(".json")
REPORT = STEM.with_suffix(".md")
CHECKPOINT = Path(f"{STEM}_checkpoint.json")
MANIFEST = Path(f"{STEM}_scenario_manifest.json")
EXPECTED_SHA256 = {
    RAW: "8f910c4969135228e66564174eaec333d2fc4024e785c12b54cc83b11e95e283",
    REPORT: "71ab2ce89bfe1787c171b6a628a5db9f9b49cdb2bc9d30d963c21636e65ab17c",
    CHECKPOINT: "c9d7fa35cff482fff05e197f21805d65f2ea6334d2da2e3506af2c4c21625697",
    MANIFEST: "3da28e832e927bff802362176bc1b7d0f2b6b12634534f279f2c99592405d46d",
}


class Case30StressFormalArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = Case30StressProtocolConfig.from_record(json.loads(
            (
                ROOT / "experiments/pglib_case30_stress_protocol.json"
            ).read_text(encoding="utf-8")
        ))
        cls.plan = build_case30_stress_protocol_plan(
            cls.config,
            project_root=ROOT,
        )
        cls.raw = json.loads(RAW.read_text(encoding="utf-8"))
        cls.checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_artifacts_are_hash_sealed_and_plan_bound(self):
        for path, expected in EXPECTED_SHA256.items():
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                expected,
            )
        self.assertEqual(self.raw["status"], "PASS")
        self.assertEqual(
            self.raw["protocol_plan_fingerprint"],
            self.plan.fingerprint,
        )
        self.assertEqual(
            self.raw["checkpoint_sha256"],
            EXPECTED_SHA256[CHECKPOINT],
        )
        self.assertEqual(self.checkpoint["phase"], "COMPLETE")
        self.assertEqual(self.checkpoint["execution_status"], "PASS")
        self.assertEqual(self.checkpoint["resume_count"], 0)

    def test_calibration_and_test_pass_the_frozen_rule(self):
        calibration = self.raw["calibration_summary"]
        test = self.raw["test_summary"]
        for summary, count in ((calibration, 20), (test, 36)):
            self.assertEqual(summary["status"], "PASS")
            self.assertEqual(summary["batch_count"], count)
            self.assertTrue(summary["physical_complete"])
            self.assertTrue(summary["quality_complete"])
            self.assertEqual(summary["worker_failure_count"], 0)
            self.assertFalse(summary["global_cost_certification_complete"])
            self.assertEqual(summary["globally_cost_certified_row_count"], 0)
            self.assertLessEqual(
                summary["candidate_mean_cost_increase_fraction"],
                self.config.maximum_mean_cost_increase_fraction,
            )
            comparison = summary["paired_conditional_cvar_comparison"]
            self.assertLess(comparison["mean_candidate_minus_baseline"], 0.0)
            self.assertLess(comparison["confidence_interval_upper"], 0.0)
            self.assertTrue(all(
                row["candidate_minus_baseline_conditional_cvar"] < 0.0
                for row in summary["batch_metrics"]
            ))
        self.assertAlmostEqual(
            test["paired_conditional_cvar_comparison"][
                "mean_candidate_minus_baseline"
            ],
            -0.08501665780381194,
        )
        self.assertAlmostEqual(
            test["paired_conditional_cvar_comparison"][
                "confidence_interval_upper"
            ],
            -0.0816061659027781,
        )
        self.assertAlmostEqual(
            test["candidate_mean_cost_increase_fraction"],
            3.5275172240191276e-06,
        )

    def test_checkpoint_rows_close_physics_tail_quality_and_disjointness(self):
        calibration = self.checkpoint["calibration_batches"]
        tests = self.checkpoint["test_batches"]
        self.assertEqual(len(calibration), 20)
        self.assertEqual(len(tests), 36)
        self.assertEqual(sum(len(row["ac_rows"]) for row in calibration), 800)
        self.assertEqual(sum(len(row["ac_rows"]) for row in tests), 1440)
        factor_hashes = set()
        for batches in (calibration, tests):
            for batch in batches:
                self.assertTrue(batch["physical_complete"])
                self.assertTrue(batch["quality_complete"])
                self.assertTrue(batch["terminal_quality_membership_closed"])
                self.assertEqual(batch["worker_failure_count"], 0)
                self.assertTrue(
                    set(batch["tail_quality_scenario_indices"]).issubset(
                        batch["terminal_validated_scenario_indices"]
                    )
                )
                for row in batch["ac_rows"]:
                    self.assertEqual(row["physical_status"], "PASS")
                    self.assertLessEqual(
                        row["max_power_balance_residual_mva"],
                        1e-6,
                    )
                    self.assertLessEqual(row["max_limit_violation"], 1e-6)
                    factor_hashes.add(row["scenario_factor_sha256"])
        self.assertEqual(len(factor_hashes), 1120)

    def test_summaries_recompute_exactly_from_checkpoint(self):
        for key, summary_key, minimum in (
            ("calibration_batches", "calibration_summary", 20),
            ("test_batches", "test_summary", 36),
        ):
            recomputed = summarize_case30_stress_oos(
                self.checkpoint[key],
                baseline_tap_vector=self.plan.saa_tap_vector,
                candidate_tap_vector=self.plan.dro_tap_vector,
                cvar_level=self.config.cvar_level,
                confidence_level=self.config.confidence_level,
                maximum_mean_cost_increase_fraction=(
                    self.config.maximum_mean_cost_increase_fraction
                ),
                minimum_batch_count=minimum,
            )
            self.assertEqual(recomputed, self.checkpoint[summary_key])

    def test_deterministic_comparator_is_policy_identity_not_duplicate_rows(self):
        self.assertTrue(self.raw["deterministic_dro_policy_identity"])
        self.assertEqual(
            self.raw["policies"]["deterministic"]["tap_vector"],
            self.raw["policies"]["dro_rho0p2"]["tap_vector"],
        )
        policy_names = {
            tuple(row["tap_vector"])
            for batch in self.checkpoint["test_batches"]
            for row in batch["ac_rows"]
        }
        self.assertEqual(policy_names, {(1, -1), (1, 0)})


if __name__ == "__main__":
    unittest.main()
