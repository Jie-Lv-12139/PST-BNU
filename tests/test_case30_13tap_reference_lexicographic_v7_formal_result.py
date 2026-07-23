import csv
import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_v1.no_go_manifest.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30ReferenceLexicographicV7FormalResultTests(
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
                "case30_13tap_reference_lexicographic_v7_formal_v1.json"
            ).read_text()
        )
        evidence = self.manifest["terminal_evidence"]

        self.assertEqual(
            raw["status"],
            "FORMAL_INTERRUPTED_PARTIAL_NO_GO",
        )
        self.assertFalse(raw["case_closed"])
        self.assertFalse(raw["project_complete"])
        self.assertIsNone(raw["m_result"])
        self.assertEqual(
            evidence["final_spatial_certificate"],
            "NOT_STARTED",
        )
        self.assertEqual(
            evidence["post_m_original_ac_audits"],
            "NOT_RUN",
        )
        self.assertGreater(evidence["relative_gap"], 0.01)

    def test_registered_irreversible_reference_defect_is_preserved(self):
        evidence = self.manifest["terminal_evidence"]
        adjudication = self.manifest["adjudication"]

        self.assertEqual(
            evidence["partition_reference_failure_count"],
            1,
        )
        self.assertEqual(
            evidence["partition_reference_failure_reasons"],
            ["baseline_cglp_failure"],
        )
        self.assertEqual(
            evidence["partition_reference_selection_failure_count"],
            6,
        )
        self.assertTrue(
            all(
                reason.startswith("current_master:")
                for reason in evidence[
                    "partition_reference_selection_failure_reasons"
                ]
            )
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
        self.assertEqual(evidence["combined_distinct_tap_count"], 10)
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

        self.assertGreaterEqual(len(rows), 5)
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
        self.assertEqual(rows[-1]["reference_failure_count"], "1")
        self.assertEqual(rows[-1]["selection_failure_count"], "6")

    def test_single_v7_observation_does_not_claim_reproduction(self):
        identity = self.manifest["blocker_identity"]
        next_action = self.manifest["next_action"]

        self.assertFalse(
            identity["same_as_pre_v7_scaling_min_linf_blocker"]
        )
        self.assertFalse(identity["reproduced_under_v7"])
        self.assertTrue(
            identity[
                "no_under_12_hour_campaign_exception_claimed_from_this_single_observation"
            ]
        )
        self.assertFalse(next_action["rerun_or_tune_same_v7_formal_case"])
        self.assertFalse(next_action["same_case_comparator_authorized"])
        self.assertTrue(next_action["campaign_continues"])


if __name__ == "__main__":
    unittest.main()
