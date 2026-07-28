import hashlib
import json
import unittest
from pathlib import Path

from experiments.case14_independent_pq_ac_support import (
    build_case14_independent_pq_study,
)
from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_funnel_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_active_p_funnel.py"
)


class Case14ZeroInfeasibleActivePFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_physical_scope_and_noncartesian_budget_are_frozen(self):
        physical = self.registration["physical_scope"]
        self.assertFalse(physical["zero_tap_feasibility_required"])
        self.assertEqual(physical["pst_direct_cost"], 0.0)
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertEqual(self.registration["dc_grid"]["profile_count"], 630)
        self.assertEqual(
            self.registration["dc_grid"]["maximum_placement_solve_count"],
            2520,
        )
        self.assertEqual(self.registration["ac_gate"]["maximum_ac_calls"], 64)
        self.assertFalse(
            self.registration["information_firewall"][
                "cartesian_tap_domain_may_be_expanded"
            ]
        )
        self.assertFalse(
            self.registration["information_firewall"]["master_may_run"]
        )

    def test_registered_sources_are_hash_locked(self):
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, source["sha256"])

    def test_runner_does_not_construct_the_tap_product(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", source)
        self.assertIn("GO_STRICT_ORDER2_ROOT", source)
        self.assertIn("zero_tap_feasibility_required", source)

    def test_independent_pq_profile_is_case_data_not_a_tap_cost_change(self):
        active = (1.0,) * 14
        reactive = (0.9,) * 14
        study = build_case14_independent_pq_study(
            (0, 1, 2, 7),
            active,
            reactive,
        )
        self.assertEqual(study.tap_vector_count, 13**4)
        self.assertEqual(study.tap_cost((0, 0, 0, 0)), 0.0)
        self.assertTrue(study.network.source_path.endswith("#independent-pq"))
        original_q = tuple(
            bus.qd_mvar / 0.9 for bus in study.network.buses
        )
        self.assertAlmostEqual(
            sum(bus.qd_mvar for bus in study.network.buses),
            0.9 * sum(original_q),
            places=10,
        )


if __name__ == "__main__":
    unittest.main()
