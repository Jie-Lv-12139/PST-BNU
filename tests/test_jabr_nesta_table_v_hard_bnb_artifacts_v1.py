import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/experiments"
CAMPAIGN = RESULTS / "jabr_nesta_table_v_hard_bnb_campaign_v1.json"
PAPER_TABLE = RESULTS / "jabr_nesta_table_v_hard_bnb_paper_table_v1.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JabrTableVHardBNBArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.campaign = json.loads(CAMPAIGN.read_text(encoding="utf-8"))
        cls.paper = json.loads(PAPER_TABLE.read_text(encoding="utf-8"))

    def test_ten_hour_campaign_uses_complete_groups_and_valid_hashes(self):
        self.assertEqual(
            self.campaign["status"], "PASS_TEN_HOUR_EVIDENCE_CAMPAIGN"
        )
        self.assertGreaterEqual(
            self.campaign["total_evidenced_experiment_wall_seconds"], 36000
        )
        self.assertEqual(len(self.campaign["completed_groups"]), 8)
        for group in self.campaign["completed_groups"]:
            path = ROOT / group["path"]
            self.assertEqual(_sha256(path), group["sha256"])
            self.assertEqual(
                sorted(row["core_budget"] for row in group["summary_rows"]),
                [1, 4, 8],
            )
            self.assertTrue(all(group["checks"].values()))

    def test_paper_table_retains_case29_partial_and_all_bound_leads(self):
        self.assertEqual(
            self.paper["status"], "PASS_PAPER_FACING_CERTIFICATE_TABLE"
        )
        self.assertEqual(len(self.paper["rows"]), 6)
        self.assertEqual(
            self.paper["aggregate"]["method_m_higher_valid_bound_case_count"], 6
        )
        case29 = next(
            row for row in self.paper["rows"]
            if row["case_key"] == "nesta_case29_edin"
        )
        self.assertIsNone(case29["method_m"]["own_ac_certified_gap"])
        self.assertEqual(
            self.paper["aggregate"]["case29_method_m_complete_chain"], "PARTIAL"
        )

    def test_paper_table_verifies_every_indexed_source_hash(self):
        self.assertTrue(self.paper["checks"]["all_indexed_source_hashes_verified"])
        self.assertEqual(len(self.paper["sources"]["short_case_outputs"]), 13)
        self.assertEqual(len(self.paper["sources"]["long_group_outputs"]), 8)
        self.assertGreaterEqual(len(self.paper["sources"]["frozen_inputs"]), 10)
        self.assertGreaterEqual(len(self.paper["sources"]["solver_source_files"]), 6)
        for collection in (
            "short_case_outputs",
            "long_group_outputs",
            "solver_source_files",
        ):
            for source in self.paper["sources"][collection]:
                self.assertEqual(_sha256(ROOT / source["path"]), source["sha256"])
        for source in self.paper["sources"]["frozen_inputs"]:
            self.assertEqual(
                _sha256(ROOT / source["path"]), source["verified_sha256"]
            )

    def test_long_method_m_diagnostics_retain_success_and_failure(self):
        case24 = next(
            row for row in self.paper["rows"]
            if row["case_key"] == "nesta_case24_ieee_rts"
        )["long_method_m_diagnostic"]
        self.assertEqual(case24["status"], "PASS_COMPLETE_CHAIN_DIAGNOSTIC")
        self.assertEqual(case24["best_paired_core"], 4)
        self.assertLess(case24["best_paired_certified_gap_to_independent_ac"], 1e-5)

        case29 = next(
            row for row in self.paper["rows"]
            if row["case_key"] == "nesta_case29_edin"
        )["long_method_m_diagnostic"]
        self.assertEqual(
            case29["status"], "PARTIAL_NO_PAIRED_VALID_BOUND_AND_AC"
        )
        self.assertIsNone(case29["best_paired_core"])
        violation = case29["numerical_violation_rows"][0]
        self.assertEqual(violation["core_budget"], 4)
        self.assertGreater(
            violation["state_vs_independent_original_ac"][
                "branch_active_flow_max_abs_error_mw"
            ],
            700.0,
        )

    def test_all_long_exact_incumbents_are_independently_ac_physical(self):
        for row in self.paper["rows"]:
            for candidate in row["exact_miqcp"]["candidate_rows"]:
                self.assertTrue(candidate["independent_original_ac_physical"])
                self.assertLessEqual(
                    candidate["independent_original_ac_balance_residual_mva"],
                    1e-7,
                )
                self.assertLessEqual(
                    candidate["independent_original_ac_max_limit_violation"],
                    1e-7,
                )

    def test_common_upper_bound_is_posthoc_and_below_neither_valid_bound(self):
        self.assertTrue(
            self.paper["checks"]["posthoc_common_upper_bounds_not_solver_inputs"]
        )
        for row in self.paper["rows"]:
            upper = row["posthoc_common_best_ac_upper_bound"]
            for method in ("method_m", "exact_miqcp"):
                lower = row[method]["best_valid_lower_bound"]
                self.assertLessEqual(lower, upper + 1e-4)

    def test_markdown_hashes_match_json_artifacts(self):
        campaign_report = CAMPAIGN.with_suffix(".md").read_text(encoding="utf-8")
        paper_report = PAPER_TABLE.with_suffix(".md").read_text(encoding="utf-8")
        self.assertIn(_sha256(CAMPAIGN), campaign_report)
        self.assertIn(_sha256(PAPER_TABLE), paper_report)
        self.assertIn("post-hoc diagnostics", paper_report)
        self.assertIn("case29 Method M is PARTIAL", paper_report)
        self.assertIn("Long-wall Method-M diagnostics", paper_report)
        self.assertIn("13 short-case outputs", paper_report)
        self.assertIn("including NESTA case files", paper_report)


if __name__ == "__main__":
    unittest.main()
