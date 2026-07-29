import hashlib
import json
import unittest

from experiments.run_case57_pst4_13tap_interior_path_ac import (
    OUTPUT,
    PREREGISTRATION,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import cycle_branch_indices


RESULT_SHA256 = (
    "a694b0937e205aadb8f4cb31518d665d40b7d2dd8589ea27df08a3036f188e84"
)


class Case57PST4InteriorPathACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.prior = json.loads(
            (
                ROOT
                / cls.registration["authorization_source"]["path"]
            ).read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(
            ROOT / cls.registration["network"]["source_path"]
        )

    def test_registration_and_every_source_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_INTERIOR_PATH_AC",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_path_is_single_monotone_interior_far_sequence(self):
        path = [
            tuple(row) for row in self.registration["path"]["tap_vectors"]
        ]
        self.assertEqual(
            path,
            [
                (-1, 0, -1, -1),
                (-2, 0, -2, -2),
                (-3, 0, -3, -3),
                (-4, 0, -4, -4),
                (-5, 0, -5, -5),
            ],
        )
        self.assertEqual(
            tuple(self.registration["path"]["target_tap_vector"]),
            path[-1],
        )
        self.assertGreaterEqual(max(abs(value) for value in path[-1]), 4)
        self.assertFalse(
            self.registration["path"]["candidate_pool_may_be_extended"]
        )
        self.assertGreater(
            self.registration["path"]["dc_relative_improvement"],
            0.05,
        )
        self.assertLess(
            self.registration["path"]["dc_target_maximum_loading_ratio"],
            0.98,
        )

    def test_profile_zero_authorization_and_physical_scope_match(self):
        profile = self.registration["profile"]
        prior_profile = next(
            row
            for row in self.prior["pressure_profiles"]
            if row["profile_id"] == profile["profile_id"]
        )
        zero = next(
            row
            for row in self.prior["screen_zero_rows"]
            if row["profile_name"] == profile["profile_id"]
        )
        self.assertEqual(
            prior_profile["factor_sha256"],
            profile["factor_sha256"],
        )
        self.assertEqual(zero["physical_status"], "PASS")
        pst = self.registration["pst"]
        self.assertEqual(pst["cartesian_size_metadata_only"], 28561)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertTrue(
            set(pst["branch_indices"]).issubset(
                cycle_branch_indices(self.network)
            )
        )
        self.assertEqual(pst["direct_tap_cost"], 0.0)

    def test_budget_firewall_and_final_stop_are_explicit(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_path_calls"], 5)
        self.assertEqual(solver["maximum_confirmation_calls"], 2)
        self.assertEqual(solver["maximum_original_ac_calls"], 7)
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(firewall["formal_m_may_read_training_path_truth"])
        self.assertIn("NO_GO freezes", self.registration["final_stop_rule"])

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case57 interior-path AC gate has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(
            hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
            RESULT_SHA256,
        )
        self.assertLessEqual(result["original_ac_call_count"], 7)
        self.assertEqual(result["cartesian_tap_vectors_evaluated"], 0)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertLessEqual(result["completed_path_depth"], 5)
        self.assertEqual(result["screen_result"], "NO_GO")
        self.assertEqual(result["completed_path_depth"], 3)
        self.assertFalse(result["target_physical"])
        self.assertEqual(result["original_ac_call_count"], 4)
        physical = result["path_rows"][:3]
        self.assertGreater(
            physical[-1]["pg_mw"][6],
            physical[0]["pg_mw"][6],
        )
        if result["screen_result"] == "GO":
            self.assertTrue(result["target_physical"])
            self.assertTrue(result["comparison"]["gate_pass"])


if __name__ == "__main__":
    unittest.main()
