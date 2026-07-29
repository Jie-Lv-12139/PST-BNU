import hashlib
import json
import unittest

from experiments.run_case14_13tap_targeted_pq_order2_root import (
    PREREGISTRATION,
)
from pst_decomp.case14_congestion_protocol import ROOT


RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_order2_root_training_v1.json"
)
RESULT_SHA256 = (
    "26d6bfd13a2d575c4a4b647c1267ff09745520c0fad85b7add9e875d0f3f3d06"
)


class Case14TargetedPQOrder2RootProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        profile_spec = cls.registration["factor_only_profile"]
        cls.profile = json.loads(
            (ROOT / profile_spec["path"]).read_text(encoding="utf-8")
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORDER2_ROOT",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )
        profile_spec = self.registration["factor_only_profile"]
        self.assertEqual(
            hashlib.sha256(
                (ROOT / profile_spec["path"]).read_bytes()
            ).hexdigest(),
            profile_spec["sha256"],
        )

    def test_factor_only_profile_contains_no_screened_truth(self):
        firewall = self.profile["information_firewall"]
        self.assertTrue(firewall["training_only"])
        self.assertFalse(firewall["contains_screened_tap_truth"])
        self.assertFalse(firewall["contains_screened_objective"])
        self.assertFalse(firewall["contains_ac_state"])
        self.assertFalse(firewall["contains_master_bound"])
        self.assertNotIn("far_tap_vector", self.profile)
        self.assertNotIn("objective", self.profile)
        self.assertNotIn("tap_vector", self.profile)
        self.assertEqual(len(self.profile["active_load_multipliers"]), 14)
        self.assertEqual(len(self.profile["reactive_load_multipliers"]), 14)

    def test_order_two_structure_is_noncartesian_and_solver_is_frozen(self):
        algorithm = self.registration["algorithm"]
        self.assertEqual(algorithm["solver"], "CLARABEL")
        self.assertEqual(algorithm["numerical_profile"], "default")
        self.assertEqual(algorithm["core_weight"], 0.9)
        self.assertEqual(algorithm["anchor_interaction_order"], 2)
        self.assertEqual(algorithm["maximum_dual_objective_gap"], 1e-4)
        self.assertFalse(algorithm["fallback_allowed"])
        self.assertFalse(algorithm["solver_change_allowed"])
        self.assertFalse(algorithm["new_cut_family_allowed"])
        structure = self.registration["structural_gate"]
        self.assertEqual(structure["expected_selector_width"], 52)
        self.assertEqual(
            structure["expected_selector_block_sizes"],
            [13, 13, 13, 13],
        )
        self.assertEqual(structure["expected_anchor_count"], 1067)
        self.assertEqual(structure["expected_cut_count"], 1067)
        self.assertLess(
            structure["expected_anchor_count"],
            self.registration["pst"]["cartesian_size_metadata_only"],
        )

    def test_information_firewall_keeps_formal_and_master_closed(self):
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["formal_scenario_created"])
        self.assertFalse(firewall["formal_ac_truth_opened"])
        self.assertFalse(firewall["master_received_training_truth"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_materialized"])

    def test_result_obeys_protocol_when_present(self):
        if not RESULT.is_file():
            self.skipTest("targeted P/Q order-two root has not run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertEqual(
            hashlib.sha256(RESULT.read_bytes()).hexdigest(),
            RESULT_SHA256,
        )
        self.assertEqual(
            result["status"],
            "PARTIAL_TRAINING_ONLY_NOT_CLOSURE",
        )
        self.assertEqual(result["screen_result"], "NO_GO")
        self.assertEqual(result["floor"]["status"], "SOLVER_FAILURE")
        self.assertEqual(
            result["floor"]["failure_type"],
            "PerspectiveSolverFailure",
        )
        self.assertFalse(result["structural_pass"])
        self.assertFalse(result["strict_dual_pass"])
        self.assertFalse(result["noncartesian_pass"])


if __name__ == "__main__":
    unittest.main()
