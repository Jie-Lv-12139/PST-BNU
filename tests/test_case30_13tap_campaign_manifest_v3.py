import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results/experiments/case30_13tap_campaign_manifest_v3.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30CampaignManifestV3Tests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(MANIFEST.read_text())

    def test_manifest_and_all_evidence_artifacts_are_immutable(self):
        self.assertEqual(
            _sha256(MANIFEST),
            "fb7232e0fbc9d935fe961a3e47f394eb2bc1b2e960444a543b9b677a97b82a7c",
        )
        self.assertEqual(
            _sha256(ROOT / self.record["supersedes"]["path"]),
            self.record["supersedes"]["sha256"],
        )
        for item in self.record["frozen_evidence_chain"]:
            self.assertEqual(
                _sha256(ROOT / item["artifact"]),
                item["sha256"],
                item["artifact"],
            )

    def test_campaign_and_case_are_explicitly_not_complete(self):
        self.assertEqual(
            self.record["status"],
            "CAMPAIGN_STOPPED_ON_REPRODUCED_REFERENCE_AND_BOUND_BLOCKERS",
        )
        self.assertFalse(self.record["project_or_case_complete"])
        self.assertEqual(
            self.record["publication_claim"],
            "PARTIAL_NO_GO_NOT_CASE_CLOSURE",
        )
        matrix = self.record["final_gate_matrix"]
        self.assertEqual(matrix["case_closure"], "FAIL")
        self.assertEqual(matrix["final_spatial_certificate"], "NOT_RUN")
        self.assertEqual(matrix["formal_original_ac_audits"], "NOT_RUN")
        self.assertEqual(
            matrix["valid_sub_one_percent_formal_interval"],
            "NOT_ESTABLISHED",
        )

    def test_two_blocker_layers_are_precisely_bounded(self):
        blockers = self.record["reproduced_blockers"]
        v7 = blockers["later_round_v7_reference"]
        self.assertEqual(v7["independent_formal_factor_count"], 2)
        self.assertFalse(v7["six_clean_reference_rounds_achieved"])
        self.assertTrue(
            v7["shared_current_master_reference_first_not_solved"]
        )
        self.assertFalse(v7["exact_failure_reason_multisets_identical"])
        self.assertFalse(v7["unboundedness_theorem_claimed"])

        transfer = blockers["cross_arm_lower_bound_transfer"]
        self.assertEqual(transfer["registered_algorithm_arm_count"], 2)
        self.assertGreater(
            transfer["baseline_only_relative_gap"],
            transfer["preflight_gap_gate"],
        )
        self.assertGreater(
            transfer["fractional_only_relative_gap"],
            transfer["preflight_gap_gate"],
        )
        self.assertEqual(transfer["fractional_only_pareto_selector_calls"], 0)
        self.assertEqual(transfer["fractional_only_pareto_rows"], 0)
        self.assertEqual(
            transfer["fractional_only_reanchor_recovery_attempts"],
            1,
        )
        self.assertFalse(blockers["physical_case_rejected"])

    def test_realistic_pst_and_paper_value_gates_are_preserved(self):
        physical = self.record["physical_protocol"]
        gate = self.record["paper_value_gate"]
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["tap_indices"], list(range(-6, 7)))
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertEqual(physical["direct_tap_cost"], 0.0)
        self.assertTrue(gate["near_zero_closure_forbidden"])
        self.assertEqual(gate["minimum_absolute_tap_index"], 4)
        self.assertEqual(gate["minimum_phase_shift_degrees"], 10.0)
        self.assertEqual(gate["minimum_original_ac_improvement"], 0.05)

    def test_unused_holdout_and_all_heavy_followups_are_not_authorized(self):
        firewall = self.record["formal_information_firewall"]
        self.assertFalse(firewall["unused_holdout_execution_authorized"])
        queue = self.record["queue_adjudication"]
        self.assertEqual(
            queue["unused_14p70_formal_holdout"],
            "FORBIDDEN_AFTER_PREFLIGHT_NO_GO",
        )
        self.assertEqual(
            queue["same_case_equal_budget_comparator"],
            "NOT_AUTHORIZED_WITHOUT_FORMAL_PASS",
        )
        self.assertEqual(
            queue["same_factor_repeat"],
            "FORBIDDEN_BY_PREREGISTERED_STOP_RULE",
        )
        self.assertFalse(queue["remaining_registered_high_value_task"])

    def test_under_twelve_hour_exception_uses_only_reproduced_blocker(self):
        stop = self.record["campaign_stop"]
        self.assertTrue(stop["minimum_12_hour_exception_used"])
        self.assertEqual(
            stop["exception_type"],
            "REPRODUCED_AND_DOCUMENTED_TRUE_BLOCKER",
        )
        self.assertTrue(stop["no_open_ended_tuning_or_factor_search"])
        self.assertTrue(stop["no_compute_burn_to_fill_time"])
        self.assertTrue(stop["not_a_completion_claim"])


if __name__ == "__main__":
    unittest.main()
