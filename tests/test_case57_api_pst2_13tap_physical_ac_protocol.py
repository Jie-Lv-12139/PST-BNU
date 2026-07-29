import hashlib
import json
import unittest

from experiments.run_case57_api_pst2_13tap_physical_ac_screen import (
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


class Case57APIPST2PhysicalACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(CASE_PATH)

    def test_sources_and_physical_only_role_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_PHYSICAL_AC_SCREEN",
        )
        self.assertEqual(self.network.name, "pglib_opf_case57_ieee__api")
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )
        correction = self.registration["scientific_role_correction"]
        self.assertIn("upper-bound admission", correction["correct_role"])
        self.assertIn("No final", correction["not_a_final_relaxation"])

    def test_two_pst_domain_is_ranked_far_and_noncartesian(self):
        pst = self.registration["pst"]
        branches = tuple(pst["branch_indices"])
        taps = tuple(pst["tap_values"])
        self.assertEqual(branches, (1, 15))
        self.assertEqual(pst["cycle_projection_rank"], 2)
        self.assertGreater(
            pst["cycle_projection_minimum_singular_value"],
            0.51,
        )
        self.assertTrue(
            set(branches).issubset(cycle_branch_indices(self.network))
        )
        self.assertEqual(taps, tuple(range(-6, 7)))
        self.assertEqual(pst["far_tap_vector"], [-4, 3])
        self.assertEqual(pst["inward_tap_vector"], [-2, 2])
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

    def test_dc_evidence_reproduces_and_root_is_reduced(self):
        evidence = _verify_dc_design(self.registration, self.network)
        self.assertGreater(evidence["far_relative_improvement"], 0.11)
        self.assertGreater(evidence["inward_relative_improvement"], 0.07)
        root = self.registration["future_root_metadata_only"]
        self.assertEqual(root["order_two_anchor_count"], 196)
        self.assertFalse(root["root_may_run_before_ac_go"])
        self.assertFalse(root["fallback_allowed"])

    def test_final_requirements_and_firewall_are_not_relaxed(self):
        final = self.registration["final_requirements_unchanged"]
        self.assertEqual(final["strict_luo"], "PASS")
        self.assertEqual(final["integrated_kocuk_luo"], "PASS")
        self.assertEqual(final["original_ac"], "PASS")
        self.assertEqual(final["nonenumeration"], "PASS")
        self.assertEqual(final["maximum_final_m_gap_percent"], 2.0)
        self.assertTrue(final["far_benefit_must_exceed_certified_gap"])
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["strict_root_may_run_before_ac_go"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case57 API two-PST physical screen has not run")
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
            self.assertTrue(comparison["gate_pass"])
            self.assertTrue(comparison["certification_deferred_to_kocuk_luo"])
            self.assertGreaterEqual(
                comparison["apparent_relative_improvement"],
                self.registration["physical_go_gate"][
                    "minimum_apparent_relative_improvement"
                ],
            )


if __name__ == "__main__":
    unittest.main()
