import hashlib
import json
import unittest

from pst_decomp.case14_13tap_final import ROOT
from pst_decomp.case14_13tap_final_v3 import (
    DEFAULT_V3_GO_GATE,
    DEFAULT_V3_REGISTRATION,
    build_case14_final_v3_bundle,
)


class Case14FinalV3ProtocolTests(unittest.TestCase):
    def test_v3_reuses_exact_v2_physics_and_freezes_numeric_fix(self):
        bundle = build_case14_final_v3_bundle(require_go=True)
        amendment = bundle.registration["algorithm_amendment"]
        self.assertEqual(bundle.study.selector_layout.block_sizes, (13,) * 4)
        self.assertEqual(bundle.study.tap_vector_count, 28561)
        self.assertEqual(
            bundle.scenarios.fingerprint,
            "bde196599b852be27197e82072459369089e5e7f1b7350f0002d0b4835f9bf65",
        )
        self.assertEqual(amendment["new_selector_decode_tolerance"], 1e-5)
        self.assertFalse(amendment["changes_to_theory_cuts_branching_scenarios_or_solver_architecture"])

    def test_v3_registration_and_boolean_gate_hashes_match(self):
        expected = (
            ROOT / "experiments" / "case14_13tap_final_v3_preregistration.sha256"
        ).read_text(encoding="utf-8").split()[0]
        self.assertEqual(hashlib.sha256(DEFAULT_V3_REGISTRATION.read_bytes()).hexdigest(), expected)
        gate = json.loads(DEFAULT_V3_GO_GATE.read_text(encoding="utf-8"))
        self.assertEqual(set(gate), {
            "schema_version",
            "authorization",
            "preregistration_sha256",
            "scenario_set_fingerprint",
            "formal_ac_gate_sha256",
        })
        self.assertEqual(gate["authorization"], "GO")
        self.assertEqual(gate["preregistration_sha256"], expected)

    def test_v3_m_wrapper_does_not_open_failed_or_formal_artifacts(self):
        runner = (
            ROOT / "experiments" / "run_case14_13tap_final_m_v4_v3.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("formal_ac_gate", runner)
        self.assertNotIn("v2_failure", runner)
        self.assertNotIn("far_sentinel", runner)


if __name__ == "__main__":
    unittest.main()
