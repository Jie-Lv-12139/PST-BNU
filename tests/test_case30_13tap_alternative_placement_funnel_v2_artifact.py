import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/case30_13tap_alternative_placement_funnel_v2.json"
)
EXPECTED_SHA256 = (
    "2c3061f1c611d234494a601ba65d08ddef7a62450019bb944723fdcd61d7ca07"
)


class Case30AlternativePlacementFunnelV2ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(ARTIFACT.read_text(encoding="utf-8"))

    def test_hash_locked_go_is_training_authorization_only(self):
        self.assertEqual(
            hashlib.sha256(ARTIFACT.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.payload["screen_result"], "GO_FORMAL_PREREGISTRATION"
        )
        self.assertEqual(self.payload["status"], "TRAINING_ONLY_NOT_FORMAL_CLOSURE")
        self.assertEqual(
            self.payload["preregistration_sha256"],
            "44eac69d3b4b6d9b1ffdc3703e4b20ecd74c23aec1c1c724b7bea9358f0c5e4c",
        )
        self.assertEqual(
            self.payload["execution_amendment_sha256"],
            "036cc5dfd69e437a7234750beee439835b6e31b76647549880774484944bdcb5",
        )

    def test_placement_combines_clean_reference_and_leaf_accounting(self):
        preflight = self.payload["reference_preflight"]
        diagnostics = preflight["diagnostics"]
        self.assertEqual(preflight["pst_branch_indices"], [0, 5])
        self.assertTrue(preflight["preflight_gate_pass"])
        self.assertEqual(diagnostics["benchmark_row_status"], "PASS")
        self.assertEqual(diagnostics["partition_reference_rounds"], 6)
        self.assertEqual(diagnostics["partition_reference_failures"], 0)
        self.assertEqual(diagnostics["partition_reference_selection_failures"], 0)
        self.assertEqual(diagnostics["leaf_parametric_time_limits"], 0)
        self.assertEqual(diagnostics["fractional_rows"], 27)
        self.assertEqual(diagnostics["scenario_worker_failures"], 0)
        self.assertLessEqual(diagnostics["combined_access_fraction"], 0.5)
        row = preflight["benchmark"]["rows"][0]
        self.assertEqual(row["status"], "PASS")
        self.assertEqual(row["strict_luo_status"], "PASS")
        self.assertEqual(row["integrated_kocuk_luo_status"], "PASS")
        self.assertLessEqual(row["gap_percent"], 2.0)

    def test_formal_input_is_fixed_but_far_tap_is_not_yet_demonstrated(self):
        formal = self.payload["selected_formal_input"]
        self.assertEqual(formal["selected_pst_branch_indices"], [0, 5])
        self.assertEqual(
            formal["factor_sha256"],
            "1ce625507dfc8f9a65e20c8559e0fab12615a3453cd42d94000cc19aa78ae039",
        )
        preflight_tap = self.payload["reference_preflight"]["benchmark"]["rows"][0][
            "tap_vector"
        ]
        self.assertEqual(preflight_tap, [3, 1])
        self.assertLess(max(abs(value) for value in preflight_tap), 4)


if __name__ == "__main__":
    unittest.main()
