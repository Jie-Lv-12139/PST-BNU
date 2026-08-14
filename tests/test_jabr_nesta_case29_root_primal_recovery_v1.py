import hashlib
import importlib.util
import json
import math
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "experiments/run_jabr_nesta_case29_root_primal_recovery_v1.py"
REGISTRATION = (
    ROOT
    / "experiments/jabr_nesta_case29_root_primal_recovery_v1_preregistration.json"
)
FORMAL_RESULT = (
    ROOT / "results/experiments/jabr_nesta_case29_root_primal_recovery_v1.json"
)


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JabrCase29RootPrimalRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = _load(RUNNER, "jabr_case29_root_primal_recovery")
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.formal = json.loads(FORMAL_RESULT.read_text(encoding="utf-8"))

    def test_registration_freezes_post_diagnosis_claim_boundary(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_AFTER_DIAGNOSIS_BEFORE_EXECUTION",
        )
        self.assertIn("POST_DIAGNOSIS", self.registration["classification"])
        self.assertFalse(self.registration["truth_firewall"]["runner_reads_miqcp_result"])
        self.assertFalse(
            self.registration["truth_firewall"]["runner_reads_prior_case29_result"]
        )
        self.assertTrue(
            self.registration["truth_firewall"][
                "candidate_depends_only_on_current_continuous_root"
            ]
        )

    def test_every_frozen_source_and_input_hash_matches(self):
        for source in self.registration["frozen_inputs"]:
            self.assertEqual(_sha256(ROOT / source["path"]), source["sha256"])
        for relative, expected in self.registration["source_hashes"].items():
            self.assertEqual(_sha256(ROOT / relative), expected)

    def test_global_bound_uses_best_certified_all_configuration_source(self):
        class Root:
            status = "PASS_CERTIFIED_JOINT_ROOT"
            certified_lower_bound = 100.0

        class Master:
            certified_best_bound = 101.5

        value, source = self.runner._select_global_lower_bound(Root(), Master())
        self.assertEqual(value, 101.5)
        self.assertEqual(source, "certified_joint_misocp_best_bound")

    def test_global_bound_falls_back_to_root_after_invalid_master_primal(self):
        class Root:
            status = "PASS_CERTIFIED_JOINT_ROOT"
            certified_lower_bound = 100.0

        class Master:
            certified_best_bound = float("-inf")

        value, source = self.runner._select_global_lower_bound(Root(), Master())
        self.assertEqual(value, 100.0)
        self.assertEqual(source, "certified_joint_root")

    def test_original_ac_gate_requires_status_residual_and_limits(self):
        gates = self.registration["validity_gates"]

        class Good:
            status = "TIME_LIMIT_WITH_SOLUTION"
            objective = 123.0
            max_power_balance_residual_mva = 1e-9
            max_limit_violation = 0.0

        class Bad(Good):
            max_power_balance_residual_mva = 1e-3

        self.assertTrue(self.runner._physical_original_ac(Good(), gates))
        self.assertFalse(self.runner._physical_original_ac(Bad(), gates))
        self.assertTrue(math.isfinite(Good.objective))

    def test_runner_contains_no_results_artifact_dependency(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn("results/experiments", source)
        self.assertNotIn("joint_miqcp", source)

    def test_formal_result_closes_complete_method_chain(self):
        self.assertEqual(
            self.formal["status"], "PASS_CASE29_COMPLETE_METHOD_M_CHAIN"
        )
        self.assertEqual(self.formal["profile"], "formal")
        self.assertTrue(all(self.formal["checks"].values()))
        self.assertEqual(
            self.formal["candidate"]["source"],
            "deterministic_rank1_continuous_joint_root_rounding",
        )
        self.assertEqual(
            self.formal["joint_misocp"]["initial_selector_tap_used"],
            self.formal["candidate"]["selector_tap"],
        )

    def test_formal_bound_only_master_is_paired_with_independent_ac(self):
        self.assertEqual(
            self.formal["joint_misocp"]["status"],
            "PARTIAL_MISOCP_BOUND_ONLY",
        )
        self.assertEqual(self.formal["joint_misocp"]["solution_count"], 0)
        self.assertEqual(
            self.formal["certificate"]["source"],
            "certified_joint_misocp_best_bound",
        )
        self.assertAlmostEqual(
            self.formal["certificate"]["global_lower_bound"],
            self.formal["joint_misocp"]["certified_best_bound"],
        )
        self.assertLess(self.formal["certificate"]["relative_gap"], 0.0006)
        self.assertLessEqual(
            self.formal["independent_original_ac"][
                "max_power_balance_residual_mva"
            ],
            1e-7,
        )
        self.assertLessEqual(
            self.formal["independent_original_ac"]["max_limit_violation"],
            1e-7,
        )

    def test_formal_artifact_provenance_and_markdown_hash(self):
        self.assertEqual(
            self.formal["registration"]["sha256"], _sha256(REGISTRATION)
        )
        report = FORMAL_RESULT.with_suffix(".md").read_text(encoding="utf-8")
        self.assertIn(_sha256(FORMAL_RESULT), report)
        self.assertIn("post-diagnosis repair experiment", report)
        self.assertIn("0.056046197%", report)


if __name__ == "__main__":
    unittest.main()
