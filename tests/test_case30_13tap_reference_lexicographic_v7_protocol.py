import hashlib
import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/"
    "case30_13tap_reference_lexicographic_v7_preregistration.json"
)

def _git_blob_sha256(commit: str, path: str) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
    )
    return hashlib.sha256(blob).hexdigest()


class Case30ReferenceLexicographicV7ProtocolTests(unittest.TestCase):
    def test_protocol_is_frozen_on_the_traced_failure(self):
        registration = json.loads(REGISTRATION.read_text())

        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_IMPLEMENTATION",
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(
                _git_blob_sha256(
                    registration["frozen_base_commit"],
                    item["path"],
                ),
                item["sha256"],
                item["path"],
            )
        self.assertEqual(
            registration["evidence_basis"]["trace_status"],
            "TRACE_COMPLETE_REPRODUCED_BLOCKER",
        )
        self.assertGreater(
            registration["evidence_basis"]["objective_gap"],
            registration["evidence_basis"][
                "repository_objective_gap_limit"
            ],
        )

    def test_registered_change_is_exact_two_phase_without_new_selector(self):
        registration = json.loads(REGISTRATION.read_text())
        change = registration["registered_change"]

        self.assertEqual(
            change["selection_order"],
            "reference_dual_feasible",
        )
        self.assertFalse(change["new_selection_order_added"])
        self.assertIn(
            "Build the unchanged dual-feasible selector without the coefficient-Linf epigraph.",
            change["phase_1"],
        )
        self.assertIn(
            "Minimize the coefficient-Linf epigraph on that certified reference-optimal face.",
            change["phase_2"],
        )
        self.assertIn(
            "secondary-objective fallback",
            change["removed_from_this_path"],
        )
        self.assertFalse(
            registration["post_result_authority"][
                "formal_rerun_authorized"
            ]
        )


if __name__ == "__main__":
    unittest.main()
