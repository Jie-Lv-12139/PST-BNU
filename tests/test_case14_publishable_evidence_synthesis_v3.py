"""Regression gates for the native-versus-transfer case14 synthesis."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "results/experiments/case14_publishable_evidence_synthesis_v3.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case14PublishableEvidenceSynthesisV3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.record = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_completion_and_native_transfer_separation(self) -> None:
        self.assertEqual(
            self.record["status"],
            "COMPLETE_CASE14_PUBLISHABLE_EVIDENCE_WITH_NATIVE_JABR",
        )
        self.assertEqual(self.record["completion_classification"], "COMPLETE")
        self.assertEqual(len(self.record["primary_groups"]), 3)
        self.assertTrue(
            self.record["checks"]["native_and_transfer_interpretations_separated"]
        )
        self.assertEqual(
            self.record["interpretation_correction"]["status"],
            "CORRECTED_BY_NATIVE_PUBLIC_REPRODUCTION",
        )

    def test_native_public_gates_and_partial_boundaries(self) -> None:
        checks = self.record["checks"]
        self.assertTrue(checks["native_jabr_public_pipeline_matches_paper_rounded_row"])
        self.assertTrue(
            checks["native_jabr_and_method_m_same_configuration_and_ac_objective"]
        )
        self.assertTrue(checks["native_jabr_and_method_m_original_ac_verified"])
        self.assertTrue(checks["native_method_m_joint_root_dual_certified"])
        self.assertTrue(checks["pst_jabr_row_explicitly_structural_not_verbatim"])
        self.assertTrue(checks["pst_jabr_transfer_had_no_ac_feasible_subproblem"])
        statuses = {item["status"] for item in self.record["partial_items"]}
        self.assertIn("PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE", statuses)
        self.assertIn("PARTIAL_JOINT_ROOT_ONLY_NO_ITERATIVE_CGLP_OBBT", statuses)
        self.assertIn("PARTIAL_SINGLE_NATIVE_PUBLIC_INSTANCE", statuses)

    def test_all_sources_are_hash_gated(self) -> None:
        for source in self.record["source_manifest"].values():
            path = ROOT / source["path"]
            self.assertTrue(path.is_file(), source["path"])
            self.assertEqual(_sha(path), source["sha256"], source["path"])
        self.assertEqual(self.record["paper_files_modified_by_this_synthesis"], [])


if __name__ == "__main__":
    unittest.main()
