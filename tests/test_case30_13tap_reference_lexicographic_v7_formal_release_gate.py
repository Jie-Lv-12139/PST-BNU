import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GATE = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_formal_release_gate.json"
)


class Case30ReferenceLexicographicV7FormalReleaseGateTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(GATE.read_text())

    def test_gate_releases_only_formal_protocol_freeze(self):
        self.assertEqual(
            self.record["status"],
            "FORMAL_PROTOCOL_FREEZE_AUTHORIZED",
        )
        authority = self.record["authority"]
        self.assertTrue(authority["formal_protocol_freeze_authorized"])
        self.assertFalse(authority["unfrozen_formal_run_authorized"])
        self.assertFalse(authority["case_closure_claimed"])
        self.assertFalse(authority["project_completion_claimed"])

    def test_gate_exposes_no_regression_optimization_state(self):
        firewall = self.record["information_firewall"]
        self.assertTrue(firewall["formal_wrapper_may_read_this_gate"])
        self.assertFalse(
            firewall["formal_master_may_read_regression_result"]
        )
        self.assertFalse(
            firewall[
                "formal_master_may_read_regression_taps_bounds_cuts_or_state"
            ]
        )
        self.assertFalse(
            firewall["gate_contains_regression_taps_bounds_cuts_or_state"]
        )
        forbidden_keys = {
            "tap_vector",
            "best_tap_vector",
            "lower_bound",
            "upper_bound",
            "relative_gap",
            "cuts",
            "checkpoint",
            "selection_records",
        }

        def keys(value):
            if isinstance(value, dict):
                return set(value) | {
                    child
                    for item in value.values()
                    for child in keys(item)
                }
            if isinstance(value, list):
                return {
                    child
                    for item in value
                    for child in keys(item)
                }
            return set()

        self.assertTrue(forbidden_keys.isdisjoint(keys(self.record)))


if __name__ == "__main__":
    unittest.main()
