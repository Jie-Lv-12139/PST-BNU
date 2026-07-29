import hashlib
import json
import unittest

from experiments.run_case118_api_pst2_13tap_original_ac_screen import (
    CASE_PATH,
    OUTPUT,
    PREREGISTRATION,
    _verify_dc_design,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)


class Case118APIOriginalACProtocolTests(unittest.TestCase):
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

    def test_two_pst_domain_is_ranked_realistic_and_noncartesian(self):
        pst = self.registration["pst"]
        branches = tuple(pst["branch_indices"])
        taps = tuple(pst["tap_values"])
        self.assertEqual(branches, (36, 50))
        self.assertEqual(pst["cycle_projection_rank"], 2)
        self.assertGreater(
            pst["cycle_projection_minimum_singular_value"],
            0.49,
        )
        self.assertTrue(
            set(branches).issubset(cycle_branch_indices(self.network))
        )
        self.assertEqual(taps, tuple(range(-6, 7)))
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["far_tap_vector"], [4, -4])
        self.assertEqual(pst["inward_tap_vector"], [2, -2])
        self.assertEqual(pst["cartesian_size_metadata_only"], 169)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        study = MatpowerPSTCase(
            network=self.network,
            pst_devices=tuple(
                PSTDevice(branch, taps, pst["step_degrees"])
                for branch in branches
            ),
        )
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(study.tap_cost((0, 0)), 0.0)

    def test_dc_design_evidence_reproduces(self):
        evidence = _verify_dc_design(self.registration, self.network)
        self.assertGreater(
            evidence["all_cycle_relative_improvement"],
            0.25,
        )
        self.assertGreater(evidence["far_relative_improvement"], 0.15)
        self.assertGreater(evidence["inward_relative_improvement"], 0.07)

    def test_root_size_call_budget_and_firewall_are_closed(self):
        root = self.registration["future_root_metadata_only"]
        self.assertEqual(root["selector_width"], 26)
        self.assertEqual(root["order_two_anchor_count"], 196)
        self.assertFalse(root["root_may_run_before_ac_go"])
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_zero_calls"], 1)
        self.assertEqual(solver["maximum_far_and_inward_calls"], 2)
        self.assertEqual(solver["maximum_confirmation_calls"], 2)
        self.assertEqual(solver["maximum_original_ac_calls"], 5)
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["strict_root_may_run_before_ac_go"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case118 API original-AC screen has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertIn(
            result["status"],
            (
                "GO_ORDER2_ROOT_PREREGISTRATION",
                "NO_GO_PARTIAL_NOT_CLOSURE",
            ),
        )
        self.assertLessEqual(result["original_ac_call_count"], 5)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertEqual(result["cartesian_tap_vectors_evaluated"], 0)
        self.assertEqual(result["strict_root_call_count"], 0)
        self.assertEqual(result["master_call_count"], 0)
        if result["status"] == "GO_ORDER2_ROOT_PREREGISTRATION":
            comparison = result["comparison"]
            gates = self.registration["go_gate"]
            self.assertTrue(comparison["gate_pass"])
            self.assertGreaterEqual(
                comparison["apparent_relative_improvement"],
                gates["minimum_relative_improvement"],
            )
            self.assertGreaterEqual(
                comparison["certified_relative_advantage"],
                gates["minimum_certified_relative_advantage"],
            )


if __name__ == "__main__":
    unittest.main()
