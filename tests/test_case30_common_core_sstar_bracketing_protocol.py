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
RESULT = (
    ROOT
    / "results/experiments/case30_common_core_sstar_bracketing_v1.json"
)
RESULT_HASH = RESULT.with_suffix(".sha256")
CHECKPOINT = RESULT.with_suffix(".checkpoint.json")
CHECKPOINT_HASH = RESULT.with_suffix(".checkpoint.sha256")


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

    def test_archived_result_hashes_and_checkpoint_match(self):
        payload = json.loads(RESULT.read_text(encoding="utf-8"))
        checkpoint = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        result_sha = hashlib.sha256(RESULT.read_bytes()).hexdigest()
        checkpoint_sha = hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest()

        self.assertEqual(
            RESULT_HASH.read_text(encoding="utf-8").split()[0],
            result_sha,
        )
        self.assertEqual(
            CHECKPOINT_HASH.read_text(encoding="utf-8").split()[0],
            checkpoint_sha,
        )
        self.assertEqual(checkpoint["status"], "FINISHED")
        self.assertEqual(checkpoint["output_sha256"], result_sha)
        self.assertEqual(
            payload["protocol"]["sha256"],
            hashlib.sha256(PROTOCOL.read_bytes()).hexdigest(),
        )

    def test_archived_result_is_partial_with_certified_bracket(self):
        payload = json.loads(RESULT.read_text(encoding="utf-8"))
        ablation = payload["required_ablation"]
        classification = payload["classification"]

        self.assertEqual(
            payload["status"],
            (
                "PARTIAL_NUMERICAL_BLOCKER_"
                "S_STAR_INTERVAL_STRADDLES_TARGET"
            ),
        )
        self.assertIsNone(
            ablation["production_partition_cglp_support_s_old"]
        )
        self.assertIsNone(
            ablation["certified_lift_vs_s_old_lower_bound"]
        )
        self.assertIsNone(
            ablation["certified_lift_vs_s_old_upper_bound"]
        )
        self.assertGreater(
            ablation["s_star_lower_bound"],
            ablation["current_master_envelope_e"],
        )
        self.assertLess(
            ablation["s_star_lower_bound"],
            self.payload["frozen_point"][
                "five_percent_required_threshold_t"
            ],
        )
        self.assertGreaterEqual(
            ablation["s_star_upper_bound"],
            self.payload["frozen_point"][
                "five_percent_required_threshold_t"
            ],
        )
        self.assertTrue(
            ablation["certified_family_support_above_current_envelope"]
        )
        self.assertTrue(
            ablation["master_envelope_non_decrease_at_challenger"]
        )
        self.assertFalse(ablation["master_reoptimization_executed"])
        self.assertFalse(ablation["production_ablation_complete"])
        self.assertIsNone(
            ablation["implemented_optimal_separator_strength_increased"]
        )
        self.assertTrue(classification["interval_straddles_target"])
        self.assertFalse(classification["exact_s_star_available"])
        self.assertIsNone(
            classification["family_sufficient_at_challenger"]
        )
        self.assertIsNone(
            classification[
                "family_structurally_insufficient_at_challenger"
            ]
        )

    def test_archived_conic_certificate_passes_without_fallback(self):
        payload = json.loads(RESULT.read_text(encoding="utf-8"))
        certificate = payload["common_core_certificate"]

        self.assertTrue(certificate["certificate_pass"])
        self.assertTrue(all(certificate["residual_gate"].values()))
        self.assertTrue(certificate["globally_valid_all_y"])
        self.assertEqual(
            certificate["selection_order"],
            "reference_dual_feasible",
        )
        self.assertFalse(certificate["secondary_objective_fallback"])
        self.assertFalse(certificate["fallback_recovery_attempted"])
        self.assertFalse(certificate["fallback_recovery_succeeded"])
        self.assertLessEqual(
            certificate["stationarity_scaled_residual"],
            self.payload["numerical_protocol"][
                "scaled_residual_tolerance"
            ],
        )
        self.assertLessEqual(
            certificate["cone_scaled_residual"],
            self.payload["numerical_protocol"][
                "scaled_residual_tolerance"
            ],
        )
        self.assertLessEqual(
            certificate["source_weak_duality_residual"],
            self.payload["numerical_protocol"][
                "weak_duality_tolerance"
            ],
        )
        self.assertEqual(len(certificate["coefficients"]), 26)
        self.assertEqual(sum(certificate["anchor"]), 2.0)

    def test_archived_execution_respects_every_stop_boundary(self):
        payload = json.loads(RESULT.read_text(encoding="utf-8"))
        execution = payload["solver_execution"]
        classification = payload["classification"]

        self.assertTrue(
            execution[
                "common_core_complete_recourse_solve_launched"
            ]
        )
        self.assertTrue(
            execution["reference_first_conic_dual_selection_launched"]
        )
        for key in (
            "fixed_y_kocuk_rerun_launched",
            "inherited_partition_reconstruction_launched",
            "ordinary_inherited_partition_cglp_launched",
            "b2_launched",
            "new_case_launched",
            "tap_cartesian_product_materialized",
        ):
            with self.subTest(key=key):
                self.assertFalse(execution[key])
        self.assertFalse(
            classification["optimal_separator_integration_authorized"]
        )
        self.assertFalse(
            classification["theory_family_change_authorized"]
        )
        self.assertFalse(
            classification["new_case_computation_authorized"]
        )
        self.assertFalse(classification["case_complete"])
        self.assertFalse(classification["project_complete"])


if __name__ == "__main__":
    unittest.main()
