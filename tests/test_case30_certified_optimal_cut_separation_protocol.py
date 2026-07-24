import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments"
    / "case30_certified_optimal_cut_separation_development_preregistration.json"
)
PROTOCOL_HASH = PROTOCOL.with_suffix(".sha256")
CASE5_ABLATION = (
    ROOT
    / "results"
    / "experiments"
    / "case5_certified_optimal_cut_separation_ablation_v1.json"
)
CASE30_RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_certified_optimal_cut_separation_development_v1.json"
)
CASE30_RESULT_HASH = CASE30_RESULT.with_suffix(".sha256")


class Case30CertifiedOptimalCutSeparationProtocolTests(
    unittest.TestCase
):
    def test_protocol_hash_and_frozen_point(self):
        payload = json.loads(PROTOCOL.read_text())
        recorded = PROTOCOL_HASH.read_text().split()[0]
        actual = hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            "FROZEN_BEFORE_CASE30_SEPARATOR_EXECUTION",
        )
        self.assertEqual(
            payload["frozen_point"]["challenger_tap_vector"],
            [5, -3],
        )
        self.assertEqual(
            payload["frozen_point"]["current_master_envelope_e"],
            6065.593761424793,
        )
        self.assertEqual(
            payload["frozen_point"]["five_percent_required_threshold_t"],
            6397.165880054511,
        )
        self.assertEqual(
            payload["frozen_point"]["fixed_y_spatial_lower_bound_l_sp"],
            6758.672137374275,
        )

    def test_protocol_forbids_heuristics_rerun_and_false_strength_claim(self):
        payload = json.loads(PROTOCOL.read_text())
        numerical = payload["numerical_protocol"]
        snapshot = payload["required_persisted_partition_snapshot"]
        classification = payload["classification"]

        self.assertFalse(numerical["fallback_allowed"])
        self.assertFalse(numerical["recovery_row_allowed"])
        self.assertFalse(numerical["selector_heuristic_allowed"])
        self.assertFalse(
            numerical["tap_cartesian_product_materialization_allowed"]
        )
        self.assertTrue(
            snapshot["fixed_y_kocuk_rerun_for_reconstruction_forbidden"]
        )
        self.assertEqual(
            classification["cut_strength_increased"],
            "only if s_star_lower_bound > e",
        )

    def test_case5_ablation_reports_certificate_without_strength_lift(self):
        payload = json.loads(CASE5_ABLATION.read_text())
        ablation = payload["ablation"]

        self.assertEqual(
            payload["status"],
            "PASS_CERTIFICATE_ONLY_NO_MATERIAL_CUT_LIFT",
        )
        self.assertFalse(ablation["material_cut_strength_increase"])
        self.assertEqual(ablation["certified_lift_lower_bound"], 0.0)
        self.assertLess(
            ablation["certified_lift_upper_bound"],
            1e-3,
        )
        self.assertTrue(ablation["master_envelope_non_decrease"])
        self.assertGreaterEqual(
            ablation["post_separation_envelope_lower_bound"],
            ablation["production_partition_cglp_support_s_old"],
        )

    def test_case30_result_stops_before_solver_when_snapshot_is_missing(self):
        payload = json.loads(CASE30_RESULT.read_text())
        recorded = CASE30_RESULT_HASH.read_text().split()[0]
        actual = hashlib.sha256(CASE30_RESULT.read_bytes()).hexdigest()

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            "PARTIAL_NUMERICAL_BLOCKER_MISSING_INHERITED_PARTITION",
        )
        self.assertFalse(payload["partition_snapshot_found"])
        self.assertEqual(payload["complete_partition_record_count"], 0)
        self.assertFalse(
            payload["classification"]["theory_conclusion_allowed"]
        )
        self.assertIsNone(
            payload["required_ablation"]["s_star_lower_bound"]
        )
        self.assertIsNone(
            payload["required_ablation"]["cut_strength_increased"]
        )
        self.assertTrue(all(
            value is False
            for value in payload["solver_execution"].values()
        ))


if __name__ == "__main__":
    unittest.main()
