import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "results/experiments/case30_13tap_selector_trace_v1.json"
CHECKPOINT = (
    ROOT
    / "results/experiments/case30_13tap_selector_trace_v1.checkpoint.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30SelectorTraceArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text())

    def test_artifacts_are_immutable(self):
        self.assertEqual(
            _sha256(RESULT),
            "c1420023281fef64a7773069d29dab075d3c98c7b28ad64dd472d686cf76c2b0",
        )
        self.assertEqual(
            _sha256(CHECKPOINT),
            "93d53881778f5391d153bd605add045e55df2ce372d6296d6db9cb05a34cc14d",
        )

    def test_trace_reproduces_exact_blocker_without_changing_inputs(self):
        self.assertEqual(
            self.record["status"],
            "TRACE_COMPLETE_REPRODUCED_BLOCKER",
        )
        self.assertFalse(self.record["solver_input_altered_by_trace"])
        self.assertTrue(
            self.record["trace_gate"]["expected_failures_match"]
        )
        self.assertTrue(
            self.record["trace_gate"][
                "failed_phase_evidence_complete"
            ]
        )
        self.assertEqual(
            self.record["trace_gate"]["observed_failures"],
            [
                "current_master:scaling_min_linf_not_solved",
                "product_simplex_core:scaling_min_linf_not_solved",
            ],
        )

    def test_failed_shared_scaling_phase_is_not_certified(self):
        failures = [
            selection
            for selection in self.record["selector_trace"]
            if selection["selection"]["failure_reason"]
            == "scaling_min_linf_not_solved"
        ]

        self.assertEqual(len(failures), 2)
        first_phase = failures[0]["phases"][0]
        for selection in failures:
            phase = selection["phases"][0]
            self.assertEqual(phase["phase_name"], "scaling_min_linf")
            self.assertEqual(phase["result"]["raw_status"], "NumericalError")
            self.assertFalse(
                phase["result"]["certified_by_repository_rule"]
            )
            self.assertEqual(
                phase["program"]["matrix_shape"],
                first_phase["program"]["matrix_shape"],
            )
            self.assertAlmostEqual(
                phase["result"]["objective_gap"],
                5.7472323346630105e-5,
            )
            self.assertLess(
                abs(phase["result"]["primal_residual"]),
                3e-13,
            )
            self.assertLess(
                abs(phase["result"]["dual_residual"]),
                3e-13,
            )
            self.assertGreater(
                phase["result"]["vector"]["max_abs"],
                4e8,
            )
            self.assertLess(
                phase["program"]["matrix_data"]["min_nonzero_abs"],
                2e-21,
            )

    def test_trace_is_not_a_case_or_algorithm_pass(self):
        result = self.record["result"]
        self.assertFalse(self.record["algorithm_pass_claimed"])
        self.assertFalse(self.record["formal_rerun_authorized_by_trace"])
        self.assertEqual(result["status"], "PARTIAL")
        self.assertEqual(result["strict_luo_status"], "PASS")
        self.assertEqual(result["integrated_kocuk_luo_status"], "PASS")
        self.assertEqual(result["missing_dual_leaf_count"], 0)
        self.assertEqual(result["missing_dual_row_count"], 0)
        self.assertGreater(result["relative_gap"], 0.18)
        self.assertEqual(result["best_tap_vector"], [5, -6])


if __name__ == "__main__":
    unittest.main()
