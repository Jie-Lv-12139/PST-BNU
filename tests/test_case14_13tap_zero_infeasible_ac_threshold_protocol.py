import hashlib
import json
import unittest

from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_ac_threshold_ladder_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_ac_threshold_ladder.py"
)


class Case14ZeroInfeasibleACThresholdProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_fixed_candidate_and_call_budgets_are_frozen(self):
        self.assertEqual(
            self.registration["active_scales"],
            [1.0275, 1.03, 1.0325, 1.035],
        )
        self.assertEqual(self.registration["combination_count"], 24)
        gate = self.registration["ac_gate"]
        self.assertEqual(gate["taps_per_scale"], 25)
        self.assertEqual(gate["maximum_ac_calls"], 100)
        physical = self.registration["physical_scope"]
        self.assertFalse(physical["new_spatial_profile_search"])
        self.assertFalse(physical["new_placement_search"])
        self.assertFalse(physical["new_tap_direction_search"])
        self.assertEqual(physical["pst_direct_cost"], 0.0)

    def test_sources_and_parent_result_are_hash_locked(self):
        rows = (
            self.registration["source_freeze"]
            + [self.registration["source_result"]]
        )
        for source in rows:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_runner_cannot_expand_or_adapt_the_tap_domain(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", source)
        self.assertNotIn("solve_dc_opf", source)
        self.assertIn("source[\"combination_records\"]", source)
        self.assertIn("GO_STRICT_ORDER2_ROOT", source)


if __name__ == "__main__":
    unittest.main()
