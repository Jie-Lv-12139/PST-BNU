import hashlib
import json
import unittest

import numpy as np

from pst_decomp.case14_13tap_final import ROOT
from pst_decomp.case14_13tap_final_v2 import (
    DEFAULT_V2_REGISTRATION,
    build_case14_final_v2_bundle,
)
from pst_decomp.case14_congestion_protocol import load_case14_network


class Case14FinalV2ProtocolTests(unittest.TestCase):
    def test_v2_bundle_and_registration_hash_are_frozen(self):
        bundle = build_case14_final_v2_bundle(require_go=False)
        self.assertEqual(bundle.study.selector_layout.block_sizes, (13,) * 4)
        self.assertEqual(bundle.study.tap_vector_count, 28561)
        self.assertEqual(
            bundle.scenarios.fingerprint,
            "bde196599b852be27197e82072459369089e5e7f1b7350f0002d0b4835f9bf65",
        )
        expected = (
            ROOT / "experiments" / "case14_13tap_final_v2_preregistration.sha256"
        ).read_text(encoding="utf-8").split()[0]
        self.assertEqual(hashlib.sha256(DEFAULT_V2_REGISTRATION.read_bytes()).hexdigest(), expected)

    def test_v2_formal_rows_are_unseen_stable_segment_weights(self):
        registration = json.loads(DEFAULT_V2_REGISTRATION.read_text(encoding="utf-8"))
        training = json.loads((
            ROOT / "results" / "experiments" /
            "case14_13tap_v2_training_stability_n128.json"
        ).read_text(encoding="utf-8"))
        profiles = {row["name"]: np.asarray(row["bus_load_multipliers"], dtype=float) for row in training["profiles"]}
        parent = profiles["anchor_jitter_seed2026072402_draw0072"]
        child = profiles["anchor_jitter_seed2026072402_draw0074"]
        base = np.asarray([bus.pd_mw for bus in load_case14_network().buses], dtype=float)
        total = float(base @ parent)
        generated = []
        for alpha in registration["scenarios"]["held_out_alphas"]:
            factors = parent * np.exp(alpha * (np.log(child) - np.log(parent)))
            factors *= total / float(base @ factors)
            generated.append(tuple(float(value) for value in factors))
            self.assertNotAlmostEqual(alpha * 10.0, round(alpha * 10.0), places=12)
        self.assertEqual(
            tuple(generated),
            tuple(tuple(row) for row in registration["scenarios"]["bus_load_multiplier_rows"]),
        )

    def test_v1_no_go_is_preserved_and_v2_m_reads_boolean_gate_only(self):
        v1 = json.loads((
            ROOT / "results" / "experiments" / "case14_13tap_formal_ac_gate_v1.json"
        ).read_text(encoding="utf-8"))
        self.assertEqual(v1["status"], "PARTIAL_FORMAL_AC_NO_GO")
        runner = (
            ROOT / "experiments" / "run_case14_13tap_final_m_v4_v2.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("far_sentinel_tap_vector", runner)
        self.assertNotIn("case14_13tap_formal_ac_gate_v2.json", runner)


if __name__ == "__main__":
    unittest.main()
