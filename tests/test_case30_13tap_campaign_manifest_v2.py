import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results/experiments/case30_13tap_campaign_manifest_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30CampaignManifestV2Tests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(MANIFEST.read_text())

    def test_all_decision_artifacts_are_immutable(self):
        for item in self.record["decision_queue"]:
            self.assertEqual(
                _sha256(ROOT / item["artifact"]),
                item["sha256"],
                item["artifact"],
            )

    def test_campaign_and_case_are_explicitly_not_complete(self):
        self.assertEqual(
            self.record["status"],
            "CAMPAIGN_STOPPED_ON_CROSS_FACTOR_V7_REFERENCE_BLOCKER",
        )
        self.assertFalse(self.record["project_or_case_complete"])
        self.assertEqual(
            self.record["publication_claim"],
            "PARTIAL_NO_GO_NOT_CASE_CLOSURE",
        )
        self.assertEqual(
            self.record["formal_gate_matrix"]["case_closure"],
            "FAIL",
        )
        self.assertEqual(
            self.record["formal_gate_matrix"][
                "final_spatial_certificate"
            ],
            "NOT_STARTED",
        )
        self.assertEqual(
            self.record["formal_gate_matrix"][
                "original_ac_improvement_gate"
            ],
            "NOT_RUN",
        )

    def test_cross_factor_blocker_claim_is_precisely_bounded(self):
        blocker = self.record["cross_factor_blocker"]
        self.assertEqual(blocker["independent_formal_factor_count"], 2)
        self.assertTrue(
            blocker["shared_current_master_reference_first_not_solved"]
        )
        self.assertFalse(
            blocker["exact_failure_reason_multisets_identical"]
        )
        self.assertFalse(
            blocker["same_pre_v7_scaling_min_linf_blocker"]
        )

    def test_under_twelve_hour_exception_has_no_remaining_task(self):
        stop = self.record["campaign_stop"]
        self.assertTrue(stop["minimum_12_hour_exception_used"])
        self.assertFalse(stop["remaining_registered_high_value_task"])
        self.assertTrue(stop["no_open_ended_tuning_or_factor_search"])
        self.assertTrue(stop["not_a_completion_claim"])
        self.assertEqual(
            self.record["unrun_rows"][
                "same_case_equal_budget_comparator"
            ],
            "NOT_AUTHORIZED_AFTER_FORMAL_NO_GO",
        )

    def test_physical_value_gate_keeps_realistic_thirteen_positions(self):
        physical = self.record["physical_protocol"]
        gate = self.record["paper_value_gate"]
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertEqual(physical["direct_tap_cost"], 0.0)
        self.assertTrue(gate["near_zero_closure_forbidden"])
        self.assertEqual(gate["minimum_absolute_tap_index"], 4)
        self.assertEqual(gate["minimum_phase_shift_degrees"], 10.0)
        self.assertEqual(gate["minimum_original_ac_improvement"], 0.05)
        self.assertEqual(gate["maximum_certified_relative_gap"], 0.01)
        self.assertEqual(gate["minimum_benefit_to_gap_ratio"], 5.0)


if __name__ == "__main__":
    unittest.main()
