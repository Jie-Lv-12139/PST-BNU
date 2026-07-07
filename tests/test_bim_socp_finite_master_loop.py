import unittest
from pathlib import Path

from pst_decomp.bim_socp_finite_master_loop import (
    render_bim_socp_finite_master_loop_report,
    run_case54_bim_socp_finite_master_loop,
)


class BIMSOCFiniteMasterLoopTests(unittest.TestCase):
    def test_lower_bound_ordered_loop_matches_exhaustive_surrogate_optimum(self):
        result = run_case54_bim_socp_finite_master_loop(
            Path("data/54_nodes"),
            site_limit=2,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.candidate_count, 16)
        self.assertEqual(result.best_site, (51, 1))
        self.assertEqual(result.best_size_name, "small-angle")
        self.assertEqual(result.best_tap, 0)
        self.assertLessEqual(result.optimality_gap, 1e-9)
        self.assertGreater(result.initial_master_gap, 0.0)
        self.assertEqual(result.evaluated_count + result.pruned_count, 16)
        self.assertEqual(
            result.trace[-1].incumbent_objective,
            result.exhaustive_objective,
        )

    def test_report_names_scope_and_limitation(self):
        result = run_case54_bim_socp_finite_master_loop(
            Path("data/54_nodes"),
            site_limit=2,
        )
        text = render_bim_socp_finite_master_loop_report(result)

        self.assertIn("case54_bim_socp_lower_bound_master_loop", text)
        self.assertIn("valid but weak lower-bound loop", text)


if __name__ == "__main__":
    unittest.main()
