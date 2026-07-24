import hashlib
import json
import math
import unittest
from pathlib import Path

from experiments.case30_b2_numeric_robustness_gate import (
    classify_numeric_robustness,
    parse_numeric_robustness,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments"
    / "case30_13tap_b2_numeric_robustness_preregistration.json"
)
PROTOCOL_HASH = PROTOCOL.with_suffix(".sha256")
RUNNER = (
    ROOT
    / "experiments"
    / "run_case30_13tap_b2_numeric_robustness.py"
)


class Case30B2NumericRobustnessTests(unittest.TestCase):
    def test_protocol_hash_inputs_budget_and_one_shot_gate(self):
        payload = json.loads(PROTOCOL.read_text())
        recorded = PROTOCOL_HASH.read_text().split()[0]
        actual = hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            "FROZEN_BEFORE_B2_NUMERICAL_ROBUSTNESS_REPEAT",
        )
        self.assertEqual(
            payload["decision_threshold"]["target_lower_bound"],
            6397.165880054511,
        )
        numerical = payload["numerical_certificate_gate"]
        self.assertEqual(numerical["numeric_focus"], 3)
        self.assertEqual(
            numerical[
                "maximum_logged_incumbent_constraint_violation"
            ],
            1e-6,
        )
        self.assertEqual(
            numerical["expected_model_fingerprint"],
            "0x8551307b",
        )
        self.assertFalse(
            payload["post_result_authority"][
                "another_solver_parameter_arm_authorized"
            ]
        )
        budget = payload["solver_budget"]
        self.assertEqual(
            sum((
                budget["pobbt_time_limit_seconds"],
                budget["misocp_time_limit_seconds"],
                budget["ac_recovery_time_limit_seconds"],
                budget["unallocated_runtime_overhead_seconds"],
            )),
            budget["total_decision_budget_seconds"],
        )
        self.assertEqual(
            payload["runner"]["sha256"],
            hashlib.sha256(RUNNER.read_bytes()).hexdigest(),
        )
        for item in payload["frozen_inputs"]:
            path = ROOT / item["path"]
            self.assertEqual(
                item["sha256"],
                hashlib.sha256(path.read_bytes()).hexdigest(),
            )

    def test_runner_has_numeric_focus_and_no_prior_result_dependency(self):
        source = RUNNER.read_text()
        forbidden = (
            "case30_13tap_b2_global_lb_diagnostic_v1.json",
            "case30_13tap_b2_global_lb_diagnostic_v1.gurobi.log",
            "case30_13tap_fractional_only_preflight_v1.json",
            "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_v1.json",
        )

        for path in forbidden:
            self.assertNotIn(path, source)
        self.assertIn("direct_numeric_focus=3", source)
        self.assertIn('methods=("B2",)', source)
        self.assertNotIn("methods=(\"B1\"", source)

    def test_parser_extracts_numeric_evidence(self):
        text = """
NumericFocus  3
Model fingerprint: 0x8551307b
Warning: Model contains large matrix coefficient range
Optimization achieved user objective limit
Warning: max constraint violation (6.7893e-05) exceeds tolerance
Best objective 6.624412570414e+03, best bound 6.431118356810e+03, gap 2.9179%
"""
        parsed = parse_numeric_robustness(text)

        self.assertEqual(parsed["numeric_focus"], 3)
        self.assertEqual(parsed["model_fingerprint"], "0x8551307b")
        self.assertTrue(
            parsed["large_matrix_coefficient_range_warning"]
        )
        self.assertEqual(
            parsed["maximum_logged_constraint_violation"],
            6.7893e-5,
        )
        self.assertEqual(parsed["fatal_numerical_markers"], [])
        self.assertTrue(parsed["final_summary_found"])
        self.assertAlmostEqual(parsed["best_bound"], 6431.11835681)

    def test_parser_extracts_fatal_markers_case_insensitively(self):
        parsed = parse_numeric_robustness(
            "NUMERICAL TROUBLE ENCOUNTERED\n"
            "unscaled primal violation = 3.0\n"
        )

        self.assertEqual(
            parsed["fatal_numerical_markers"],
            [
                "Numerical trouble encountered",
                "unscaled primal violation",
            ],
        )

    def test_numeric_classification_pass_no_go_and_partial(self):
        common = {
            "target": 6397.165880054511,
            "final_summary_found": True,
            "fatal_numerical_markers": [],
            "maximum_allowed_constraint_violation": 1e-6,
        }
        self.assertEqual(
            classify_numeric_robustness(
                lower_bound=6431.0,
                relaxation_incumbent=6624.0,
                maximum_logged_constraint_violation=None,
                **common,
            ),
            "PASS_B2_NUMERICAL_ROBUSTNESS_AT_LEAST_TARGET",
        )
        self.assertEqual(
            classify_numeric_robustness(
                lower_bound=6200.0,
                relaxation_incumbent=6300.0,
                maximum_logged_constraint_violation=1e-8,
                **common,
            ),
            "NO_GO_B2_NUMERIC_REPEAT_RELAXATION_BELOW_TARGET",
        )
        self.assertEqual(
            classify_numeric_robustness(
                lower_bound=6431.0,
                relaxation_incumbent=6624.0,
                maximum_logged_constraint_violation=2e-6,
                **common,
            ),
            "PARTIAL_B2_NUMERICAL_ROBUSTNESS_NOT_CERTIFIED",
        )
        self.assertEqual(
            classify_numeric_robustness(
                lower_bound=6431.0,
                relaxation_incumbent=6624.0,
                maximum_logged_constraint_violation=None,
                **{
                    **common,
                    "fatal_numerical_markers": ["Numeric error"],
                },
            ),
            "PARTIAL_B2_NUMERICAL_ROBUSTNESS_NOT_CERTIFIED",
        )

    def test_invalid_numerical_gate_fails_fast(self):
        for value in (-1.0, math.inf, math.nan, True):
            with self.subTest(value=value):
                with self.assertRaisesRegex(
                    ValueError,
                    "nonnegative and finite",
                ):
                    classify_numeric_robustness(
                        lower_bound=1.0,
                        relaxation_incumbent=2.0,
                        target=1.0,
                        final_summary_found=True,
                        fatal_numerical_markers=[],
                        maximum_logged_constraint_violation=None,
                        maximum_allowed_constraint_violation=value,
                    )


if __name__ == "__main__":
    unittest.main()
