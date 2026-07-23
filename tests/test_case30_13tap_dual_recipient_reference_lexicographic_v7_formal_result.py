import csv
import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results/experiments/"
    "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_v1."
    "no_go_manifest.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30DualRecipientReferenceLexicographicV7FormalResultTests(
    unittest.TestCase
):
    def setUp(self):
        self.manifest = json.loads(MANIFEST.read_text())

    def test_raw_artifacts_are_immutable(self):
        for item in self.manifest["raw_artifacts"]:
            self.assertEqual(
                _sha256(ROOT / item["path"]),
                item["sha256"],
                item["path"],
            )

    def test_result_is_partial_no_go_not_closure(self):
        raw = json.loads(
            (
                ROOT
                / "results/experiments/"
                "case30_13tap_dual_recipient_reference_lexicographic_"
                "v7_formal_v1.json"
            ).read_text()
        )
        evidence = self.manifest["terminal_evidence"]

        self.assertEqual(
            raw["status"],
            "DUAL_RECIPIENT_FORMAL_INTERRUPTED_PARTIAL_NO_GO",
        )
        self.assertFalse(raw["case_closed"])
        self.assertFalse(raw["project_complete"])
        self.assertIsNone(raw["m_result"])
        self.assertGreater(evidence["relative_gap"], 0.01)
        self.assertEqual(
            evidence["final_spatial_certificate"],
            "NOT_STARTED",
        )
        self.assertEqual(
            evidence["post_m_original_ac_audits"],
            "NOT_RUN",
        )

    def test_registered_reference_defect_is_preserved(self):
        evidence = self.manifest["terminal_evidence"]
        adjudication = self.manifest["adjudication"]

        self.assertEqual(
            evidence["partition_reference_failure_count"],
            2,
        )
        self.assertEqual(
            evidence["partition_reference_selection_failure_count"],
            3,
        )
        self.assertIn(
            "current_master:reference_first_not_solved",
            evidence["partition_reference_selection_failure_reasons"],
        )
        self.assertEqual(
            evidence["partition_reference_selection_failure_reasons"].count(
                "product_simplex_core:dual_cone_residual"
            ),
            2,
        )
        self.assertEqual(
            evidence["partition_reference_selection_fallback_count"],
            0,
        )
        self.assertEqual(
            evidence[
                "partition_reference_selection_recovery_failure_count"
            ],
            0,
        )
        self.assertEqual(evidence["missing_dual_leaf_count"], 0)
        self.assertEqual(evidence["missing_dual_row_count"], 0)
        self.assertTrue(
            adjudication["irreversible_registered_stop_condition_met"]
        )
        self.assertEqual(adjudication["sigint_count"], 1)

    def test_nonenumerative_access_is_performance_only(self):
        evidence = self.manifest["terminal_evidence"]
        self.assertEqual(evidence["combined_distinct_tap_count"], 8)
        self.assertEqual(evidence["analytical_domain_size"], 169)
        self.assertLess(evidence["combined_access_fraction"], 0.5)
        self.assertTrue(
            self.manifest["adjudication"][
                "far_incumbent_is_diagnostic_only"
            ]
        )

    def test_monitor_trajectory_discloses_partial_scope(self):
        trajectory = next(
            item
            for item in self.manifest["raw_artifacts"]
            if item["path"].endswith(".trajectory.csv")
        )
        with (ROOT / trajectory["path"]).open(newline="") as handle:
            rows = tuple(csv.DictReader(handle))

        self.assertGreaterEqual(len(rows), 4)
        self.assertTrue(
            all(
                row["snapshot_scope"]
                == (
                    "READ_ONLY_MONITOR_OBSERVATION_NOT_COMPLETE_"
                    "SOLVER_TRAJECTORY"
                )
                for row in rows
            )
        )
        self.assertEqual(rows[-1]["reference_failure_count"], "2")
        self.assertEqual(rows[-1]["selection_failure_count"], "3")

    def test_cross_factor_claim_distinguishes_family_and_exact_reason(self):
        blocker = self.manifest["cross_factor_blocker"]
        next_action = self.manifest["next_action"]
        predecessor = ROOT / blocker["predecessor_no_go_manifest_path"]

        self.assertEqual(
            _sha256(predecessor),
            blocker["predecessor_no_go_manifest_sha256"],
        )
        self.assertTrue(blocker["blocker_family_reproduced_cross_factor"])
        self.assertTrue(
            blocker["shared_current_master_reference_first_not_solved"]
        )
        self.assertFalse(blocker["exact_reason_multisets_identical"])
        self.assertFalse(blocker["exact_numerical_failure_reproduced"])
        self.assertFalse(next_action["rerun_or_tune_same_factor"])
        self.assertFalse(next_action["same_case_comparator_authorized"])
        self.assertFalse(
            next_action["remaining_registered_high_value_formal_backup"]
        )


if __name__ == "__main__":
    unittest.main()
