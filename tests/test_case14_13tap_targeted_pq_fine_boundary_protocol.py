import hashlib
import json
import unittest

from experiments.run_case14_13tap_targeted_pq_fine_boundary import (
    PREREGISTRATION,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
)


RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_fine_boundary_training_v1.json"
)
RESULT_SHA256 = (
    "6f7910ad81c408def8f0bb184723ee4674a667984094072d623b9360cf3eb5b7"
)


class Case14TargetedPQFineBoundaryProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        source = cls.registration["coarse_boundary_source"]
        cls.coarse = json.loads(
            (ROOT / source["path"]).read_text(encoding="utf-8")
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_FINE_BOUNDARY_AC",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_fine_grid_is_strictly_inside_the_measured_bracket(self):
        bracket = self.registration["coarse_bracket"]
        lower, upper = bracket["endpoints"]
        grid = self.registration["profile_grid"]
        self.assertEqual(grid["direction_scale"], bracket["direction_scale"])
        self.assertEqual(len(grid["active_contrast_alphas"]), 9)
        self.assertEqual(grid["profile_count"], 9)
        self.assertTrue(
            all(
                lower < alpha < upper
                for alpha in grid["active_contrast_alphas"]
            )
        )
        lower_row = next(
            row
            for row in self.coarse["stage1_records"]
            if row["active_contrast_alpha"] == lower
            and row["direction_scale"] == bracket["direction_scale"]
        )
        upper_row = next(
            row
            for row in self.coarse["stage1_records"]
            if row["active_contrast_alpha"] == upper
            and row["direction_scale"] == bracket["direction_scale"]
        )
        self.assertEqual(lower_row["zero_ac"]["physical_status"], "PASS")
        self.assertEqual(lower_row["far_ac"]["physical_status"], "PASS")
        self.assertEqual(upper_row["zero_ac"]["solver_status"], "INFEASIBLE")
        self.assertEqual(upper_row["far_ac"]["physical_status"], "PASS")

    def test_physical_scope_and_call_budget_are_closed(self):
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
        self.assertEqual(
            self.registration["stage1"]["maximum_original_ac_calls"],
            18,
        )
        self.assertEqual(
            self.registration["stage2"]["maximum_original_ac_calls"],
            16,
        )
        self.assertEqual(
            self.registration["solver"]["maximum_total_original_ac_calls"],
            34,
        )

    def test_information_firewall_keeps_root_and_master_closed(self):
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

    def test_result_obeys_protocol_when_present(self):
        if not RESULT.is_file():
            self.skipTest("targeted P/Q fine boundary has not run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertEqual(
            hashlib.sha256(RESULT.read_bytes()).hexdigest(),
            RESULT_SHA256,
        )
        self.assertEqual(result["profile_count"], 9)
        self.assertEqual(result["stage1_ac_call_count"], 18)
        self.assertEqual(result["stage2_ac_call_count"], 16)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertEqual(
            result["status"],
            "GO_ORDER2_ROOT_PREREGISTRATION",
        )
        candidate = result["selected_candidate"]
        self.assertTrue(candidate["stage2_pass"])
        self.assertEqual(candidate["active_contrast_alpha"], 1.02775)
        self.assertEqual(candidate["direction_scale"], 0.25)
        self.assertEqual(candidate["zero_ac"]["solver_status"], "INFEASIBLE")
        self.assertEqual(candidate["far_ac"]["physical_status"], "PASS")
        self.assertEqual(candidate["first8_feasible_count"], 4)
        self.assertEqual(candidate["first16_feasible_count"], 5)
        self.assertGreater(
            candidate["far_over_best_early_advantage"],
            0.02,
        )


if __name__ == "__main__":
    unittest.main()
