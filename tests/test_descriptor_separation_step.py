import unittest
from pathlib import Path

from pst_decomp.descriptor_separation_step import (
    render_descriptor_separation_step_report,
    run_case54_descriptor_separation_step,
)


class DescriptorSeparationStepTests(unittest.TestCase):
    def test_one_step_reduces_case54_descriptor_lp_residual(self):
        result = run_case54_descriptor_separation_step(Path("data/54_nodes"))

        self.assertEqual(result.status, "IMPROVED")
        self.assertEqual(result.initial_cut_count, 43)
        self.assertEqual(result.added_cut_count, 10)
        self.assertGreater(result.initial.max_residual, result.after_step.max_residual)
        self.assertGreater(result.after_step.max_residual, 1e-3)
        self.assertGreater(result.after_step.violating_vertex_count, 0)

    def test_report_names_callback_rehearsal_limitation(self):
        result = run_case54_descriptor_separation_step(Path("data/54_nodes"))
        text = render_descriptor_separation_step_report(result)

        self.assertIn("descriptor_separation_step", text)
        self.assertIn("not a closed branch-and-cut loop", text)


if __name__ == "__main__":
    unittest.main()
