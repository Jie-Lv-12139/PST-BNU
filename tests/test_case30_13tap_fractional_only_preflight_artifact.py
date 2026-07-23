import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results/experiments/case30_13tap_fractional_only_"
    "preflight_v1.json"
)
CHECKPOINT = RESULT.with_suffix(".checkpoint.json")
ADJUDICATION = RESULT.with_suffix(".adjudication.json")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30FractionalOnlyPreflightArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text())
        cls.adjudication = json.loads(ADJUDICATION.read_text())

    def test_raw_artifacts_and_adjudication_are_immutable(self):
        self.assertEqual(
            _sha256(RESULT),
            "6f3076bbf0fda74ba4bf5f6e70722935d541eeda6ebbab0b636d86c21e31bc05",
        )
        self.assertEqual(
            _sha256(CHECKPOINT),
            "453a5e08ff60edefacbafa1c6bb4b970e1e5c745f7bab2284c2155dc80b6b508",
        )
        self.assertEqual(
            _sha256(ADJUDICATION),
            "3dc80e5133636378ba554e5b09b93656da645fc370b502480f86f92b122c4966",
        )

    def test_exact_three_registered_gates_fail(self):
        record = self.record
        self.assertEqual(
            record["status"],
            "FRACTIONAL_ONLY_PREFLIGHT_NO_GO",
        )
        gates = record["preflight_gate"]["gates"]
        self.assertEqual(
            sorted(key for key, passed in gates.items() if not passed),
            [
                "benefit_to_gap_ratio_preflight",
                "gap_at_most_preflight_limit",
                "reanchor_recovery_never_used",
            ],
        )
        self.assertAlmostEqual(
            record["preflight_gate"]["original_ac_improvement"],
            0.19595661134985912,
        )
        self.assertAlmostEqual(
            record["preflight_gate"]["benefit_to_current_gap_ratio"],
            1.9745819967224323,
        )

    def test_fractional_family_isolated_without_pareto_selector(self):
        result = self.record["m_result"]
        self.assertEqual(result["partition_reference_round_count"], 6)
        self.assertEqual(
            result["partition_fractional_reanchor_master_cut_count"],
            27,
        )
        self.assertEqual(result["partition_baseline_master_cut_count"], 6)
        self.assertEqual(result["partition_pareto_master_cut_count"], 0)
        self.assertEqual(
            self.record["preflight_gate"]["selector_call_count"],
            0,
        )
        self.assertEqual(result["partition_reference_failure_count"], 0)
        self.assertEqual(
            result["partition_reference_selection_failure_count"],
            0,
        )
        self.assertEqual(
            result["partition_reference_selection_fallback_count"],
            0,
        )

    def test_solver_recovery_and_bound_gate_prevent_go(self):
        result = self.record["m_result"]
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["termination_reason"], "iteration_limit")
        self.assertEqual(result["master_iteration_count"], 20)
        self.assertEqual(
            result["partition_reanchor_solver_recovery_attempt_count"],
            1,
        )
        self.assertEqual(
            result["partition_reanchor_solver_recovered_cut_count"],
            1,
        )
        self.assertEqual(
            result["partition_reanchor_solver_recovery_failure_count"],
            0,
        )
        self.assertGreater(result["relative_gap"], 0.09)
        self.assertLess(result["relative_gap"], 0.10)
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)

    def test_original_ac_audits_pass_with_material_far_tap_benefit(self):
        zero = self.record["zero_tap_original_ac"]
        selected = self.record["selected_tap_original_ac"]
        for row in (zero, selected):
            self.assertEqual(row["physical_status"], "PASS")
            self.assertLessEqual(row["relative_gap"], 0.01)
            self.assertLessEqual(
                row["max_power_balance_residual_mva"],
                1e-6,
            )
            self.assertLessEqual(row["max_limit_violation"], 1e-6)
        self.assertEqual(selected["tap_vector"], [4, 2])
        self.assertGreater(zero["objective"], selected["objective"])
        self.assertFalse(
            self.record["m_result"][
                "active_path_materialized_tap_vectors"
            ]
        )
        self.assertFalse(
            self.record["m_result"]["active_path_uses_exhaustive_truth"]
        )

    def test_holdout_remains_forbidden_and_case_is_not_closed(self):
        adjudication = self.adjudication
        self.assertFalse(adjudication["case_closed"])
        self.assertFalse(adjudication["project_complete"])
        decision = adjudication["adjudication"]
        self.assertFalse(
            decision["fractional_only_formal_holdout_authorized"]
        )
        self.assertFalse(
            decision["unused_14p70_holdout_execution_authorized"]
        )
        self.assertFalse(
            decision["same_factor_retry_or_retuning_authorized"]
        )
        self.assertFalse(decision["pareto_selector_repair_authorized"])
        self.assertFalse(decision["physical_case_value_rejected"])


if __name__ == "__main__":
    unittest.main()
