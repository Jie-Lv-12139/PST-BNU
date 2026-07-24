import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results"
    / "experiments"
    / "case30_13tap_campaign_manifest_v6.json"
)
MANIFEST_HASH = MANIFEST.with_suffix(".sha256")


class Case30CampaignManifestV6Tests(unittest.TestCase):
    def test_manifest_hashes_claim_boundaries_and_queue(self):
        payload = json.loads(MANIFEST.read_text())
        actual = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
        recorded = MANIFEST_HASH.read_text().split()[0]

        self.assertEqual(recorded, actual)
        self.assertEqual(
            payload["status"],
            "PARTIAL_S_STAR_INPUT_BLOCKER__"
            "PASS_B2_THRESHOLD_NUMERICALLY_CORROBORATED__"
            "NOT_CASE_CLOSURE",
        )
        self.assertFalse(payload["project_or_case_complete"])
        self.assertIsNone(
            payload["certified_optimal_separation"][
                "case30_frozen_point"
            ]["S_star_lower"]
        )
        self.assertTrue(
            payload["diagnostic_tree_adjudication"][
                "B2_global_lower_bound_at_least_target"
            ]
        )
        self.assertFalse(
            payload["diagnostic_tree_adjudication"][
                "new_cut_family_authorized"
            ]
        )
        self.assertFalse(
            payload["formal_information_firewall"][
                "unused_14p70_holdout_read_or_executed"
            ]
        )
        self.assertFalse(
            payload["queue_adjudication"][
                "remaining_registered_high_value_task"
            ]
        )
        self.assertTrue(
            payload["campaign_stop"]["minimum_12_hour_exception_used"]
        )

        references = [
            payload["supersedes"],
            *payload["theory_sources"],
            payload["certified_optimal_separation"]["case5_ablation"],
            payload["certified_optimal_separation"][
                "phase_identity_correction"
            ],
            payload["certified_optimal_separation"][
                "partition_recovery_audit"
            ],
            payload["independent_b2_global_lower_bound"][
                "first_protocol"
            ],
            payload["independent_b2_global_lower_bound"]["first_result"],
            payload["independent_b2_global_lower_bound"][
                "first_adjudication"
            ],
            payload["independent_b2_global_lower_bound"][
                "prelaunch_sandbox_attempt"
            ],
            payload["independent_b2_global_lower_bound"][
                "numeric_protocol"
            ],
            payload["independent_b2_global_lower_bound"]["numeric_result"],
            payload["independent_b2_global_lower_bound"][
                "combined_adjudication"
            ],
        ]
        point = payload["certified_optimal_separation"][
            "case30_frozen_point"
        ]
        references.extend((
            {
                "path": point["protocol_path"],
                "sha256": point["protocol_sha256"],
            },
            {
                "path": point["result_path"],
                "sha256": point["result_sha256"],
            },
            {
                "path": (
                    "results/experiments/"
                    "case30_13tap_b2_global_lb_diagnostic_v1.gurobi.log"
                ),
                "sha256": payload[
                    "independent_b2_global_lower_bound"
                ]["first_result"]["solver_log_sha256"],
            },
            {
                "path": (
                    "results/experiments/"
                    "case30_13tap_b2_global_lb_diagnostic_v1."
                    "checkpoint.json"
                ),
                "sha256": payload[
                    "independent_b2_global_lower_bound"
                ]["first_result"]["checkpoint_sha256"],
            },
            {
                "path": (
                    "results/experiments/"
                    "case30_13tap_b2_numeric_robustness_v1.gurobi.log"
                ),
                "sha256": payload[
                    "independent_b2_global_lower_bound"
                ]["numeric_result"]["solver_log_sha256"],
            },
            {
                "path": (
                    "results/experiments/"
                    "case30_13tap_b2_numeric_robustness_v1."
                    "checkpoint.json"
                ),
                "sha256": payload[
                    "independent_b2_global_lower_bound"
                ]["numeric_result"]["checkpoint_sha256"],
            },
        ))
        for reference in references:
            with self.subTest(path=reference["path"]):
                path = ROOT / reference["path"]
                self.assertEqual(
                    reference["sha256"],
                    hashlib.sha256(path.read_bytes()).hexdigest(),
                )

        first = payload["independent_b2_global_lower_bound"][
            "first_result"
        ]
        numeric = payload["independent_b2_global_lower_bound"][
            "numeric_result"
        ]
        self.assertEqual(
            first["model_fingerprint"],
            numeric["model_fingerprint"],
        )
        self.assertEqual(
            first["parametric_obbt_rows"],
            numeric["parametric_obbt_rows"],
        )
        self.assertGreater(first["lower_bound"], 6397.165880054511)
        self.assertGreater(numeric["lower_bound"], 6397.165880054511)
        self.assertEqual(numeric["full_comparator_status"], "PARTIAL")


if __name__ == "__main__":
    unittest.main()
