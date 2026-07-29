import hashlib
import json
import unittest

from experiments.run_case39_pst3_13tap_original_ac_screen import (
    OUTPUT,
    PREREGISTRATION,
    _selected_profiles,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)


class Case39PST3OriginalACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(
            ROOT / cls.registration["network"]["source_path"]
        )

    def test_sources_and_dc_ranking_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORIGINAL_AC_SCREEN",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )
        profiles = _selected_profiles(self.registration)
        self.assertEqual(
            [row["profile_id"] for row in profiles],
            [
                "g39_r1_s0.850_a1.250",
                "g39_r2_s0.850_a1.000",
                "g32_r4_s0.850_a1.500",
            ],
        )

    def test_three_pst_domain_and_placements_are_physical(self):
        pst = self.registration["pst"]
        taps = tuple(pst["tap_values"])
        eligible = frozenset(cycle_branch_indices(self.network))
        self.assertEqual(taps, tuple(range(-6, 7)))
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["cartesian_size_metadata_only"], 2197)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        for row in self.registration["selected_training_rows"]:
            branches = tuple(row["pst_branch_indices"])
            self.assertEqual(len(branches), 3)
            self.assertTrue(set(branches).issubset(eligible))
            self.assertGreaterEqual(
                row["cycle_projection_minimum_singular_value"],
                0.15,
            )
            study = MatpowerPSTCase(
                network=self.network,
                pst_devices=tuple(
                    PSTDevice(branch, taps, pst["step_degrees"])
                    for branch in branches
                ),
            )
            self.assertEqual(study.tap_vector_count, 2197)
            self.assertEqual(study.tap_cost((0, 0, 0)), 0.0)
            self.assertGreaterEqual(
                max(abs(value) for value in row["far_tap_vector"]),
                4,
            )

    def test_call_budget_and_information_firewall_are_closed(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_zero_calls"], 3)
        self.assertEqual(solver["maximum_far_and_inward_calls"], 6)
        self.assertEqual(solver["maximum_confirmation_calls"], 4)
        self.assertEqual(solver["maximum_original_ac_calls"], 13)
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
            self.skipTest("case39 original-AC screen has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertIn(
            result["status"],
            (
                "GO_ORDER2_ROOT_PREREGISTRATION",
                "NO_GO_PARTIAL_NOT_CLOSURE",
            ),
        )
        self.assertLessEqual(result["original_ac_call_count"], 13)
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
            self.assertGreaterEqual(
                max(abs(value) for value in selected["far_tap_vector"]),
                gates["far_tap_minimum_index"],
            )


if __name__ == "__main__":
    unittest.main()
