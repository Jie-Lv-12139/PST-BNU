import json
import unittest
from pathlib import Path


ABLATION_PATH = Path(
    "results/experiments/pglib_case5_pst2_partition_transfer_ablation.json"
)
MATRIX_PATH = Path(
    "results/experiments/pglib_case5_pst2_matched_cut_transfer_matrix.json"
)


class PGLibPartitionTransferArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ablation = json.loads(ABLATION_PATH.read_text(encoding="utf-8"))
        cls.matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    def test_minimal_ablation_is_complete_but_not_scale_claimed(self):
        raw = self.ablation
        rows = {row["mode"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(
            raw["publication_scale_status"],
            "PARTIAL_NOT_RUN_4X3_OR_3X5_GATE",
        )
        self.assertEqual(raw["hybrid_status"], "NOT_RUN_THEORY_PURITY")
        self.assertEqual(raw["family_isolation_status"], "PASS")
        self.assertTrue(raw["all_modes_match_truth"])
        self.assertTrue(raw["all_modes_strict_luo_pass"])
        self.assertTrue(raw["all_modes_integrated_kocuk_luo_pass"])
        self.assertEqual(tuple(rows), (
            "baseline",
            "pareto",
            "fractional",
            "full",
        ))
        self.assertEqual(rows["baseline"]["scenario_oracle_call_count"], 9)
        self.assertEqual(rows["baseline"]["combined_pure_tap_count"], 9)
        self.assertEqual(rows["pareto"]["scenario_oracle_call_count"], 2)
        self.assertEqual(rows["pareto"]["combined_pure_tap_count"], 7)
        for mode in ("fractional", "full"):
            with self.subTest(mode=mode):
                self.assertEqual(rows[mode]["scenario_oracle_call_count"], 2)
                self.assertEqual(rows[mode]["combined_pure_tap_count"], 2)
                self.assertAlmostEqual(
                    rows[mode]["combined_pure_tap_fraction"],
                    2.0 / 9.0,
                )
                self.assertEqual(rows[mode]["best_tap_vector"], [-1, 1])
                self.assertFalse(
                    rows[mode]["active_path_materialized_tap_vectors"]
                )
                self.assertFalse(rows[mode]["active_path_uses_exhaustive_truth"])
        self.assertEqual(rows["baseline"]["partition_baseline_cut_count"], 0)
        self.assertEqual(rows["pareto"]["partition_pareto_cut_count"], 12)
        self.assertEqual(rows["fractional"]["partition_fractional_cut_count"], 7)
        self.assertEqual(rows["full"]["partition_pareto_cut_count"], 2)
        self.assertEqual(rows["full"]["partition_fractional_cut_count"], 7)

    def test_matched_matrix_proves_native_dual_and_fractional_strength(self):
        raw = self.matrix
        unvisited = [
            entry for entry in raw["entries"]
            if not entry["touched_by_full_method"]
        ]

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(raw["unvisited_strength_status"], "PASS")
        self.assertEqual(
            raw["pareto_contribution_status"],
            "PASS",
        )
        self.assertEqual(raw["hybrid_status"], "NOT_RUN_THEORY_PURITY")
        self.assertEqual(
            raw["reference_family"],
            "NATIVE_SOCP_DUAL_FEASIBLE_CORE",
        )
        self.assertEqual(raw["partition_baseline_cut_count"], 1)
        self.assertEqual(raw["pareto_cut_count"], 1)
        self.assertEqual(raw["fractional_cut_count"], 7)
        self.assertEqual(raw["unvisited_target_count"], 7)
        self.assertGreaterEqual(raw["pareto_positive_unvisited_count"], 1)
        self.assertEqual(raw["fractional_positive_unvisited_count"], 7)
        self.assertEqual(raw["full_positive_unvisited_count"], 7)
        self.assertEqual(raw["max_truth_violation"], 0.0)
        self.assertEqual(len(unvisited), 7)
        self.assertTrue(any(entry["pareto_lift"] > 0.0 for entry in unvisited))
        self.assertTrue(all(
            entry["fractional_lift"] > 0.0
            and entry["full_lift"] > 0.0
            and entry["max_truth_violation"] == 0.0
            for entry in unvisited
        ))
        self.assertFalse(raw["active_path_materialized_tap_vectors"])
        self.assertFalse(raw["active_path_uses_exhaustive_truth"])
        self.assertEqual(raw["algorithm_status"], "PASS")
        self.assertEqual(raw["strict_luo_status"], "PASS")
        self.assertEqual(raw["integrated_kocuk_luo_status"], "PASS")
        self.assertTrue(raw["matches_independent_truth"])
        self.assertEqual(raw["best_tap_vector"], [-1, 1])
        self.assertEqual(raw["truth_best_tap_vector"], [-1, 1])
        self.assertEqual(raw["full_oracle_distinct_tap_count"], 2)
        self.assertAlmostEqual(raw["full_oracle_fraction"], 2.0 / 9.0)
        self.assertEqual(raw["partition_reference_failure_count"], 0)
        self.assertEqual(
            raw["partition_reference_selection_failure_count"], 0
        )
        self.assertEqual(
            raw["partition_reference_selection_fallback_count"], 0
        )

    def test_artifacts_share_the_same_case_and_zero_cost_physics(self):
        self.assertEqual(self.ablation["case"], self.matrix["case"])
        self.assertEqual(
            self.ablation["source_sha256"],
            self.matrix["source_sha256"],
        )
        self.assertEqual(
            self.ablation["pst_branch_indices"],
            self.matrix["pst_branch_indices"],
        )
        self.assertEqual(self.ablation["tap_domains"], self.matrix["tap_domains"])
        self.assertEqual(self.ablation["tap_cost"], 0.0)
        self.assertEqual(self.matrix["tap_cost"], 0.0)


if __name__ == "__main__":
    unittest.main()
