from __future__ import annotations

import json
import math
from pathlib import Path
import unittest

from experiments.finalize_case14_jabr_extended_comparison import _tap_equivalence


ROOT = Path(__file__).resolve().parents[1]


class Case14JabrExtendedComparisonArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = cls._read(
            "results/experiments/case14_literature_comparison_v2.json"
        )
        cls.jabr = cls._read(
            "results/experiments/case14_jabr_oa_extended_v1.json"
        )
        cls.miqcp = cls._read(
            "results/experiments/case14_extended_miqcp_v1.json"
        )
        cls.method_m = cls._read(
            "results/experiments/case14_extended_m_v1.json"
        )
        cls.final = cls._read(
            "results/experiments/case14_jabr_extended_comparison_v1.json"
        )

    @staticmethod
    def _read(relative):
        return json.loads((ROOT / relative).read_text(encoding="utf-8"))

    def test_jabr_trace_is_real_and_partial_without_imputed_metrics(self):
        row = self.jabr["result"]
        self.assertEqual(row["status"], "PARTIAL_NO_OA_INCUMBENT")
        self.assertEqual(row["adaptation_status"],
                         "STRUCTURAL_ADAPTATION_NOT_VERBATIM_REPRODUCTION")
        self.assertEqual(row["outer_iterations"], 20)
        self.assertEqual(row["distinct_complete_tap_vectors_visited"], 20)
        self.assertEqual(row["feasible_ac_subproblem_count"], 0)
        self.assertEqual(row["infeasible_ac_subproblem_count"], 20)
        self.assertEqual(row["oa_anchor_count"], 0)
        self.assertIsNone(row["objective"])
        self.assertIsNone(row["oag_percent"])
        taps = [tuple(item["master"]["tap_vector"]) for item in row["trace"]]
        self.assertEqual(len(set(taps)), 20)
        self.assertTrue(all(item["master"]["solver_status"] == "optimal"
                            for item in row["trace"]))
        self.assertTrue(all(item["ac_subproblem"]["status"] == "INFEASIBLE"
                            for item in row["trace"]))
        cycle_residuals = [
            item["master"]["cycle_metrics"][
                "maximum_recovered_atan_cycle_residual_deg"
            ]
            for item in row["trace"]
        ]
        self.assertGreater(min(cycle_residuals), 6.0)
        self.assertGreater(max(cycle_residuals), 20.0)

    def test_extended_miqcp_supersedes_old_economy_claim(self):
        old_m = self.prior["group_a"]["proposed_method"]
        old_q = self.prior["group_b"]["baseline"]
        new_q = self.miqcp["result"]
        old_m_cost = old_m["independent_ac_comparison"][
            "independent_ac_objective"
        ]
        new_q_cost = new_q["independent_ac_comparison"][
            "independent_ac_objective"
        ]
        self.assertEqual(new_q["fresh_independent_ac"]["status"], "OPTIMAL")
        self.assertTrue(math.isclose(old_m_cost, new_q_cost,
                                     rel_tol=1e-10, abs_tol=1e-7))
        self.assertGreater(new_q["lower_bound"], old_q["lower_bound"])
        self.assertLess(new_q["gap_percent"], old_q["gap_percent"])
        self.assertIsNone(new_q["distinct_complete_tap_vectors_visited"])
        self.assertEqual(new_q["tap_visit_metric_status"],
                         "PARTIAL_NOT_EXPOSED_BY_SOLVER")

    def test_extended_method_m_is_fresh_ac_checked_and_certified(self):
        row = self.method_m["result"]
        checks = self.method_m["checks"]
        self.assertTrue(checks["fresh_run"])
        self.assertTrue(checks["factorized_nonenumeration"])
        self.assertTrue(checks["selected_tap_original_ac"])
        self.assertEqual(row["fresh_independent_ac"]["status"], "OPTIMAL")
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(row["branching_certificate_status"], "PASS")

    def test_raw_taps_are_compared_in_cycle_space(self):
        result = _tap_equivalence(
            (0, 2, 5, 9),
            tuple(self.method_m["result"]["tap_vector"]),
            tuple(self.miqcp["result"]["tap_vector"]),
            tuple(range(-6, 7)),
            2.5,
        )
        stored = self.final["tap_cycle_space_equivalence"]
        self.assertEqual(result, stored)
        self.assertEqual(result["cycle_projection_rank"], 3)
        if result["equivalent"]:
            self.assertEqual(result["left_canonical_tap"],
                             result["right_canonical_tap"])

    def test_final_artifact_preserves_partial_boundaries(self):
        self.assertEqual(self.final["completion_classification"], "COMPLETE")
        self.assertEqual(self.final["metric_completeness"], "PARTIAL")
        self.assertTrue(all(self.final["checks"].values()))
        self.assertEqual(
            self.final["superseded_claims"][0]["status"],
            "SUPERSEDED_BY_EXTENDED_BUDGET_RESULT",
        )
        jabr_row = self.final["paper_ready_rows"][2]
        self.assertEqual(jabr_row["status"], "PARTIAL_NO_OA_INCUMBENT")
        self.assertIsNone(jabr_row["independent_original_ac_objective"])
        self.assertIsNone(jabr_row["oag_percent"])


if __name__ == "__main__":
    unittest.main()
