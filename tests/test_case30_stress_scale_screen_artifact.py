import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_pglib_case30_congestion_stress_training import (
    _load_and_validate_scale_screen,
)
from pst_decomp.case30_stress_protocol import build_case30_stress_study
from pst_decomp.matpower_congestion_stress import (
    CongestionStressDistributionConfig,
    build_congestion_stress_distribution_scenario_set,
)
from pst_decomp.case30_stress_protocol import Case30StressProtocolConfig


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/"
    "pglib_case30_pst2_congestion_stress_distribution_ac_screen-"
    "n12-s2026080111.json"
)
TRANSFER_RECOVERY_SUMMARY = (
    ROOT
    / "results/experiments/"
    "pglib_case30_pst2_congestion_stress_distribution_m_training-"
    "n12-s2026080111-rho0p2-main7400-certreserve800-"
    "fractional-face1-r1-summary.json"
)
EXPECTED_SHA256 = (
    "7ae8401167c8f80e6fc5ef2d41a9fccefe5132e73d2ae8f2901552ce33db1a83"
)


class Case30StressScaleScreenArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_and_target_radius_gate_are_frozen(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.record["go_gate"],
            "PASS_FOR_SOLVER_HEAVY_TRAINING_SCALE",
        )
        self.assertTrue(self.record["physical_complete"])
        self.assertTrue(
            self.record["candidate_quality_refinement_complete"]
        )
        self.assertTrue(
            self.record["training_scale_target_radius_separation"]
        )
        rows = self.record["training_scale_target_radius_rows"]
        self.assertEqual(
            tuple((row["radius"], tuple(row["best_tap_vector"])) for row in rows),
            ((0.0, (1, -1)), (0.2, (1, 0))),
        )
        self.assertGreater(min(row["runner_up_margin"] for row in rows), 0.005)

    def test_all_taps_are_physical_and_finalists_receive_60_seconds(self):
        self.assertEqual(len(self.record["ac_rows"]), 12 * 9)
        self.assertEqual(self.record["ac_oracle_calls"], 132)
        self.assertEqual(self.record["worker_failure_count"], 0)
        self.assertTrue(all(
            row["physical_status"] == "PASS"
            for row in self.record["ac_rows"]
        ))
        self.assertLessEqual(max(
            row["max_power_balance_residual_mva"]
            for row in self.record["ac_rows"]
        ), 1e-6)
        self.assertEqual(max(
            row["max_limit_violation"]
            for row in self.record["ac_rows"]
        ), 0.0)
        self.assertEqual(
            self.record["refinement_candidate_tap_vectors"],
            [[1, -1], [1, 0]],
        )
        refinement = self.record["attempts"][-1]
        self.assertTrue(refinement["candidate_quality_refinement"])
        self.assertEqual(refinement["ac_time_limit_seconds_per_solve"], 60.0)
        self.assertEqual(refinement["ac_oracle_calls"], 24)

    def test_training_scenario_set_reproduces_exactly(self):
        config = Case30StressProtocolConfig.from_record(json.loads(
            (
                ROOT / "experiments/pglib_case30_stress_protocol.json"
            ).read_text(encoding="utf-8")
        ))
        study = build_case30_stress_study(config, project_root=ROOT)
        scenarios = build_congestion_stress_distribution_scenario_set(
            study,
            role="TRAIN",
            config=CongestionStressDistributionConfig(
                scenario_count=12,
                seed=2026080111,
            ),
        )
        self.assertEqual(
            scenarios.fingerprint,
            self.record["scenario_set_fingerprint"],
        )

    def test_training_runner_accepts_only_the_hash_sealed_screen(self):
        for radius, tap in ((0.0, (1, -1)), (0.2, (1, 0))):
            validated = _load_and_validate_scale_screen(
                ARTIFACT,
                expected_sha256=EXPECTED_SHA256,
                radius=radius,
                scenario_count=12,
                seed=2026080111,
            )
            self.assertEqual(validated["expected_tap_vector"], tap)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            _load_and_validate_scale_screen(
                ARTIFACT,
                expected_sha256="0" * 64,
                radius=0.0,
                scenario_count=12,
                seed=2026080111,
            )

    def test_pure_transfer_recovery_is_frozen_as_negative(self):
        summary = json.loads(
            TRANSFER_RECOVERY_SUMMARY.read_text(encoding="utf-8")
        )
        self.assertEqual(summary["status"], "PARTIAL")
        self.assertEqual(summary["retry_status"], "NOT_AUTHORIZED")
        self.assertEqual(summary["expected_screen_tap_vector"], [1, 0])
        self.assertEqual(summary["best_tap_vector"], [1, -1])
        self.assertEqual(summary["strict_luo_status"], "PASS")
        self.assertEqual(summary["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(summary["branching_certificate_status"], "PASS")
        self.assertEqual(
            summary["full_oracle_and_reference_tap_fraction"],
            1.0,
        )
        self.assertEqual(
            summary["partition_fractional_reanchor_master_cut_count"],
            0,
        )
        self.assertEqual(summary["partition_reference_failure_count"], 1)
        self.assertEqual(
            summary["partition_reference_failure_reasons"],
            ["fractional_reanchor_PARTIAL"],
        )
        self.assertGreater(summary["relative_gap"], 0.08)
        raw_path = ROOT / summary["raw_artifact_path"]
        if raw_path.is_file():
            self.assertEqual(
                hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                summary["raw_artifact_sha256"],
            )


if __name__ == "__main__":
    unittest.main()
