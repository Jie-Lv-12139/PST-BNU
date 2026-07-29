import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case24_13tap_ac_threshold_ladder import (
    CASE_PATH,
    PREREGISTRATION,
)
from experiments.run_case24_13tap_restoration_ac_funnel import _reactive_factors
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_publication_study import eligible_pst_branch_indices


ROOT = Path(__file__).resolve().parents[1]


class Case24ACThresholdLadderProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
        cls.network = load_pglib_case(CASE_PATH)

    def test_registration_and_source_freeze_are_exact(self):
        registration = self.registration
        self.assertEqual(registration["status"], "FROZEN_BEFORE_THRESHOLD_AC")
        for source in registration["source_freeze"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source["sha256"])
        parent = json.loads(
            (ROOT / registration["parent_result"]["path"]).read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(parent["status"], "NO_GO")
        self.assertEqual(parent["ac_call_count"], 111)
        self.assertEqual(parent["worker_failure_count"], 0)

    def test_threshold_grid_is_bounded_and_does_not_repeat_parent_scale(self):
        scales = self.registration["load_scales"]
        self.assertEqual(scales, [1.0, 1.025, 1.05, 1.075, 1.1, 1.125, 1.14])
        self.assertNotIn(1.15, scales)
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_ac_calls"], 98)
        self.assertEqual(
            len(scales)
            * len(self.registration["reactive_elasticities"])
            * (1 + len(self.registration["candidate_endpoints"])),
            98,
        )

    def test_endpoint_set_is_identical_to_parent_preregistration(self):
        parent = json.loads(
            (
                ROOT
                / "experiments/case24_13tap_restoration_ac_funnel_preregistration.json"
            ).read_text(encoding="utf-8")
        )
        expected = {
            row["candidate_id"]: (
                row["pst_branch_indices"],
                row["dc_endpoint_tap"],
            )
            for row in parent["candidate_paths"]
        }
        actual = {
            row["candidate_id"]: (
                row["pst_branch_indices"],
                row["endpoint_tap"],
            )
            for row in self.registration["candidate_endpoints"]
        }
        self.assertEqual(actual, expected)
        eligible = frozenset(eligible_pst_branch_indices(self.network))
        self.assertTrue(
            all(
                set(row["pst_branch_indices"]).issubset(eligible)
                for row in self.registration["candidate_endpoints"]
            )
        )

    def test_every_scale_preserves_total_and_reactive_factors_are_positive(self):
        transfer = tuple(self.registration["transfer_only_active_factors"])
        for scale in self.registration["load_scales"]:
            active = tuple(scale * value for value in transfer)
            total = sum(
                bus.pd_mw * active[index]
                for index, bus in enumerate(self.network.buses)
            )
            self.assertAlmostEqual(
                total,
                scale * self.registration["base_total_load_mw"],
                places=8,
            )
            for elasticity in self.registration["reactive_elasticities"]:
                self.assertGreater(
                    min(_reactive_factors(active, elasticity)),
                    0.0,
                )

    def test_firewall_forbids_scope_expansion(self):
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(firewall["new_placements_or_directions_may_be_added"])
        self.assertFalse(
            firewall["screened_tap_objective_bound_or_ac_state_may_enter_future_master"]
        )

    def test_frozen_result_obeys_protocol_when_present(self):
        path = Path("results/experiments/case24_13tap_ac_threshold_ladder_v1.json")
        if not path.is_file():
            self.skipTest("case24 threshold ladder has not been run")
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["ac_call_count"], 98)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertFalse(result["tap_domain"]["cartesian_domain_expanded"])
        self.assertEqual(result["status"], "GO_DIRECTIONAL_PATH_AC")
        selected = result["selected_candidate"]
        self.assertEqual(selected["candidate_id"], "pair_03_23")
        self.assertEqual(selected["pst_branch_indices"], [3, 23])
        self.assertEqual(selected["endpoint_tap"], [6, 4])
        self.assertEqual(selected["load_scale"], 1.025)
        self.assertEqual(selected["reactive_elasticity"], 0.5)
        self.assertTrue(selected["zero_exact_infeasible"])
        self.assertTrue(selected["far_physical"])
        self.assertEqual(
            selected["admission_mode"],
            "EXACT_ZERO_INFEASIBLE_RESTORATION",
        )


if __name__ == "__main__":
    unittest.main()
