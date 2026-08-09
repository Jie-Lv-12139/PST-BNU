from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import unittest

from experiments.summarize_case14_publishable_evidence_v2 import (
    SOURCES,
    build_record,
)


ROOT = Path(__file__).resolve().parents[1]


class Case14PublishableEvidenceSynthesisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = (
            ROOT
            / "results/experiments/case14_publishable_evidence_synthesis_v2.json"
        )
        cls.record = json.loads(cls.path.read_text(encoding="utf-8"))

    def test_stored_synthesis_is_deterministic_and_complete(self):
        self.assertEqual(self.record, build_record())
        self.assertEqual(
            self.record["status"],
            "COMPLETE_CASE14_PUBLISHABLE_EVIDENCE",
        )
        self.assertEqual(self.record["completion_classification"], "COMPLETE")
        self.assertEqual(self.record["metric_completeness"], "PARTIAL")
        self.assertTrue(all(self.record["checks"].values()))

    def test_physical_gate_and_information_firewall(self):
        scope = self.record["scope"]
        self.assertEqual(scope["pst_branch_indices"], [0, 2, 5, 9])
        self.assertTrue(scope["all_psts_on_cycles"])
        self.assertEqual(len(scope["tap_indices_per_pst"]), 13)
        self.assertEqual(scope["tap_step_degrees"], 2.5)
        self.assertEqual(scope["tap_range_degrees"], [-15.0, 15.0])
        self.assertEqual(scope["direct_tap_cost"], 0.0)
        self.assertEqual(scope["cartesian_size_metadata_only"], 28_561)
        self.assertTrue(self.record["checks"]["information_firewall_preserved"])

    def test_group_a_advantage_is_ac_consistency_not_gap(self):
        method_m, chowdhury = self.record["primary_groups"][0]["rows"]
        self.assertEqual(method_m["independent_original_ac_status"], "OPTIMAL")
        self.assertEqual(chowdhury["independent_original_ac_status"], "INFEASIBLE")
        self.assertLess(chowdhury["maximum_soc_slack"], 1e-8)
        self.assertGreater(chowdhury["maximum_recovered_cycle_residual_deg"], 4.0)
        self.assertLess(chowdhury["gap_percent"], method_m["gap_percent"])
        self.assertIn(
            "global-gap superiority of M over MIQCP",
            self.record["claim_boundary"]["not_supported"],
        )

    def test_group_b_preserves_jabr_partial_and_extended_miqcp_tie(self):
        method_m, jabr, miqcp = self.record["primary_groups"][1]["rows"]
        self.assertEqual(jabr["status"], "PARTIAL_NO_OA_INCUMBENT")
        self.assertEqual(jabr["distinct_complete_tap_vectors_visited"], 20)
        self.assertEqual(jabr["feasible_ac_subproblem_count"], 0)
        self.assertEqual(jabr["infeasible_ac_subproblem_count"], 20)
        self.assertIsNone(jabr["independent_original_ac_objective"])
        self.assertTrue(
            math.isclose(
                method_m["independent_original_ac_objective"],
                miqcp["independent_original_ac_objective"],
                rel_tol=1e-10,
                abs_tol=1e-7,
            )
        )
        self.assertGreater(miqcp["lower_bound"], method_m["lower_bound"])
        self.assertLess(miqcp["global_gap_percent"], method_m["global_gap_percent"])

    def test_root_conflict_is_valid_but_not_claimed_as_beneficial(self):
        root = self.record["supplemental_root_conflict"]
        self.assertEqual(
            root["status"],
            "COMPLETE_VALIDITY_NEGATIVE_PERFORMANCE_EFFECT",
        )
        self.assertEqual(root["certificate_effect"]["accepted_cuts"], 2)
        self.assertEqual(root["certificate_effect"]["excluded_pure_selectors"], 12)
        self.assertEqual(
            root["certificate_effect"]["selector_geometry_status"],
            "PASS",
        )
        self.assertLess(root["comparison"]["lower_bound_delta"], 0.0)
        self.assertGreater(root["comparison"]["gap_delta_percentage_points"], 0.0)
        self.assertIn(
            "performance benefit from the root conflict cut",
            self.record["claim_boundary"]["not_supported"],
        )

    def test_source_manifest_hashes_are_current(self):
        for name, (path, expected) in SOURCES.items():
            with self.subTest(source=name):
                self.assertEqual(
                    hashlib.sha256(path.read_bytes()).hexdigest(),
                    expected,
                )
                self.assertEqual(
                    self.record["source_manifest"][name]["sha256"],
                    expected,
                )

    def test_every_unattained_claim_is_explicitly_partial(self):
        statuses = {item["status"] for item in self.record["partial_items"]}
        self.assertIn("PARTIAL_NONZERO_INTERVAL", statuses)
        self.assertIn("PARTIAL_AC_INFEASIBLE", statuses)
        self.assertIn("PARTIAL_NO_OA_INCUMBENT", statuses)
        self.assertIn("PARTIAL_STRUCTURAL_ADAPTATION", statuses)
        self.assertIn("PARTIAL_NO_MATERIAL_IMPROVEMENT", statuses)
        self.assertIn("PARTIAL_SINGLE_FROZEN_INSTANCE", statuses)


if __name__ == "__main__":
    unittest.main()
