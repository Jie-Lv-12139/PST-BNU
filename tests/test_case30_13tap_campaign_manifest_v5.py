import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = (
    ROOT / "results/experiments/case30_13tap_campaign_manifest_v5.json"
)
MANIFEST_SHA256 = (
    ROOT / "results/experiments/case30_13tap_campaign_manifest_v5.sha256"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30CampaignManifestV5Tests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def test_all_cited_evidence_is_hash_locked(self):
        declared_hash, declared_path = (
            MANIFEST_SHA256.read_text(encoding="utf-8").strip().split()
        )
        self.assertEqual(declared_path, str(MANIFEST.relative_to(ROOT)))
        self.assertEqual(_sha256(MANIFEST), declared_hash)
        self.assertEqual(
            _sha256(ROOT / self.record["supersedes"]["path"]),
            self.record["supersedes"]["sha256"],
        )
        for source in self.record["theory_sources"]:
            self.assertEqual(
                _sha256(ROOT / source["path"]),
                source["sha256"],
                source["path"],
            )
        for entry in self.record["theory_mechanism_audit"].values():
            if isinstance(entry, dict) and "artifact" in entry:
                self.assertEqual(
                    _sha256(ROOT / entry["artifact"]),
                    entry["sha256"],
                    entry["artifact"],
                )
        for candidate in self.record["candidate_network_audit"]:
            for key, value in candidate.items():
                if not key.endswith("_artifact"):
                    continue
                sha_key = key.removesuffix("_artifact") + "_sha256"
                self.assertEqual(
                    _sha256(ROOT / value),
                    candidate[sha_key],
                    value,
                )

    def test_realistic_pst_and_materiality_gates_are_unchanged(self):
        physical = self.record["physical_protocol"]
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["tap_indices"], list(range(-6, 7)))
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertEqual(physical["direct_tap_cost"], 0.0)
        self.assertTrue(physical["near_zero_closure_forbidden"])
        self.assertEqual(physical["minimum_absolute_tap_index"], 4)
        self.assertEqual(physical["minimum_original_ac_improvement"], 0.05)
        self.assertEqual(physical["maximum_formal_relative_gap"], 0.01)
        self.assertEqual(physical["minimum_improvement_to_gap_ratio"], 5.0)

    def test_no_fractional_order_is_hidden_beyond_the_two_pst_limit(self):
        audit = self.record["theory_mechanism_audit"][
            "maximum_strict_fractional_reanchor_order_for_two_psts"
        ]
        self.assertEqual(audit["pst_block_count"], 2)
        self.assertEqual(audit["levels_per_block"], 13)
        self.assertEqual(audit["maximum_nonenumerative_order"], 1)
        self.assertEqual(audit["expected_strict_fractional_rows"], 27)
        self.assertEqual(audit["observed_strict_fractional_rows"], 27)
        self.assertIn("13*13=169", audit["order_two_consequence"])

    def test_full_luo_parametric_oracle_is_not_falsely_claimed(self):
        algorithm = self.record["theory_mechanism_audit"][
            "luo_algorithms_3_and_4_pure_cutting_plane_oracle"
        ]
        self.assertEqual(
            algorithm["status"],
            "NOT_A_CURRENT_CONTINUATION_REQUIRES_A_NEW_METHOD",
        )
        self.assertFalse(algorithm["implemented_or_claimed_in_this_campaign"])
        self.assertEqual(len(algorithm["eligibility_requirements"]), 4)

    def test_independent_networks_fail_realism_value_or_release_gates(self):
        candidates = {
            item["candidate"]: item
            for item in self.record["candidate_network_audit"]
        }
        case14 = candidates["case14_four_pst_thirteen_position_formal"]
        self.assertEqual(case14["m_selected_tap"], [0, 0, 0, 0])
        self.assertGreater(case14["m_relative_gap"], 0.01)
        self.assertTrue(case14["failed_value_gate"])

        case57 = candidates["case57_two_pst_thirteen_position"]
        self.assertEqual(case57["physical_step_degrees"], 2.5)
        self.assertFalse(case57["formal_m_authorized"])

        case118 = candidates["case118_four_pst_thirteen_position_legacy"]
        self.assertEqual(case118["physical_step_degrees"], 1.0)
        self.assertLess(
            case118["incumbent_improvement"],
            self.record["physical_protocol"][
                "minimum_original_ac_improvement"
            ],
        )

    def test_campaign_and_case_remain_incomplete_with_no_legal_queue_item(self):
        self.assertFalse(self.record["project_or_case_complete"])
        self.assertEqual(
            self.record["publication_claim"],
            "PARTIAL_NO_GO_NOT_CASE_CLOSURE",
        )
        self.assertEqual(
            self.record["final_gate_matrix"]["case_closure"],
            "FAIL",
        )
        self.assertEqual(
            self.record["final_gate_matrix"]["project_completion"],
            "FAIL",
        )
        self.assertFalse(
            self.record["queue_adjudication"][
                "remaining_registered_high_value_task"
            ]
        )
        self.assertFalse(
            self.record["next_scientifically_eligible_work"][
                "currently_frozen_input_or_implementation_available"
            ]
        )

    def test_under_twelve_hour_exception_is_a_blocker_not_completion_claim(self):
        stop = self.record["campaign_stop"]
        self.assertTrue(stop["minimum_12_hour_exception_used"])
        self.assertEqual(
            stop["exception_type"],
            "REPRODUCED_AND_REPOSITORY_AUDITED_TRUE_BLOCKERS",
        )
        self.assertTrue(stop["no_open_ended_tuning_or_factor_search"])
        self.assertTrue(stop["no_compute_burn_to_fill_time"])
        self.assertTrue(stop["not_a_completion_claim"])


if __name__ == "__main__":
    unittest.main()
