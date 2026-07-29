import hashlib
import json
import unittest

from experiments.run_case57_api_pst4_13tap_original_ac_screen import (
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


class Case57APIOriginalACProtocolTests(unittest.TestCase):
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
        self.assertEqual(self.network.name, "pglib_opf_case57_ieee__api")
        self.assertEqual(self.network.dataset_version, "v23.07")
        self.assertEqual(len(self.network.buses), 57)
        self.assertEqual(len(self.network.branches), 80)
        self.assertEqual(self.network.cycle_rank, 24)
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_two_routes_are_rank_four_realistic_and_noncartesian(self):
        pst = self.registration["pst"]
        taps = tuple(pst["tap_values"])
        eligible = frozenset(cycle_branch_indices(self.network))
        self.assertEqual(taps, tuple(range(-6, 7)))
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["cartesian_size_metadata_only"], 28561)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertEqual(
            [route["id"] for route in self.registration["routes"]],
            ["strict_transfer", "physical_greedy"],
        )
        for route in self.registration["routes"]:
            branches = tuple(route["pst_branch_indices"])
            self.assertEqual(route["cycle_projection_rank"], 4)
            self.assertGreater(
                route["cycle_projection_minimum_singular_value"],
                0.35,
            )
            self.assertTrue(set(branches).issubset(eligible))
            self.assertGreaterEqual(
                max(abs(value) for value in route["far_tap_vector"]),
                4,
            )
            study = MatpowerPSTCase(
                network=self.network,
                pst_devices=tuple(
                    PSTDevice(branch, taps, pst["step_degrees"])
                    for branch in branches
                ),
            )
            self.assertEqual(study.tap_vector_count, 28561)
            self.assertEqual(study.tap_cost((0, 0, 0, 0)), 0.0)

    def test_dc_design_evidence_reproduces_without_tap_product(self):
        evidence = _verify_dc_design(self.registration, self.network)
        self.assertGreater(
            evidence["all_cycle_relative_improvement"],
            0.12,
        )
        self.assertEqual(len(evidence["routes"]), 2)
        self.assertGreater(
            evidence["routes"][0]["fixed_dc_relative_improvement"],
            0.05,
        )
        self.assertGreater(
            evidence["routes"][1]["fixed_dc_relative_improvement"],
            0.12,
        )

    def test_call_budget_and_firewall_are_closed(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_zero_calls"], 1)
        self.assertEqual(solver["maximum_far_and_inward_calls"], 4)
        self.assertEqual(solver["maximum_confirmation_calls"], 3)
        self.assertEqual(solver["maximum_original_ac_calls"], 8)
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["strict_root_may_run_before_ac_go"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(
            firewall[
                "screened_tap_objective_bound_or_ac_state_may_enter_future_root_or_master"
            ]
        )

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case57 API original-AC screen has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertIn(
            result["status"],
            (
                "GO_ORDER2_ROOT_PREREGISTRATION",
                "NO_GO_PARTIAL_NOT_CLOSURE",
            ),
        )
        self.assertLessEqual(result["original_ac_call_count"], 8)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertEqual(result["cartesian_tap_vectors_evaluated"], 0)
        self.assertEqual(result["strict_root_call_count"], 0)
        self.assertEqual(result["master_call_count"], 0)
        if result["status"] == "GO_ORDER2_ROOT_PREREGISTRATION":
            selected = result["selected_candidate"]
            gates = self.registration["go_gate"]
            self.assertTrue(selected["gate_pass"])
            self.assertGreaterEqual(
                selected["apparent_relative_improvement"],
                gates["minimum_relative_improvement"],
            )
            self.assertGreaterEqual(
                selected["certified_relative_advantage"],
                gates["minimum_certified_relative_advantage"],
            )


if __name__ == "__main__":
    unittest.main()
