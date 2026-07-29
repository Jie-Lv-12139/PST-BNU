import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case14_13tap_zero_infeasible_q14_ac_funnel import (
    PREREGISTRATION,
    _early_master_taps,
)
from pst_decomp.case14_congestion_protocol import case14_cycle_branches


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_q14_ac_training_v1.json"
)


class Case14ZeroInfeasibleQ14ACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORIGINAL_AC",
        )
        for source in self.registration["source_freeze"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(),
                source["sha256"],
            )

    def test_physical_scope_is_four_cycle_psts_and_zero_cost(self):
        pst = self.registration["pst"]
        self.assertEqual(pst["count"], 4)
        self.assertEqual(pst["positions_per_pst"], 13)
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["direct_tap_cost"], 0.0)
        self.assertEqual(pst["cartesian_size_metadata_only"], 28561)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertTrue(
            set(pst["branch_indices"]).issubset(case14_cycle_branches())
        )

    def test_fine_grid_and_call_budget_are_closed(self):
        self.assertEqual(
            self.registration["stage1"]["q14_factors"],
            [6.25, 6.5, 6.75, 7.0, 7.25, 7.5, 7.75],
        )
        self.assertEqual(
            self.registration["stage1"]["maximum_original_ac_calls"],
            14,
        )
        self.assertEqual(
            self.registration["stage2"]["maximum_new_original_ac_calls"],
            19,
        )
        self.assertEqual(
            self.registration["solver"]["maximum_total_original_ac_calls"],
            33,
        )
        early = _early_master_taps(17)
        self.assertEqual(early[0], (0, 0, 0, 0))
        self.assertEqual(len(early), len(frozenset(early)))

    def test_zero_infeasibility_does_not_open_the_master(self):
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["formal_scenario_created"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(
            firewall[
                "screened_tap_objective_bound_or_ac_state_may_enter_future_master"
            ]
        )

    def test_frozen_result_obeys_protocol_when_present(self):
        if not RESULT.is_file():
            self.skipTest("case14 Q14 AC funnel has not been run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertEqual(result["stage1_ac_call_count"], 14)
        self.assertLessEqual(result["stage2_new_ac_call_count"], 19)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertIn(
            result["status"],
            {"GO_ORDER2_ROOT_PREREGISTRATION", "NO_GO"},
        )
        if result["status"] == "GO_ORDER2_ROOT_PREREGISTRATION":
            self.assertTrue(result["stage2_record"]["stage2_pass"])


if __name__ == "__main__":
    unittest.main()
