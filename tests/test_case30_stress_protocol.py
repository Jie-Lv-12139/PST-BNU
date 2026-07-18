import json
import unittest
from dataclasses import replace
from pathlib import Path

from pst_decomp.case30_stress_protocol import (
    STRESS_CHECKPOINT_VERSION,
    STRESS_PROTOCOL_VERSION,
    Case30StressProtocolConfig,
    Case30StressProtocolRegistration,
    build_case30_stress_manifest,
    build_case30_stress_protocol_plan,
    validate_case30_stress_registration,
)


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "experiments/pglib_case30_stress_protocol.json"
REGISTRATION = ROOT / "experiments/pglib_case30_stress_registration.json"


class Case30StressProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = Case30StressProtocolConfig.from_record(
            json.loads(SPEC.read_text(encoding="utf-8"))
        )
        cls.plan = build_case30_stress_protocol_plan(
            cls.config,
            project_root=ROOT,
        )

    def test_frozen_plan_binds_positive_training_and_disjoint_splits(self):
        registration = Case30StressProtocolRegistration.from_record(
            json.loads(REGISTRATION.read_text(encoding="utf-8"))
        )
        validate_case30_stress_registration(registration, self.plan)

        self.assertEqual(
            self.plan.fingerprint,
            "c7589a343e7ffb87c3558659ff51528bccd99d3f1a941423ba7da820e3592435",
        )
        self.assertEqual(self.plan.protocol_version, STRESS_PROTOCOL_VERSION)
        self.assertEqual(
            self.plan.checkpoint_version,
            STRESS_CHECKPOINT_VERSION,
        )
        self.assertEqual(self.plan.pst_branch_indices, (0, 17))
        self.assertEqual(self.plan.pst_endpoints, ((1, 2), (12, 15)))
        self.assertEqual(self.plan.pst_step_degrees, (1.75, 1.75))
        self.assertEqual(self.plan.tap_cost, 0.0)
        self.assertEqual(self.plan.saa_tap_vector, (1, -1))
        self.assertEqual(self.plan.dro_tap_vector, (1, 0))
        self.assertEqual(self.plan.deterministic_tap_vector, (1, 0))
        self.assertTrue(self.plan.deterministic_dro_policy_identity)
        self.assertEqual(self.plan.split_disjointness_status, "PASS")
        self.assertEqual(self.plan.unique_formal_factor_count, 1120)
        self.assertEqual(self.plan.calibration_initial_request_count, 800)
        self.assertEqual(self.plan.test_initial_request_count, 1440)
        self.assertEqual(self.plan.maximum_oos_request_count, 8960)
        self.assertAlmostEqual(
            self.plan.paired_test_design_power,
            0.8306650802152632,
        )

    def test_manifest_reproduces_exact_plan_fingerprints(self):
        manifest = build_case30_stress_manifest(
            self.plan,
            project_root=ROOT,
        )
        self.assertEqual(
            tuple(
                row["scenario_set_fingerprint"]
                for row in manifest["calibration_batches"]
            ),
            self.plan.calibration_batch_fingerprints,
        )
        self.assertEqual(
            tuple(
                row["scenario_set_fingerprint"]
                for row in manifest["test_batches"]
            ),
            self.plan.test_batch_fingerprints,
        )

    def test_physical_step_and_source_hash_are_immutable(self):
        with self.assertRaisesRegex(ValueError, "step must be 1.75"):
            replace(self.config, pst_step_degrees=1.0)
        changed = replace(
            self.config,
            design_screen_sha256="0" * 64,
        )
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            build_case30_stress_protocol_plan(changed, project_root=ROOT)

    def test_test_design_power_floor_rejects_small_batch_count(self):
        with self.assertRaisesRegex(ValueError, "power floor"):
            replace(self.config, test_batch_count=20)


if __name__ == "__main__":
    unittest.main()
