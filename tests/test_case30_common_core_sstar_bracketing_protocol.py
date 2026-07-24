import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT
    / "experiments/case30_common_core_sstar_bracketing_"
    "preregistration.json"
)
PROTOCOL_HASH = PROTOCOL.with_suffix(".sha256")


class Case30CommonCoreSStarBracketingProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(PROTOCOL.read_text(encoding="utf-8"))

    def test_protocol_and_all_frozen_input_hashes_match(self):
        recorded = PROTOCOL_HASH.read_text(encoding="utf-8").split()[0]
        actual = hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()
        self.assertEqual(recorded, actual)
        self.assertEqual(
            self.payload["status"],
            "FROZEN_BEFORE_COMMON_CORE_BRACKETING_RUN",
        )

        runner = self.payload["runner"]
        self.assertEqual(
            runner["sha256"],
            hashlib.sha256((ROOT / runner["path"]).read_bytes()).hexdigest(),
        )
        for item in self.payload["frozen_inputs"]:
            with self.subTest(path=item["path"]):
                self.assertEqual(
                    item["sha256"],
                    hashlib.sha256(
                        (ROOT / item["path"]).read_bytes()
                    ).hexdigest(),
                )

    def test_point_threshold_and_realistic_taps_are_frozen(self):
        point = self.payload["frozen_point"]
        self.assertEqual(point["pst_branch_indices"], [0, 5])
        self.assertEqual(point["tap_values"], list(range(-6, 7)))
        self.assertEqual(point["degrees_per_tap"], 2.5)
        self.assertEqual(point["challenger_tap_vector"], [5, -3])
        self.assertEqual(
            point["current_master_envelope_e"],
            6065.593761424793,
        )
        self.assertEqual(
            point["five_percent_required_threshold_t"],
            6397.165880054511,
        )
        self.assertEqual(
            point["fixed_y_spatial_lower_bound_l_sp"],
            6758.672137374275,
        )

    def test_common_core_is_weaker_and_non_enumerative(self):
        core = self.payload["common_core_definition"]
        omitted = " ".join(core["omitted_rows"])
        self.assertIn("parametric OBBT", omitted)
        self.assertIn("Kocuk EC", omitted)
        self.assertIn("AT", omitted)
        self.assertIn("cycle", omitted)
        self.assertFalse(core["fallback_allowed"])
        self.assertFalse(core["recovery_row_accepted"])
        self.assertFalse(core["penalty_tuning_allowed"])
        self.assertIn(
            "no tap-pair variable",
            core["selector_model"],
        )

    def test_claim_boundary_stops_integration_and_new_cases(self):
        stop = self.payload["success_and_stop_rules"]["stop"]
        self.assertIn("no retry", stop)
        self.assertIn("fixed-y Kocuk reconstruction", stop)
        self.assertIn("new case", stop)
        self.assertIn("algorithm integration", stop)
        self.assertTrue(
            self.payload["dominance_theorem"][
                "does_not_require_dual_zero_extension"
            ]
        )
        self.assertTrue(
            self.payload["dominance_theorem"][
                "does_not_claim_common_row_is_the_exact_optimal_partition_row"
            ]
        )
        self.assertIsNone(
            self.payload["required_ablation_fields"][
                "production_partition_cglp_support_s_old"
            ]
        )
        self.assertFalse(self.payload["case_complete"])
        self.assertFalse(self.payload["project_complete"])

    def test_preflight_is_disclosed_as_nonconfirmatory(self):
        disclosure = self.payload["preflight_disclosure"]
        self.assertTrue(
            disclosure["exploratory_preflight_observed_before_freeze"]
        )
        self.assertIn(
            "not an independent confirmatory experiment",
            disclosure["purpose"],
        )
        self.assertTrue(
            disclosure[
                "preflight_does_not_authorize_integration_or_theory_change"
            ]
        )


if __name__ == "__main__":
    unittest.main()
