import hashlib
import json
import unittest

from experiments.run_case118_api_pst1_13tap_original_ac_screen import (
    CASE_PATH,
    OUTPUT,
    PREREGISTRATION,
    _study,
    _verify_dc_design,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import cycle_branch_indices


class Case118APIOnePSTOriginalACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(CASE_PATH)

    def test_official_case_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORIGINAL_AC_SCREEN",
        )
        self.assertEqual(self.network.name, "pglib_opf_case118_ieee__api")
        self.assertEqual(self.network.dataset_version, "v23.07")
        self.assertEqual(len(self.network.buses), 118)
        self.assertEqual(len(self.network.branches), 186)
        self.assertEqual(self.network.cycle_rank, 69)
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_one_pst_domain_is_realistic_zero_cost_and_on_a_cycle(self):
        pst = self.registration["pst"]
        self.assertEqual(pst["branch_index"], 36)
        self.assertEqual(pst["branch_endpoints"], [8, 30])
        self.assertIn(pst["branch_index"], cycle_branch_indices(self.network))
        self.assertEqual(pst["tap_values"], list(range(-6, 7)))
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["far_tap"], 6)
        self.assertEqual(pst["inward_tap"], 3)
        self.assertEqual(pst["direct_tap_cost"], 0.0)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        study = _study(pst["branch_index"])
        self.assertEqual(study.tap_vector_count, 13)
        self.assertEqual(study.tap_cost((0,)), 0.0)

    def test_dc_design_evidence_reproduces(self):
        evidence = _verify_dc_design(self.registration, self.network)
        self.assertGreater(evidence["all_cycle_relative_improvement"], 0.25)
        self.assertGreater(evidence["far_relative_improvement"], 0.09)
        self.assertGreater(evidence["inward_relative_improvement"], 0.05)

    def test_physical_screen_and_future_root_are_separated(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_new_original_ac_calls"], 2)
        self.assertEqual(solver["reused_zero_reference_calls"], 1)
        root = self.registration["future_root_metadata_only"]
        self.assertEqual(root["selector_width"], 13)
        self.assertEqual(root["selector_block_sizes"], [13])
        self.assertEqual(root["anchor_interaction_order"], 1)
        self.assertEqual(root["expected_anchor_count"], 14)
        self.assertEqual(root["pure_fixed_tap_anchor_count"], 0)
        self.assertTrue(root["anchor_count_is_not_a_nonenumeration_metric"])
        self.assertFalse(root["root_may_run_before_ac_go"])
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertTrue(firewall["formal_m_must_not_visit_all_13_fixed_taps"])

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case118 API one-PST AC screen has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertIn(
            result["status"],
            (
                "GO_ORDER1_ROOT_PREREGISTRATION",
                "NO_GO_PARTIAL_NOT_CLOSURE",
            ),
        )
        self.assertEqual(result["original_ac_call_count"], 2)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertEqual(result["cartesian_tap_vectors_evaluated"], 0)
        self.assertEqual(result["strict_root_call_count"], 0)
        self.assertEqual(result["master_call_count"], 0)
        if result["status"] == "GO_ORDER1_ROOT_PREREGISTRATION":
            comparison = result["comparison"]
            gates = self.registration["go_gate"]
            self.assertTrue(comparison["gate_pass"])
            self.assertTrue(
                comparison["benefit_certification_deferred_to_kocuk_luo"]
            )
            self.assertGreaterEqual(
                comparison["apparent_relative_improvement"],
                gates["minimum_apparent_relative_improvement"],
            )


if __name__ == "__main__":
    unittest.main()
