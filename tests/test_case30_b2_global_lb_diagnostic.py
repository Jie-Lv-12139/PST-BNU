import hashlib
import json
import math
import unittest
from pathlib import Path

from experiments.case30_b2_global_lb_gate import (
    classify_b2_threshold,
    parse_gurobi_progress,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments"
    / "case30_13tap_b2_global_lb_diagnostic_preregistration.json"
)
PROTOCOL_HASH = PROTOCOL.with_suffix(".sha256")
RUNNER = (
    ROOT
    / "experiments"
    / "run_case30_13tap_b2_global_lb_diagnostic.py"
)
CONSUMED_RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_b2_global_lb_diagnostic_v1.json"
)
ALLOWED_POST_RESULT_DRIFT = {
    "src/pst_decomp/matpower_direct_disjunction.py",
    "src/pst_decomp/pglib_publication_benchmark.py",
}


class Case30B2GlobalLowerBoundGateTests(unittest.TestCase):
    def test_protocol_hash_inputs_budget_and_firewall(self):
        payload = json.loads(PROTOCOL.read_text())
        recorded = PROTOCOL_HASH.read_text().split()[0]
        actual = hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            "FROZEN_BEFORE_B2_GLOBAL_LB_DIAGNOSTIC",
        )
        factor = payload["consumed_development_factor"]
        self.assertEqual(factor["total_load_share"], 0.1225)
        self.assertEqual(factor["pst_branch_indices"], [0, 5])
        self.assertEqual(factor["tap_values"], list(range(-6, 7)))
        self.assertEqual(factor["degrees_per_tap"], 2.5)
        threshold = payload["decision_threshold"]
        self.assertEqual(
            threshold["target_lower_bound"],
            6397.165880054511,
        )
        self.assertGreater(
            threshold["solver_best_bound_stop"],
            threshold["target_lower_bound"],
        )
        budget = payload["solver_budget"]
        registered = sum((
            budget["pobbt_time_limit_seconds"],
            budget["misocp_time_limit_seconds"],
            budget["ac_recovery_time_limit_seconds"],
            budget["unallocated_runtime_overhead_seconds"],
        ))
        self.assertEqual(
            registered,
            budget["total_decision_budget_seconds"],
        )
        self.assertTrue(budget["pobbt_time_is_included"])
        firewall = payload["information_firewall"]
        self.assertTrue(all(
            value is False
            for key, value in firewall.items()
            if key.startswith("runtime_") and isinstance(value, bool)
        ))
        self.assertFalse(
            payload["post_result_authority"][
                "S_star_conclusion_authorized"
            ]
        )
        self.assertEqual(
            payload["runner"]["sha256"],
            hashlib.sha256(RUNNER.read_bytes()).hexdigest(),
        )
        for item in payload["frozen_inputs"]:
            path = ROOT / item["path"]
            current = hashlib.sha256(path.read_bytes()).hexdigest()
            if current != item["sha256"]:
                self.assertIn(item["path"], ALLOWED_POST_RESULT_DRIFT)
                consumed = json.loads(CONSUMED_RESULT.read_text())
                self.assertEqual(
                    consumed["protocol"]["sha256"],
                    actual,
                )
            else:
                self.assertEqual(item["sha256"], current)

    def test_runner_source_has_no_M_result_or_holdout_dependency(self):
        source = RUNNER.read_text()
        forbidden = (
            "case30_13tap_fractional_only_preflight_v1.json",
            "case30_13tap_fractional_only_preflight_v1.checkpoint.json",
            "case30_13tap_dual_recipient_ac_funnel_preregistration.json",
            "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_v1.json",
        )

        for path in forbidden:
            self.assertNotIn(path, source)
        self.assertIn('methods=("B2",)', source)
        self.assertIn("direct_best_bound_stop", source)
        self.assertNotIn("methods=(\"B1\"", source)

    def test_parser_extracts_progress_and_final_certificate(self):
        text = """
     0     0 10400.1789    0    2          - 10400.1789      -     -    0s
H    0     0                    25127.054377 14959.8073  40.5%     -    0s
*   29     0               2    14999.716183 14999.7155  0.00%  10.8    1s
Optimal solution found (tolerance 1.00e-06)
Best objective 1.499971610152e+04, best bound 1.499971610152e+04, gap 0.0000%
"""
        parsed = parse_gurobi_progress(text)

        self.assertTrue(parsed["final_summary_found"])
        self.assertEqual(
            parsed["termination_marker"],
            "Optimal solution found",
        )
        self.assertAlmostEqual(parsed["incumbent"], 14999.71610152)
        self.assertAlmostEqual(parsed["best_bound"], 14999.71610152)
        self.assertEqual(parsed["gap_percent"], 0.0)
        self.assertEqual(parsed["nodes_explored"], 29)
        self.assertEqual(parsed["nodes_unexplored"], 0)
        self.assertEqual(parsed["solver_seconds"], 1.0)

    def test_parser_retains_bound_when_no_incumbent_exists(self):
        text = """
     0     0 6065.5937    0   12          - 6065.5937      -     -    0s
Optimization achieved user objective limit
Best objective -, best bound 6.300000000000e+03, gap -
"""
        parsed = parse_gurobi_progress(text)

        self.assertIsNone(parsed["incumbent"])
        self.assertEqual(parsed["best_bound"], 6300.0)
        self.assertIsNone(parsed["gap_percent"])
        self.assertEqual(
            parsed["termination_marker"],
            "Optimization achieved user objective limit",
        )

    def test_threshold_classification_uses_auditable_interval(self):
        target = 6397.165880054511
        self.assertEqual(
            classify_b2_threshold(
                lower_bound=target,
                relaxation_incumbent=6800.0,
                target=target,
            ),
            "PASS_B2_GLOBAL_LB_AT_LEAST_TARGET",
        )
        self.assertEqual(
            classify_b2_threshold(
                lower_bound=6200.0,
                relaxation_incumbent=target - 1e-3,
                target=target,
            ),
            "NO_GO_B2_GLOBAL_RELAXATION_BELOW_TARGET",
        )
        self.assertEqual(
            classify_b2_threshold(
                lower_bound=6200.0,
                relaxation_incumbent=6500.0,
                target=target,
            ),
            "PARTIAL_B2_THRESHOLD_INTERVAL_UNRESOLVED",
        )

    def test_nonfinite_threshold_inputs_are_rejected(self):
        for value in (math.inf, math.nan):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "finite"):
                    classify_b2_threshold(
                        lower_bound=value,
                        relaxation_incumbent=None,
                        target=1.0,
                    )


if __name__ == "__main__":
    unittest.main()
