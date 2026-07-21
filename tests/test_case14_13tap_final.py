import hashlib
import json
import unittest
from pathlib import Path

from pst_decomp.case14_13tap_final import (
    DEFAULT_REGISTRATION,
    ROOT,
    build_case14_final_bundle,
)
from pst_decomp.case14_congestion_protocol import (
    build_anchor_jitter_pressure_profiles,
    load_case14_network,
)


class Case14FinalProtocolTests(unittest.TestCase):
    def test_frozen_bundle_is_four_by_thirteen_and_load_only(self):
        bundle = build_case14_final_bundle(require_go=False)
        self.assertEqual(bundle.study.selector_layout.block_sizes, (13,) * 4)
        self.assertEqual(bundle.study.tap_vector_count, 28561)
        self.assertEqual(bundle.study.tap_cost((0, 0, 0, 0)), 0.0)
        self.assertEqual(bundle.scenarios.fingerprint, bundle.registration["scenarios"]["scenario_set_fingerprint"])
        self.assertEqual(len(bundle.scenarios.scenarios), 3)

    def test_held_out_formal_rows_reproduce_from_new_seed(self):
        registration = json.loads(DEFAULT_REGISTRATION.read_text(encoding="utf-8"))
        training = json.loads((
            ROOT / "results" / "experiments" /
            "case14_13tap_training_pressure_refinement_draw78_n192_v1.json"
        ).read_text(encoding="utf-8"))
        anchor = next(
            row for row in training["profiles"]
            if row["name"] == "anchor_jitter_seed2026072202_draw0100"
        )
        rows = build_anchor_jitter_pressure_profiles(
            load_case14_network(),
            anchor_factors=anchor["bus_load_multipliers"],
            seed=2026072301,
            profile_count=3,
            relative_log_sigma=0.008,
            minimum_relative_factor=0.98,
            maximum_relative_factor=1.02,
        )
        self.assertEqual(
            tuple(row.bus_load_multipliers for row in rows),
            tuple(tuple(values) for values in registration["scenarios"]["bus_load_multiplier_rows"]),
        )
        self.assertNotIn(
            tuple(anchor["bus_load_multipliers"]),
            tuple(row.bus_load_multipliers for row in rows),
        )

    def test_registration_hash_and_m_firewall_are_frozen(self):
        raw = DEFAULT_REGISTRATION.read_bytes()
        expected = (ROOT / "experiments" / "case14_13tap_final_preregistration.sha256").read_text(encoding="utf-8").split()[0]
        self.assertEqual(hashlib.sha256(raw).hexdigest(), expected)
        registration = json.loads(raw.decode("utf-8"))
        self.assertFalse(registration["frozen_invariants"]["formal_m_may_read_training_artifacts"])
        self.assertFalse(registration["frozen_invariants"]["formal_m_may_read_formal_ac_tap_or_objective_fields"])
        m_runner = (ROOT / "experiments" / "run_case14_13tap_final_m_v4.py").read_text(encoding="utf-8")
        self.assertNotIn("far_sentinel_tap_vector", m_runner)
        self.assertNotIn("case14_13tap_formal_ac_gate_v1.json", m_runner)


if __name__ == "__main__":
    unittest.main()
