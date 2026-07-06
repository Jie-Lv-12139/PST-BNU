import unittest
from pathlib import Path

from pst_decomp.readiness import (
    build_trans_readiness_matrix,
    overall_readiness_verdict,
    read_report_status,
)


ROOT = Path(".")


class TransReadinessTests(unittest.TestCase):
    def test_reads_validation_report_status(self):
        status = read_report_status(ROOT / "results/validation/toy_validation.md")

        self.assertEqual(status, "PASS")

    def test_matrix_marks_toy_decomposition_as_proved(self):
        matrix = build_trans_readiness_matrix(ROOT)

        toy_items = [
            item for item in matrix
            if item.requirement == "Toy recourse cut validity"
        ]

        self.assertEqual(len(toy_items), 1)
        self.assertEqual(toy_items[0].state, "proved")
        self.assertEqual(toy_items[0].evidence_status, "PASS")

    def test_matrix_keeps_blocking_trans_gaps_visible(self):
        matrix = build_trans_readiness_matrix(ROOT)
        blocking = {
            item.requirement
            for item in matrix
            if item.blocking and item.state != "proved"
        }

        self.assertIn("Full near-AC decomposition benchmark", blocking)
        self.assertIn("Baseline, scalability, and ablation benchmark", blocking)
        self.assertIn("Manuscript claim/reference integrity gate", blocking)

    def test_overall_verdict_is_not_ready_until_blocking_gaps_close(self):
        matrix = build_trans_readiness_matrix(ROOT)

        verdict = overall_readiness_verdict(matrix)

        self.assertEqual(verdict, "not_ready_for_trans_submission")


if __name__ == "__main__":
    unittest.main()
