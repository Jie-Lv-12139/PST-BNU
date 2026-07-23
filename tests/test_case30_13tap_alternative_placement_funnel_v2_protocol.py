import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_alternative_placement_funnel_v2_preregistration.json"
)
SIDECAR = REGISTRATION.with_suffix(".sha256")
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_alternative_placement_funnel_v2_execution_amendment.json"
)
AMENDMENT_SIDECAR = AMENDMENT.with_suffix(".sha256")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30AlternativePlacementFunnelV2ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
        cls.v1_registration = json.loads(
            (
                ROOT / cls.registration["v1_provenance"]["preregistration_path"]
            ).read_text(encoding="utf-8")
        )
        cls.v1_result = json.loads(
            (
                ROOT / cls.registration["v1_provenance"]["result_path"]
            ).read_text(encoding="utf-8")
        )

    def test_registration_runner_and_inputs_are_frozen(self):
        registration = self.registration
        self.assertEqual(registration["status"], "FROZEN_BEFORE_EXECUTION")
        self.assertEqual(
            _sha256(REGISTRATION),
            SIDECAR.read_text(encoding="utf-8").split()[0],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(_sha256(ROOT / item["path"]), item["sha256"])
        amendment = self.amendment
        self.assertEqual(
            amendment["base_preregistration_sha256"], _sha256(REGISTRATION)
        )
        self.assertEqual(
            _sha256(AMENDMENT),
            AMENDMENT_SIDECAR.read_text(encoding="utf-8").split()[0],
        )
        self.assertEqual(
            registration["runner"]["sha256"],
            amendment["failed_invocation"]["runner_sha256"],
        )
        self.assertFalse(amendment["failed_invocation"]["solver_started"])
        self.assertFalse(
            amendment["failed_invocation"]["output_artifact_created"]
        )
        self.assertEqual(
            _sha256(ROOT / amendment["corrected_runner_path"]),
            amendment["corrected_runner_sha256"],
        )

    def test_continuation_uses_only_the_unused_third_ac_confirmed_candidate(self):
        candidate = self.registration["continuation_candidate"]
        self.assertEqual(candidate["pst_branch_indices"], [0, 5])
        self.assertEqual(candidate["v1_ac_rank_zero_based"], 2)
        confirmed = self.v1_result["ac_screen"]["confirmed_candidates"]
        self.assertEqual(confirmed[2]["pst_branch_indices"], [0, 5])
        self.assertTrue(confirmed[2]["ac_gate_pass"])
        self.assertGreater(confirmed[2]["confirmed_relative_improvement"], 0.18)
        prior = {
            tuple(row["pst_branch_indices"])
            for row in self.v1_result["reference_preflights"]
        }
        self.assertNotIn((0, 5), prior)
        self.assertEqual(prior, {(0, 2), (0, 4)})

    def test_v2_does_not_relax_or_extend_the_v1_preflight(self):
        self.assertEqual(
            self.registration["unchanged_reference_preflight"],
            self.v1_registration["reference_preflight"],
        )
        acceptance = self.registration["scientific_acceptance"]
        self.assertTrue(acceptance["no_gate_relaxation_from_v1"])
        self.assertEqual(
            acceptance["hard_gates"],
            [
                "six_reference_rounds",
                "zero_partition_reference_failures",
                "zero_leaf_parametric_time_limits",
                "positive_fractional_rows",
                "zero_scenario_worker_failures",
                "combined_access_at_most_50_percent",
            ],
        )
        self.assertTrue(
            self.registration["stopping_rule"]["no_more_time_or_candidate_expansion"]
        )

    def test_formal_scope_remains_firewalled_and_unopened(self):
        self.assertEqual(self.v1_result["screen_result"], "NO_GO")
        self.assertIsNone(self.v1_result["selected_formal_input"])
        firewall = self.registration["information_firewall"]
        forbidden = " ".join(firewall["preflight_may_not_read"])
        self.assertIn("V1 M-selected taps or bounds", forbidden)
        self.assertIn("V1 preflight cuts or master points", forbidden)
        self.assertIn("formal holdout truth", forbidden)
        self.assertEqual(
            self.registration["unchanged_physics"][
                "formal_holdout_factor_sha256"
            ],
            "1ce625507dfc8f9a65e20c8559e0fab12615a3453cd42d94000cc19aa78ae039",
        )


if __name__ == "__main__":
    unittest.main()
