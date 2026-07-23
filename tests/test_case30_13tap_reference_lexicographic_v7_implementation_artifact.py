import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = (
    ROOT
    / "results/experiments/"
    "case30_13tap_reference_lexicographic_v7_implementation_gate.json"
)


def _git_blob_sha256(commit: str, path: str) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
    )
    return hashlib.sha256(blob).hexdigest()


class Case30ReferenceLexicographicV7ImplementationArtifactTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(ARTIFACT.read_text())

    def test_implementation_is_pinned_to_registered_commit(self):
        implementation = self.record["implementation"]
        self.assertEqual(
            _git_blob_sha256(
                self.record["implementation_commit"],
                implementation["core_path"],
            ),
            implementation["core_sha256"],
        )
        self.assertEqual(
            self.record["status"],
            "IMPLEMENTATION_GATE_PASS_FORMAL_NOT_AUTHORIZED",
        )

    def test_registered_unit_and_solver_backed_gates_pass(self):
        gates = self.record["registered_gate_results"]
        self.assertTrue(all(gates.values()))
        tests = self.record["test_evidence"]
        self.assertEqual(tests["logical_test_count"], 102)
        self.assertEqual(tests["logical_pass_count"], 102)
        self.assertEqual(
            tests["unchanged_escalated_rerun_pass_count"],
            1,
        )

    def test_no_new_selector_fallback_or_formal_claim(self):
        implementation = self.record["implementation"]
        scientific = self.record["scientific_status"]
        self.assertFalse(implementation["new_selection_order_added"])
        self.assertFalse(
            implementation["weighted_reference_linf_objective_used"]
        )
        self.assertFalse(implementation["secondary_fallback_used"])
        self.assertFalse(implementation["certificate_tolerance_changed"])
        self.assertEqual(
            self.record["diff_scope"]["forbidden_core_files_changed"],
            [],
        )
        self.assertFalse(scientific["case30_same_factor_regression_run"])
        self.assertFalse(scientific["formal_run_authorized"])
        self.assertFalse(scientific["case_closed"])
        self.assertFalse(scientific["project_complete"])


if __name__ == "__main__":
    unittest.main()
