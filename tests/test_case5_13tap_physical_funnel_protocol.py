import hashlib
import json
import unittest

from experiments.case5_13tap_ac_support import build_case5_13tap_study
from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT / "experiments" / "case5_13tap_physical_funnel_preregistration.json"
)
RUNNER = ROOT / "experiments" / "run_case5_13tap_physical_funnel.py"
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case5_13tap_physical_funnel_training_v1.json"
)
RESULT_SHA256 = "4d0f718d333163b68e87770ee9c5eba6f2c470ade8fba08c2abda3c74984b574"


class Case5ThirteenTapPhysicalFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_realistic_zero_cost_cycle_scope_is_frozen(self):
        physical = self.registration["physical_scope"]
        self.assertEqual(physical["pst_count"], 4)
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertEqual(physical["range_degrees"], [-15.0, 15.0])
        self.assertEqual(physical["pst_direct_cost"], 0.0)
        self.assertTrue(physical["all_psts_on_cycle_branches"])
        study = build_case5_13tap_study(self.registration["placement"])
        self.assertEqual(study.tap_vector_count, 28561)
        self.assertEqual(study.tap_cost((0, 0, 0, 0)), 0.0)

    def test_directions_and_ac_budget_are_noncartesian(self):
        self.assertEqual(len(self.registration["directions"]), 5)
        self.assertEqual(self.registration["amplitudes"], [1, 2, 3, 4, 5, 6])
        self.assertEqual(self.registration["ac_gate"]["maximum_ac_calls"], 31)
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", source)
        self.assertIn("GO_STRICT_ORDER2_ROOT", source)

    def test_sources_and_prior_direction_are_hash_locked(self):
        rows = (
            self.registration["source_freeze"]
            + [self.registration["prior_direction_source"]]
        )
        for source in rows:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )


class Case5ThirteenTapPhysicalFunnelArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(RESULT.read_text(encoding="utf-8"))

    def test_result_is_hash_frozen_noncartesian_no_go(self):
        self.assertEqual(hashlib.sha256(RESULT.read_bytes()).hexdigest(), RESULT_SHA256)
        self.assertEqual(self.result["status"], "NO_GO")
        self.assertEqual(self.result["ac_call_count"], 31)
        self.assertEqual(self.result["worker_failure_count"], 0)
        self.assertFalse(self.result["tap_domain"]["cartesian_domain_expanded"])
        self.assertIsNone(self.result["selected_candidate"])

    def test_zero_is_physical_and_only_small_taps_are_economic(self):
        zero = self.result["zero_ac"]
        self.assertEqual(zero["physical_status"], "PASS")
        self.assertAlmostEqual(zero["objective"], 17551.890920833725, places=6)
        records = self.result["candidate_records"]
        best = min(
            (row for row in records if row["ac"]["objective"] is not None),
            key=lambda row: row["ac"]["objective"],
        )
        self.assertEqual(best["tap_vector"], [-1, 0, 0, 0])
        self.assertLess(best["amplitude"], 4)
        self.assertGreater(best["zero_to_far_improvement"], 0.14)
        for row in records:
            if row["amplitude"] < 4:
                continue
            self.assertFalse(row["passed"])
            self.assertTrue(
                row["ac"]["physical_status"] != "PASS"
                or row["zero_to_far_improvement"] < 0.05
            )

    def test_flow_change_tuple_is_archived_as_nondecision_diagnostic_defect(self):
        affected = [
            row
            for row in self.result["candidate_records"]
            if row["maximum_absolute_flow_change_mva"] is not None
        ]
        self.assertTrue(affected)
        self.assertTrue(
            all(
                isinstance(row["maximum_absolute_flow_change_mva"], list)
                and len(row["maximum_absolute_flow_change_mva"]) == 2
                for row in affected
            )
        )
        far = [row for row in affected if row["amplitude"] >= 4]
        self.assertTrue(far)
        self.assertTrue(
            all(
                row["zero_to_far_improvement"] < 0.05
                for row in far
            )
        )


if __name__ == "__main__":
    unittest.main()
