import unittest
from pathlib import Path

from pst_decomp.socp_diagnostics import (
    build_case54_socp_diagnostics,
    lifted_branch_diagnostics,
    render_socp_diagnostics_report,
    summarize_socp_diagnostics,
)


class SOCPDiagnosticsTests(unittest.TestCase):
    def test_lifted_voltage_state_is_soc_tight(self):
        rows = lifted_branch_diagnostics(
            (1, 2),
            (1 + 0j, 0.98 - 0.05j),
            ((1, 2),),
        )
        summary = summarize_socp_diagnostics(rows)

        self.assertEqual(summary.status, "PASS")
        self.assertEqual(summary.branch_count, 1)
        self.assertLessEqual(summary.max_soc_violation, 1e-10)
        self.assertLessEqual(summary.max_angle_residual, 1e-10)

    def test_case54_smoke_solution_has_lifted_soc_certificate(self):
        diagnostics = build_case54_socp_diagnostics(Path("data/54_nodes"))

        self.assertEqual(diagnostics.summary.status, "PASS")
        self.assertGreater(diagnostics.summary.branch_count, 0)
        self.assertLessEqual(diagnostics.summary.max_soc_violation, 1e-8)
        self.assertLessEqual(diagnostics.summary.max_angle_residual, 1e-8)

    def test_report_names_scope_and_non_lower_bound_limitation(self):
        diagnostics = build_case54_socp_diagnostics(Path("data/54_nodes"))
        report = render_socp_diagnostics_report(diagnostics)

        self.assertIn("Status: PASS", report)
        self.assertIn("edge-SOC tightness", report)
        self.assertIn("not a SOCP lower-bound proof", report)


if __name__ == "__main__":
    unittest.main()
