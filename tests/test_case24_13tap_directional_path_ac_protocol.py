import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case24_13tap_directional_path_ac import PREREGISTRATION


ROOT = Path(__file__).resolve().parents[1]


class Case24DirectionalPathACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_MISSING_PATH_AC",
        )
        for source in self.registration["source_freeze"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source["sha256"])

    def test_selected_threshold_identity_is_exact(self):
        threshold = json.loads(
            (
                ROOT / self.registration["threshold_result"]["path"]
            ).read_text(encoding="utf-8")
        )
        selected = threshold["selected_candidate"]
        expected = self.registration["selected_threshold_candidate"]
        self.assertEqual(threshold["status"], "GO_DIRECTIONAL_PATH_AC")
        self.assertEqual(selected["candidate_id"], expected["candidate_id"])
        self.assertEqual(
            selected["pst_branch_indices"],
            expected["pst_branch_indices"],
        )
        self.assertEqual(selected["endpoint_tap"], expected["endpoint_tap"])
        self.assertEqual(selected["load_scale"], expected["load_scale"])
        self.assertEqual(
            selected["reactive_elasticity"],
            expected["reactive_elasticity"],
        )
        self.assertTrue(selected["zero_exact_infeasible"])
        self.assertTrue(selected["far_physical"])

    def test_only_five_missing_path_points_are_solved(self):
        complete = self.registration["complete_directional_path"]
        missing = self.registration["missing_path_taps"]
        self.assertEqual(
            complete,
            [[1, 1], [2, 1], [3, 2], [4, 3], [5, 3], [6, 4]],
        )
        self.assertEqual(missing, complete[:-1])
        self.assertEqual(len(missing), 5)
        self.assertEqual(self.registration["solver"]["maximum_new_ac_calls"], 5)

    def test_firewall_keeps_decomposition_closed(self):
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(
            firewall["new_placements_directions_or_scales_may_be_added"]
        )
        self.assertFalse(
            firewall["screened_tap_objective_bound_or_ac_state_may_enter_future_master"]
        )

    def test_frozen_result_obeys_protocol_when_present(self):
        path = Path("results/experiments/case24_13tap_directional_path_ac_v1.json")
        if not path.is_file():
            self.skipTest("case24 directional path has not been run")
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["new_ac_call_count"], 5)
        self.assertEqual(result["inherited_ac_row_count"], 2)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertFalse(result["tap_domain"]["cartesian_domain_expanded"])
        self.assertEqual(result["status"], "GO_STRICT_ORDER2_ROOT")
        decision = result["path_decision"]
        self.assertEqual(decision["physical_near_count"], 0)
        self.assertEqual(decision["physical_far_count"], 2)
        self.assertEqual(decision["best_far"]["tap_vector"], [5, 3])
        self.assertTrue(decision["passed"])


if __name__ == "__main__":
    unittest.main()
