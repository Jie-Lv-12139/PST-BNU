import hashlib
import json
import unittest

from experiments.run_case118_api_pst2_13tap_order1_root import (
    DEFAULT_OUTPUT,
    PREREGISTRATION,
    PROFILE,
    _study,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_perspective_anchors import (
    factorized_perspective_anchors,
)


class Case118APITwoPSTOrderOneRootProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.profile = json.loads(PROFILE.read_text(encoding="utf-8"))

    def test_all_root_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORDER1_ROOT",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_profile_contains_only_case_domain_and_placement(self):
        firewall = self.profile["information_firewall"]
        self.assertTrue(firewall["only_case_identity_domain_and_placement"])
        self.assertFalse(firewall["contains_screened_tap_truth"])
        self.assertFalse(firewall["contains_screened_objective"])
        self.assertFalse(firewall["contains_screened_bound"])
        self.assertFalse(firewall["contains_ac_state"])
        self.assertFalse(firewall["contains_master_incumbent"])
        self.assertFalse(firewall["contains_formal_scenario"])
        self.assertEqual(self.profile["pst_branch_indices"], [36, 50])
        self.assertEqual(self.profile["tap_step_degrees"], [2.5, 2.5])
        self.assertEqual(self.profile["direct_tap_cost"], 0.0)

    def test_order_one_anchor_set_is_fractional_and_noncartesian(self):
        study = _study(self.profile)
        algorithm = self.registration["algorithm"]
        anchors = factorized_perspective_anchors(
            study.selector_layout,
            algorithm["core_weight"],
            algorithm["anchor_interaction_order"],
        )
        self.assertEqual(study.selector_layout.block_sizes, (13, 13))
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(len(anchors), 27)
        self.assertLess(len(anchors), study.tap_vector_count)
        self.assertTrue(all(max(anchor) < 1.0 for anchor in anchors))

    def test_order_two_and_master_remain_closed(self):
        future = self.registration["future_order_two_metadata_only"]
        self.assertEqual(future["expected_anchor_count"], 196)
        self.assertFalse(future["may_run_before_order_one_go"])
        self.assertFalse(future["master_may_run_before_order_two_go"])
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["root_reads_physical_admission_payload"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])

    def test_result_obeys_protocol_when_present(self):
        if not DEFAULT_OUTPUT.is_file():
            self.skipTest("case118 API order-one root has not run")
        result = json.loads(DEFAULT_OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(
            result["status"],
            "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        )
        self.assertIn(
            result["screen_result"],
            ("GO_ORDER2_ROOT_PREREGISTRATION", "NO_GO"),
        )
        self.assertEqual(result["fixed_tap_oracle_calls"], 0)
        self.assertEqual(result["master_call_count"], 0)
        self.assertEqual(result["formal_scenario_count"], 0)
        if result["screen_result"] == "GO_ORDER2_ROOT_PREREGISTRATION":
            floor = result["floor"]
            self.assertTrue(result["structural_pass"])
            self.assertTrue(result["strict_dual_pass"])
            self.assertEqual(floor["anchor_count"], 27)
            self.assertLessEqual(
                floor["max_dual_objective_gap"],
                self.registration["algorithm"][
                    "maximum_dual_objective_gap"
                ],
            )


if __name__ == "__main__":
    unittest.main()
