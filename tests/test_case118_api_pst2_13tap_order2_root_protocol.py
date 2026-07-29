import hashlib
import json
import unittest

from experiments.run_case118_api_pst2_13tap_order1_root import (
    PROFILE,
    _study,
)
from experiments.run_case118_api_pst2_13tap_order2_root import (
    DEFAULT_OUTPUT,
    PREREGISTRATION,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_perspective_anchors import (
    factorized_perspective_anchors,
)


class Case118APITwoPSTOrderTwoRootProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.profile = json.loads(PROFILE.read_text(encoding="utf-8"))

    def test_order_one_release_and_all_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORDER2_ROOT",
        )
        release = self.registration["release_basis"]
        self.assertEqual(
            release["order_one_screen_result"],
            "GO_ORDER2_ROOT_PREREGISTRATION",
        )
        self.assertEqual(release["accepted_cut_count"], 27)
        self.assertEqual(release["rejected_cut_count"], 0)
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_complete_order_two_anchor_family_is_fractional(self):
        study = _study(self.profile)
        algorithm = self.registration["algorithm"]
        anchors = factorized_perspective_anchors(
            study.selector_layout,
            algorithm["core_weight"],
            algorithm["anchor_interaction_order"],
        )
        structure = self.registration["structural_gate"]
        self.assertEqual(len(anchors), structure["expected_anchor_count"])
        self.assertEqual(len(anchors), 196)
        self.assertEqual(structure["pure_fixed_tap_anchor_count"], 0)
        self.assertTrue(all(max(anchor) < 1.0 for anchor in anchors))
        self.assertTrue(
            structure["anchor_count_is_not_a_fixed_tap_nonenumeration_metric"]
        )

    def test_profile_and_downstream_firewalls_remain_closed(self):
        profile_firewall = self.profile["information_firewall"]
        self.assertTrue(
            profile_firewall["only_case_identity_domain_and_placement"]
        )
        self.assertFalse(profile_firewall["contains_screened_tap_truth"])
        self.assertFalse(profile_firewall["contains_screened_objective"])
        self.assertFalse(profile_firewall["contains_screened_bound"])
        self.assertFalse(profile_firewall["contains_ac_state"])
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["formal_scenario_created"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(
            firewall["fixed_tap_cartesian_domain_may_be_expanded"]
        )

    def test_result_obeys_protocol_when_present(self):
        if not DEFAULT_OUTPUT.is_file():
            self.skipTest("case118 API order-two root has not run")
        result = json.loads(DEFAULT_OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(
            result["status"],
            "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        )
        self.assertIn(
            result["screen_result"],
            ("GO_FORMAL_SCENARIO_PREREGISTRATION", "NO_GO"),
        )
        self.assertEqual(result["fixed_tap_oracle_calls"], 0)
        self.assertEqual(result["master_call_count"], 0)
        self.assertEqual(result["formal_scenario_count"], 0)
        if result["screen_result"] == "GO_FORMAL_SCENARIO_PREREGISTRATION":
            floor = result["floor"]
            self.assertTrue(result["structural_pass"])
            self.assertTrue(result["scale_aware_dual_pass"])
            self.assertEqual(floor["anchor_count"], 196)
            self.assertEqual(floor["scale_rejected_cut_count"], 0)
            self.assertLessEqual(
                floor["max_dual_relative_gap"],
                self.registration["algorithm"][
                    "relative_dual_gap_tolerance"
                ],
            )


if __name__ == "__main__":
    unittest.main()
