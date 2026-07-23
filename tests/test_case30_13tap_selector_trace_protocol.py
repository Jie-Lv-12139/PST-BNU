import hashlib
import json
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace

import clarabel
import numpy as np
from scipy import sparse

from experiments.run_case30_13tap_selector_trace import (
    _SelectorTrace,
    _trace_status,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT / "experiments/case30_13tap_selector_trace_preregistration.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_blob_sha256(commit: str, path: str) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
    )
    return hashlib.sha256(blob).hexdigest()


class Case30SelectorTraceProtocolTests(unittest.TestCase):
    def test_protocol_hashes_every_frozen_input_and_runner(self):
        registration = json.loads(REGISTRATION.read_text())

        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_TRACE",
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
                "formal_rerun_authorized"
            ]
        )

    def test_trace_wrapper_returns_unmodified_solver_result(self):
        trace = _SelectorTrace()
        matrix = sparse.eye(2, format="csc")
        selector = SimpleNamespace(
            matrix=matrix,
            rhs=np.array((1.0, 2.0)),
            cones=(clarabel.NonnegativeConeT(2),),
            dual_scales=np.array((1.0, 3.0)),
            stationarity_scales=np.array((2.0, 4.0)),
            objective_scale=5.0,
            coefficient_scale=6.0,
        )
        objective = np.array((7.0, 8.0))
        solution = SimpleNamespace(
            status="InsufficientProgress",
            iterations=11,
            solve_time=0.01,
            obj_val=3.0,
            obj_val_dual=3.0 + 1e-9,
            r_prim=1e-9,
            r_dual=2e-9,
            x=np.array((9.0, 10.0)),
        )
        captured = {}

        def fake_solve(
            actual_selector,
            actual_objective,
            *,
            deadline,
            feasibility_tolerance,
        ):
            captured["selector"] = actual_selector
            captured["objective"] = actual_objective
            captured["deadline"] = deadline
            captured["feasibility_tolerance"] = feasibility_tolerance
            return solution

        trace._original_solve = fake_solve
        trace._local.selection = {
            "selection_order": "reference_dual_feasible",
            "phases": [],
        }
        returned = trace.solve(
            selector,
            objective,
            deadline=123.0,
            feasibility_tolerance=1e-7,
        )

        self.assertIs(returned, solution)
        self.assertIs(captured["selector"], selector)
        self.assertIs(captured["objective"], objective)
        self.assertEqual(captured["deadline"], 123.0)
        self.assertEqual(captured["feasibility_tolerance"], 1e-7)
        phase = trace._local.selection["phases"][0]
        self.assertEqual(phase["phase_name"], "scaling_min_linf")
        self.assertEqual(
            phase["result"]["raw_status"],
            "InsufficientProgress",
        )
        self.assertEqual(phase["program"]["matrix_nnz"], 2)

    def test_trace_gate_requires_exact_failures_and_phase_evidence(self):
        registration = {
            "success_gate": {
                "required_reference_rounds": 2,
                "expected_failures": [
                    "current_master:scaling_min_linf_not_solved",
                    (
                        "product_simplex_core:"
                        "scaling_min_linf_not_solved"
                    ),
                ],
            }
        }
        summary = {
            "partition_reference_round_count": 2,
            "missing_dual_leaf_count": 0,
            "missing_dual_row_count": 0,
        }
        phase = {
            "program": {"matrix_nnz": 10},
            "result": {
                "raw_status": "InsufficientProgress",
                "primal_residual": 1e-7,
                "dual_residual": 1e-7,
            },
        }
        records = tuple(
            {
                "reference_id": reference_id,
                "selection": {
                    "failure_reason": "scaling_min_linf_not_solved"
                },
                "phases": [phase],
            }
            for reference_id in (
                "current_master",
                "product_simplex_core",
            )
        )

        status, gate = _trace_status(
            summary,
            records,
            registration,
        )
        self.assertEqual(status, "TRACE_COMPLETE_REPRODUCED_BLOCKER")
        self.assertTrue(gate["failed_phase_evidence_complete"])

        incomplete = tuple(
            {**record, "phases": []} for record in records
        )
        status, gate = _trace_status(
            summary,
            incomplete,
            registration,
        )
        self.assertEqual(status, "TRACE_INCOMPLETE_OR_DRIFT")
        self.assertFalse(gate["failed_phase_evidence_complete"])


if __name__ == "__main__":
    unittest.main()
