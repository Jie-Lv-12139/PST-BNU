import hashlib
import json
import unittest
from types import SimpleNamespace

from experiments.run_case118_api_pst2_13tap_order1_scale_audit import (
    DEFAULT_OUTPUT,
    PREREGISTRATION,
    PROFILE,
    _dual_gap_is_acceptable,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_kocuk import (
    KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE,
    KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
)


class Case118APITwoPSTScaleAuditProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.profile = json.loads(PROFILE.read_text(encoding="utf-8"))

    def test_sources_and_absolute_no_go_are_immutable(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_SCALE_AUDIT",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )
        old_result = json.loads(
            (
                ROOT
                / "results/experiments/"
                "case118_api_pst2_13tap_order1_root_training_v1.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(old_result["screen_result"], "NO_GO")
        self.assertFalse(old_result["strict_dual_pass"])

    def test_scale_rule_reuses_frozen_kocuk_tolerances(self):
        algorithm = self.registration["algorithm"]
        self.assertEqual(
            algorithm["absolute_dual_gap_tolerance"],
            KOCUK_DUAL_ABSOLUTE_GAP_TOLERANCE,
        )
        self.assertEqual(
            algorithm["relative_dual_gap_tolerance"],
            KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
        )
        absolute_pass = SimpleNamespace(
            dual_objective_gap=1e-5,
            dual_relative_gap=1.0,
        )
        relative_pass = SimpleNamespace(
            dual_objective_gap=0.05,
            dual_relative_gap=2.5e-7,
        )
        reject = SimpleNamespace(
            dual_objective_gap=0.05,
            dual_relative_gap=2e-6,
        )
        self.assertTrue(_dual_gap_is_acceptable(absolute_pass))
        self.assertTrue(_dual_gap_is_acceptable(relative_pass))
        self.assertFalse(_dual_gap_is_acceptable(reject))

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
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        future = self.registration["future_order_two_metadata_only"]
        self.assertFalse(future["may_run_before_scale_audit_go"])
        self.assertTrue(future["requires_separate_preregistration"])

    def test_result_obeys_protocol_when_present(self):
        if not DEFAULT_OUTPUT.is_file():
            self.skipTest("case118 API scale-aware audit has not run")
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
            self.assertTrue(result["scale_aware_dual_pass"])
            self.assertEqual(floor["scale_rejected_cut_count"], 0)
            self.assertLessEqual(
                floor["max_dual_relative_gap"],
                KOCUK_DUAL_RELATIVE_GAP_TOLERANCE,
            )


if __name__ == "__main__":
    unittest.main()
