import hashlib
import json
import unittest

from experiments.case5_13tap_ac_support import build_case5_13tap_study
from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT / "experiments" / "case5_13tap_physical_funnel_preregistration.json"
)
RUNNER = ROOT / "experiments" / "run_case5_13tap_physical_funnel.py"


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


if __name__ == "__main__":
    unittest.main()
