import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results/experiments/case30_13tap_dual_recipient_v7_"
    "later_round_trace_v1.json"
)
CHECKPOINT = RESULT.with_suffix(".checkpoint.json")
ADJUDICATION = RESULT.with_suffix(".adjudication.json")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30DualRecipientV7LaterRoundTraceArtifactTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RESULT.read_text())
        cls.adjudication = json.loads(ADJUDICATION.read_text())

    def test_raw_artifacts_and_adjudication_are_immutable(self):
        self.assertEqual(
            _sha256(RESULT),
            "5d3863177338ad55f80995ba9c8b9bf2818fa1b7195a9f6e0bdacb8e4178f9bd",
        )
        self.assertEqual(
            _sha256(CHECKPOINT),
            "a93201da06e5da7da35a2791174d339845c77a11af55de01ef846c120bb08471",
        )
        self.assertEqual(
            _sha256(ADJUDICATION),
            "379735b325088a019219f24294b446650c13457f9374ea52124b949253d40990",
        )

    def test_registered_later_round_blocker_is_reproduced(self):
        record = self.record
        self.assertEqual(
            record["status"],
            "TRACE_COMPLETE_REQUIRED_LATER_ROUND_FAILURES_REPRODUCED",
        )
        self.assertFalse(record["solver_input_altered_by_trace"])
        self.assertTrue(
            record["trace_gate"]["failed_phase_evidence_complete"]
        )
        self.assertEqual(
            record["trace_gate"]["observed_failure_counts"],
            {
                "current_master:reference_first_not_solved": 1,
                "product_simplex_core:dual_cone_residual": 2,
            },
        )
        self.assertEqual(
            record["result"]["partition_reference_round_count"],
            4,
        )
        self.assertEqual(record["result"]["missing_dual_leaf_count"], 0)
        self.assertEqual(record["result"]["missing_dual_row_count"], 0)

    def test_current_master_primary_is_uncertified_dual_infeasible(self):
        failures = [
            item
            for item in self.record["selector_trace"]
            if item["selection"]["failure_reason"]
            == "reference_first_not_solved"
        ]
        self.assertEqual(len(failures), 1)
        phase = failures[0]["phases"][0]
        self.assertEqual(
            phase["phase_name"],
            "reference_primary_without_epigraph",
        )
        self.assertEqual(phase["result"]["raw_status"], "DualInfeasible")
        self.assertFalse(
            phase["result"]["certified_by_repository_rule"]
        )
        self.assertGreater(
            phase["result"]["vector"]["max_abs"],
            3e8,
        )
        self.assertLess(
            phase["program"]["matrix_data"]["min_nonzero_abs"],
            4e-17,
        )

    def test_product_core_solver_solution_fails_unchanged_cone_audit(self):
        failures = [
            item
            for item in self.record["selector_trace"]
            if item["selection"]["failure_reason"] == "dual_cone_residual"
        ]
        self.assertEqual(len(failures), 2)
        for item in failures:
            self.assertTrue(
                item["phases"][0]["result"][
                    "certified_by_repository_rule"
                ]
            )
            self.assertTrue(
                item["phases"][1]["result"][
                    "certified_by_repository_rule"
                ]
            )
            self.assertGreater(
                item["selection"]["cone_residual"],
                1e-7,
            )
            self.assertAlmostEqual(
                item["selection"]["cone_residual"],
                1.252406537255446e-6,
            )
            self.assertLess(
                item["selection"]["stationarity_residual"],
                1e-7,
            )

    def test_adjudication_preserves_claim_boundaries(self):
        record = self.record["result"]
        decision = self.adjudication["decision"]
        self.assertEqual(record["status"], "PARTIAL")
        self.assertEqual(record["strict_luo_status"], "PASS")
        self.assertEqual(
            record["integrated_kocuk_luo_status"],
            "PASS",
        )
        self.assertGreater(record["relative_gap"], 0.16)
        self.assertFalse(self.adjudication["case_closed"])
        self.assertFalse(self.adjudication["project_complete"])
        self.assertFalse(decision["accept_uncertified_row"])
        self.assertFalse(decision["relax_certificate_or_cone_tolerance"])
        self.assertFalse(decision["add_selector_or_fallback"])
        self.assertFalse(
            decision["claim_mathematically_proved_unboundedness"]
        )


if __name__ == "__main__":
    unittest.main()
