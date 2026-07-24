import hashlib
import json
import subprocess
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
MODEL_IDENTITY_AMENDMENT = (
    ROOT
    / "experiments"
    / "case30_certified_optimal_cut_separation_model_identity_amendment_v1.json"
)
MODEL_IDENTITY_AMENDMENT_HASH = MODEL_IDENTITY_AMENDMENT.with_suffix(
    ".sha256"
)
PARTITION_RECOVERY_AUDIT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_certified_optimal_cut_separation_partition_recovery_audit_v1.json"
)
PARTITION_RECOVERY_AUDIT_HASH = PARTITION_RECOVERY_AUDIT.with_suffix(
    ".sha256"
)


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

    def test_phase_shift_identity_amendment_forbids_duplicate_delta_claim(self):
        payload = json.loads(MODEL_IDENTITY_AMENDMENT.read_text())
        recorded = MODEL_IDENTITY_AMENDMENT_HASH.read_text().split()[0]
        actual = hashlib.sha256(
            MODEL_IDENTITY_AMENDMENT.read_bytes()
        ).hexdigest()

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            "FROZEN_CLAIM_BOUNDARY_CORRECTION_NO_COMPUTATIONAL_CHANGE",
        )
        self.assertEqual(
            payload["applies_to"]["protocol_sha256"],
            hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            payload["applies_to"]["input_gate_result_sha256"],
            hashlib.sha256(CASE30_RESULT.read_bytes()).hexdigest(),
        )
        correction = payload["correction"]
        self.assertIn(
            "not a missing structure",
            correction["incorrect_future_claim_forbidden"],
        )
        self.assertIn(
            "beta_p_k = a_p + b_p Delta_p k",
            correction["linear_delta_cut_mapping"],
        )
        self.assertIn(
            "subfamily",
            correction["linear_delta_cut_mapping"],
        )
        self.assertIn(
            "cannot strengthen",
            correction["lp_strength_conclusion"],
        )
        literature = payload["literature_evidence"]
        literature_path = ROOT / literature["path"]
        self.assertEqual(
            literature["sha256"],
            hashlib.sha256(literature_path.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            literature["introduced_by_commit"],
            "87ef9c618170bba34d43d7128022d955ccc5a1fd",
        )
        for evidence in payload["code_evidence"].values():
            path = ROOT / evidence["path"]
            current_text = path.read_text(encoding="utf-8")
            symbols = evidence.get("symbols", (evidence.get("symbol"),))
            for symbol in symbols:
                self.assertIn(symbol.split(".")[-1], current_text)
            current_sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if evidence["sha256"] != current_sha:
                historical = subprocess.run(
                    [
                        "git",
                        "show",
                        f"80f54ce:{evidence['path']}",
                    ],
                    cwd=ROOT,
                    check=True,
                    capture_output=True,
                ).stdout
                self.assertEqual(
                    evidence["sha256"],
                    hashlib.sha256(historical).hexdigest(),
                )
        self.assertFalse(payload["s_star_gate"]["definition_changed"])
        self.assertFalse(payload["s_star_gate"]["thresholds_changed"])
        self.assertTrue(
            payload["conditional_theory_boundary"][
                "implementation_before_activation_forbidden"
            ]
        )
        self.assertTrue(all(
            value is False
            for value in payload["execution"].values()
        ))

    def test_partition_recovery_audit_rejects_nonidentical_snapshots(self):
        payload = json.loads(PARTITION_RECOVERY_AUDIT.read_text())
        recorded = PARTITION_RECOVERY_AUDIT_HASH.read_text().split()[0]
        actual = hashlib.sha256(
            PARTITION_RECOVERY_AUDIT.read_bytes()
        ).hexdigest()

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            (
                "PARTIAL_NUMERICAL_BLOCKER_CONFIRMED_AFTER_"
                "GIT_OBJECT_RECOVERY_AUDIT"
            ),
        )
        self.assertEqual(
            payload["applies_to"]["protocol_sha256"],
            hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            payload["applies_to"]["input_gate_result_sha256"],
            hashlib.sha256(CASE30_RESULT.read_bytes()).hexdigest(),
        )
        required = payload["required_snapshot_identity"]
        reachable = payload["reachable_history_search"]
        unreachable = payload["unreachable_object_search"]
        decision = payload["decision"]

        self.assertEqual(required["pst_branch_indices"], [0, 5])
        self.assertEqual(required["challenger_tap_vector"], [5, -3])
        self.assertEqual(
            reachable["case30_13tap_json_with_partition_marker_count"],
            0,
        )
        self.assertEqual(
            reachable["exact_required_pst_branch_match_count"],
            0,
        )
        self.assertNotEqual(
            reachable["candidate_common_pst_branch_indices"],
            required["pst_branch_indices"],
        )
        self.assertNotEqual(
            reachable["candidate_common_scenario_fingerprint"],
            required["optimizer_scenario_fingerprint"],
        )
        self.assertEqual(
            unreachable["exact_required_pst_branch_match_count"],
            0,
        )
        self.assertFalse(decision["exact_partition_snapshot_found"])
        self.assertFalse(decision["s_old_defined"])
        self.assertFalse(decision["s_star_defined"])
        self.assertFalse(
            decision["family_insufficiency_conclusion_allowed"]
        )
        self.assertFalse(
            decision["fixed_y_kocuk_reconstruction_rerun_allowed"]
        )
        self.assertTrue(all(
            value is False
            for value in payload["execution"].values()
        ))


if __name__ == "__main__":
    unittest.main()
