import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results/experiments/case30_13tap_reference_blocker_manifest_v1.json"
)
EXPECTED_SHA256 = (
    "bcd0be44d8239e88c87b8c4d4cbb7caeff4a7025743701723f232d4edaf3c527"
)


class Case30ReferenceBlockerManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_manifest_is_immutable_and_never_claims_closure(self):
        self.assertEqual(
            hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.manifest["status"],
            "CAMPAIGN_STOPPED_ON_REPRODUCED_SELECTOR_BLOCKER",
        )
        self.assertEqual(
            self.manifest["claim_scope"],
            "PARTIAL_NO_GO_NOT_CASE_CLOSURE",
        )
        self.assertFalse(self.manifest["case_complete"])
        self.assertFalse(self.manifest["project_complete"])
        self.assertFalse(self.manifest["formal_publication_row_available"])

    def test_all_local_artifact_hashes_match_manifest(self):
        formal = self.manifest["formal_attempt"]
        artifacts = [
            formal["artifact"],
            formal["irreversible_snapshot"],
            formal["terminal_checkpoint"],
        ]
        for arm in self.manifest["diagnostic_arms"]:
            artifacts.append({
                "path": arm["result_path"],
                "sha256": arm["result_sha256"],
            })
        for artifact in artifacts:
            path = ROOT / artifact["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                artifact["sha256"],
            )

    def test_publication_gate_matrix_blocks_completion(self):
        gates = self.manifest["publication_gate_matrix"]
        self.assertEqual(gates["reference_failures_zero"], "FAIL")
        self.assertEqual(gates["selection_failures_zero"], "FAIL")
        self.assertEqual(
            gates["gap_at_most_one_percent"],
            "FAIL_18P8713_PERCENT",
        )
        self.assertEqual(gates["final_spatial_certificate"], "NOT_RUN")
        self.assertEqual(
            gates["original_ac"],
            "NOT_ESTABLISHED_FOR_FORMAL_INCUMBENT",
        )
        self.assertEqual(
            gates["combined_access_not_near_enumeration"],
            "PASS_DIAGNOSTIC_5_OF_169",
        )

    def test_reproduced_blocker_and_v5_no_go_are_frozen(self):
        blocker = self.manifest["reproduced_blocker"]
        self.assertEqual(
            blocker["classification"],
            "NUMERICAL_REFERENCE_SELECTOR_BLOCKER",
        )
        self.assertEqual(len(blocker["cross_case_reproduction"]), 2)
        self.assertFalse(
            blocker["theory_pure_v5_history"]["merged_into_public_line"]
        )
        self.assertFalse(
            blocker["v6_history"]["new_implementation_after_v5"]
        )
        stop = self.manifest["campaign_stop_decision"]
        self.assertTrue(stop["under_twelve_hour_exception_used"])
        self.assertIn(
            "merge or cherry-pick V5",
            stop["forbidden_next_actions"],
        )

    def test_workspace_scope_preserves_user_artifacts_and_firewall(self):
        scope = self.manifest["workspace_scope"]
        self.assertFalse(scope["unrelated_untracked_user_artifacts_modified"])
        self.assertFalse(scope["complete_cartesian_tap_table_materialized"])
        self.assertFalse(scope["train_state_read_by_formal_or_diagnostics"])


if __name__ == "__main__":
    unittest.main()
