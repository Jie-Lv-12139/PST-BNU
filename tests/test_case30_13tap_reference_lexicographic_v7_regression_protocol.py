import hashlib
import json
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from experiments.run_case30_13tap_reference_lexicographic_v7_regression import (
    _SelectionRecorder,
    _regression_gate,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/"
    "case30_13tap_reference_lexicographic_v7_regression_preregistration.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_blob_sha256(commit: str, path: str) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
    )
    return hashlib.sha256(blob).hexdigest()


class Case30ReferenceLexicographicV7RegressionProtocolTests(
    unittest.TestCase
):
    def test_protocol_runner_and_inputs_are_hash_locked(self):
        registration = json.loads(REGISTRATION.read_text())

        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_REGRESSION",
        )
        self.assertEqual(
            _sha256(ROOT / registration["runner"]["path"]),
            registration["runner"]["sha256"],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(
                _git_blob_sha256(
                    registration["frozen_code_commit"],
                    item["path"],
                ),
                item["sha256"],
                item["path"],
            )
        self.assertFalse(
            registration["post_result_authority"][
                "formal_run_authorized"
            ]
        )

    def test_selection_observer_returns_same_object(self):
        recorder = _SelectionRecorder()
        selection = SimpleNamespace(status="PASS")
        recorder._original = lambda *args, **kwargs: selection
        kwargs = {
            "reference_id": "current_master",
            "selection_order": "reference_dual_feasible",
            "y_anchor": (1.0, 0.0),
            "y_reference": (0.0, 1.0),
        }

        with patch(
            "experiments.run_case30_13tap_reference_lexicographic_v7_regression.asdict",
            return_value={"status": "PASS"},
        ):
            returned = recorder.select(object(), object(), **kwargs)

        self.assertIs(returned, selection)
        self.assertEqual(recorder.records()[0]["selection"]["status"], "PASS")

    def test_regression_gate_requires_four_certified_selections(self):
        registration = {
            "success_gate": {
                "required_reference_rounds": 2,
                "selection_call_count": 4,
                "selection_calls_per_reference_id": {
                    "current_master": 2,
                    "product_simplex_core": 2,
                },
            }
        }
        summary = {
            "partition_reference_round_count": 2,
            "partition_reference_failure_count": 0,
            "partition_reference_selection_failure_count": 0,
            "partition_reference_selection_fallback_count": 0,
            "partition_reference_selection_recovery_failure_count": 0,
            "missing_dual_leaf_count": 0,
            "missing_dual_row_count": 0,
            "strict_luo_status": "PASS",
            "integrated_kocuk_luo_status": "PASS",
            "active_path_materialized_tap_vectors": False,
            "active_path_uses_exhaustive_truth": False,
        }
        certificate = {
            "status": "PASS",
            "failure_reason": None,
            "selection_order": "reference_dual_feasible",
            "reference_first_solver_status": "optimal",
            "min_linf_solver_status": "optimal_inaccurate",
            "reference_first_support": 1.0,
            "reference_support_floor": 0.999,
            "secondary_objective_fallback": False,
            "fallback_recovery_attempted": False,
        }
        records = tuple(
            {
                "reference_id": reference_id,
                "selection": certificate,
            }
            for reference_id in (
                "current_master",
                "product_simplex_core",
                "current_master",
                "product_simplex_core",
            )
        )

        status, gate = _regression_gate(
            summary,
            records,
            registration,
        )
        self.assertEqual(status, "V7_REFERENCE_REGRESSION_PASS")
        self.assertTrue(gate["selection_certificates_pass"])

        failed_records = (
            *records[:-1],
            {
                "reference_id": "product_simplex_core",
                "selection": {**certificate, "status": "PARTIAL"},
            },
        )
        status, gate = _regression_gate(
            summary,
            failed_records,
            registration,
        )
        self.assertEqual(status, "V7_REFERENCE_REGRESSION_NO_GO")
        self.assertFalse(gate["selection_certificates_pass"])


if __name__ == "__main__":
    unittest.main()
