import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT
    / "results/experiments/case30_13tap_campaign_manifest_v7.json"
)
MANIFEST_HASH = MANIFEST.with_suffix(".sha256")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30CampaignManifestV7Tests(unittest.TestCase):
    def test_manifest_hash_inputs_claims_and_git_ledger(self):
        payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(
            MANIFEST_HASH.read_text(encoding="utf-8").split()[0],
            _sha256(MANIFEST),
        )
        self.assertEqual(
            payload["schema_version"],
            "case30_13tap_campaign_manifest_v7",
        )
        self.assertIn("PARTIAL_S_STAR", payload["status"])
        self.assertFalse(payload["project_or_case_complete"])

        superseded = payload["supersedes"]
        self.assertEqual(
            superseded["sha256"],
            _sha256(ROOT / superseded["path"]),
        )
        self.assertTrue(
            superseded[
                "all_v6_protocols_results_firewalls_and_claim_boundaries_"
                "inherited_unchanged"
            ]
        )
        for source in payload["theory_sources"]:
            with self.subTest(theory=source["path"]):
                self.assertEqual(
                    source["sha256"],
                    _sha256(ROOT / source["path"]),
                )

        bracket = payload["common_core_sstar_bracket"]
        for item in (
            bracket["protocol"],
            bracket["runner"],
            bracket["implementation"],
            bracket["result"],
        ):
            self.assertEqual(
                item["sha256"],
                _sha256(ROOT / item["path"]),
            )
        self.assertEqual(
            bracket["result"]["checkpoint_sha256"],
            _sha256(ROOT / bracket["result"]["checkpoint_path"]),
        )

        result = bracket["result"]
        self.assertIsNone(result["S_old"])
        self.assertGreater(
            result["S_star_lower"],
            result["current_master_envelope_E"],
        )
        self.assertLess(
            result["S_star_lower"],
            result["five_percent_target_T"],
        )
        self.assertGreaterEqual(
            result["S_star_upper"],
            result["five_percent_target_T"],
        )
        self.assertFalse(result["production_ablation_complete"])
        self.assertIsNone(
            result["implemented_optimal_separator_strength_increased"]
        )

        certificate = bracket["conic_certificate"]
        self.assertTrue(
            certificate["all_registered_certificate_gates_pass"]
        )
        self.assertTrue(certificate["globally_valid_all_y"])
        self.assertFalse(certificate["secondary_objective_fallback"])
        self.assertFalse(certificate["fallback_recovery_attempted"])
        self.assertFalse(certificate["fallback_recovery_succeeded"])
        self.assertEqual(
            certificate["source_weak_duality_residual"],
            0.0,
        )

        for key, value in bracket["execution_boundary"].items():
            if key == "master_reoptimization_executed":
                self.assertFalse(value)
            else:
                self.assertFalse(value)
        adjudication = payload["diagnostic_tree_adjudication"]
        self.assertTrue(
            adjudication["S_star_interval_straddles_target"]
        )
        self.assertFalse(adjudication["new_cut_family_authorized"])
        self.assertFalse(
            adjudication[
                "optimal_separator_integration_into_case30_main_loop_"
                "authorized"
            ]
        )

        boundary = payload["physical_and_encoding_boundary"]
        self.assertEqual(boundary["positions_per_pst"], 13)
        self.assertEqual(boundary["step_degrees"], 2.5)
        self.assertFalse(
            boundary["separate_delta_variable_would_strengthen"]
        )
        self.assertTrue(boundary["joint_13_by_13_selector_forbidden"])

        verification = payload["verification"]
        self.assertEqual(
            verification["relevant_regression_tests"],
            verification["relevant_regression_tests_passed"],
        )
        self.assertEqual(
            verification["final_joint_tests_including_manifest"],
            verification["final_joint_tests_passed"],
        )
        self.assertTrue(verification["manifest_integrity_test_passed"])

        for record in payload["git_commit_ledger_delta"]:
            subprocess.run(
                ["git", "cat-file", "-e", f"{record['commit']}^{{commit}}"],
                cwd=ROOT,
                check=True,
                capture_output=True,
            )

        queue = payload["queue_adjudication"]
        self.assertEqual(
            queue["remaining_registered_high_value_compute_task"],
            False,
        )
        self.assertEqual(
            payload["next_scientifically_eligible_work"]["kind"],
            "LOAD_AN_ALREADY_EXISTING_EXACT_PARTITION_SNAPSHOT_ONLY",
        )


if __name__ == "__main__":
    unittest.main()
