import hashlib
import json
import unittest

from experiments.run_case57_pst4_13tap_sign_corrected_ac import (
    OUTPUT,
    PREREGISTRATION,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import branch_admittance


RESULT_SHA256 = (
    "696abe650f6642558a61a5c3623cbcb86e40f922343456c45b70bfcb2fe0581a"
)


class Case57PST4SignCorrectedACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(
            ROOT / cls.registration["network"]["source_path"]
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_SIGN_CORRECTED_AC",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_ac_admittance_and_dc_phase_have_the_same_sign(self):
        branch = self.network.branches[10]

        def flat_from_real_power(shift_deg):
            admittance = branch_admittance(branch, shift_deg=shift_deg)
            current = admittance.yff + admittance.yft
            return (
                self.network.base_mva
                * complex(1.0, 0.0)
                * current.conjugate()
            ).real

        epsilon = 0.01
        self.assertLess(
            flat_from_real_power(epsilon),
            flat_from_real_power(-epsilon),
        )
        self.assertIn(
            "P_ij=b(theta_i-theta_j-phi)",
            self.registration["protocol_correction"]["derivation"],
        )

    def test_only_tap_signs_changed_from_the_rejected_path(self):
        corrected = [
            tuple(row) for row in self.registration["path"]["tap_vectors"]
        ]
        self.assertEqual(
            corrected,
            [
                (1, 0, 1, 1),
                (2, 0, 2, 2),
                (3, 0, 3, 3),
                (4, 0, 4, 4),
                (5, 0, 5, 5),
            ],
        )
        self.assertEqual(
            tuple(self.registration["path"]["target_tap_vector"]),
            corrected[-1],
        )
        self.assertFalse(
            self.registration["path"]["candidate_pool_may_be_extended"]
        )
        self.assertFalse(
            self.registration["information_firewall"][
                "wrong_sign_path_state_may_warm_corrected_path"
            ]
        )

    def test_budget_gates_and_final_stop_are_unchanged(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_original_ac_calls"], 7)
        gates = self.registration["go_gate"]
        self.assertEqual(gates["minimum_relative_improvement"], 0.05)
        self.assertEqual(
            gates["minimum_certified_relative_advantage"],
            0.01,
        )
        self.assertEqual(gates["far_tap_minimum_degrees"], 10.0)
        self.assertIn("NO_GO freezes", self.registration["final_stop_rule"])
        self.assertFalse(
            self.registration["information_firewall"]["master_may_run"]
        )
        self.assertFalse(
            self.registration["information_firewall"][
                "cartesian_tap_domain_may_be_expanded"
            ]
        )

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case57 sign-corrected AC gate has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(
            hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
            RESULT_SHA256,
        )
        self.assertLessEqual(result["original_ac_call_count"], 7)
        self.assertEqual(result["cartesian_tap_vectors_evaluated"], 0)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertEqual(result["screen_result"], "NO_GO")
        self.assertEqual(result["completed_path_depth"], 3)
        self.assertFalse(result["target_physical"])
        self.assertEqual(result["original_ac_call_count"], 4)
        self.assertGreater(
            result["path_rows"][2]["objective"],
            result["path_rows"][0]["objective"],
        )
        if result["screen_result"] == "GO":
            self.assertTrue(result["target_physical"])
            self.assertTrue(result["comparison"]["gate_pass"])
            self.assertGreaterEqual(
                result["comparison"]["apparent_relative_improvement"],
                0.05,
            )
            self.assertGreaterEqual(
                result["comparison"]["certified_relative_advantage"],
                0.01,
            )


if __name__ == "__main__":
    unittest.main()
