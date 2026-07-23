import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results/experiments/case30_13tap_baseline_only_strict_luo_"
    "preflight_v1.json"
)
CHECKPOINT = RESULT.with_suffix(".checkpoint.json")
ADJUDICATION = RESULT.with_suffix(".adjudication.json")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30BaselineOnlyStrictLuoPreflightArtifactTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text())
        cls.adjudication = json.loads(ADJUDICATION.read_text())

    def test_raw_artifacts_and_adjudication_are_immutable(self):
        self.assertEqual(
            _sha256(RESULT),
            "57a7a60d9dc7fe1e7f509df92ef26391bedde298537826c6e31c0cce77f96853",
        )
        self.assertEqual(
            _sha256(CHECKPOINT),
            "e734fb272177f3d0564de86a1e3a02593af6d5e0d1b8800bde54b4c3a9329173",
        )
        self.assertEqual(
            _sha256(ADJUDICATION),
            "17e795f0a18af0b80fa44b2d8dd72b4cf2a67a873b52511a1cac60927f9717dc",
        )

    def test_only_bound_and_benefit_gap_gates_fail(self):
        record = self.record
        self.assertEqual(
            record["status"],
            "BASELINE_ONLY_PREFLIGHT_NO_GO",
        )
        gates = record["preflight_gate"]["gates"]
        self.assertEqual(
            sorted(key for key, passed in gates.items() if not passed),
            [
                "benefit_to_gap_ratio_preflight",
                "gap_at_most_preflight_limit",
            ],
        )
        self.assertAlmostEqual(
            record["preflight_gate"]["original_ac_improvement"],
            0.16833522226966685,
        )
        self.assertAlmostEqual(
            record["preflight_gate"]["benefit_to_current_gap_ratio"],
            1.2969346612506751,
        )

    def test_strict_baseline_path_is_clean_but_partial(self):
        result = self.record["m_result"]
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["termination_reason"], "iteration_limit")
        self.assertEqual(result["master_iteration_count"], 20)
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(
            result["integrated_kocuk_luo_status"],
            "PASS",
        )
        self.assertEqual(result["partition_reference_round_count"], 0)
        self.assertEqual(result["partition_reference_failure_count"], 0)
        self.assertEqual(
            result["partition_reference_selection_failure_count"],
            0,
        )
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertGreater(result["relative_gap"], 0.12)
        self.assertEqual(result["best_tap_vector"], [2, 6])
        self.assertFalse(result["active_path_materialized_tap_vectors"])
        self.assertFalse(result["active_path_uses_exhaustive_truth"])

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
        self.assertEqual(selected["tap_vector"], [2, 6])
        self.assertGreater(zero["objective"], selected["objective"])

    def test_holdout_remains_forbidden_and_case_is_not_closed(self):
        adjudication = self.adjudication
        self.assertFalse(adjudication["case_closed"])
        self.assertFalse(adjudication["project_complete"])
        decision = adjudication["adjudication"]
        self.assertFalse(
            decision["baseline_only_formal_holdout_authorized"]
        )
        self.assertFalse(
            decision["unused_14p70_holdout_execution_authorized"]
        )
        self.assertFalse(
            decision["same_factor_retry_or_retuning_authorized"]
        )
        self.assertFalse(decision["physical_case_value_rejected"])


if __name__ == "__main__":
    unittest.main()
