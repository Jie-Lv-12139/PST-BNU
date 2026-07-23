import hashlib
import json
import subprocess
import unittest
from pathlib import Path

from experiments.run_case30_13tap_dual_recipient_v7_later_round_trace import (
    _trace_gate,
    _v7_phase_name,
)
from experiments.run_case30_13tap_dual_recipient_reference_lexicographic_v7_formal import (
    _formal_scenario_set,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_v7_later_round_"
    "trace_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments/run_case30_13tap_dual_recipient_v7_later_round_trace.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_blob_sha256(commit: str, path: str) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
    )
    return hashlib.sha256(blob).hexdigest()


class Case30DualRecipientV7LaterRoundTraceProtocolTests(
    unittest.TestCase
):
    def setUp(self):
        self.registration = json.loads(REGISTRATION.read_text())

    def test_protocol_hash_locks_runner_and_preexisting_inputs(self):
        registration = self.registration
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_DEVELOPMENT_TRACE",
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

    def test_sanitized_source_rebuilds_the_same_factor_and_fingerprint(self):
        source = self.registration["formal_source"]
        formal = json.loads(
            (ROOT / source["preregistration_path"]).read_text()
        )
        physical = build_preregistered_physical_bundle(
            ROOT / formal["base_physical_protocol"]["path"]
        )
        _study, scenarios, _factors = _formal_scenario_set(
            physical,
            formal,
        )

        self.assertEqual(
            scenarios.scenarios[0].factor_sha256,
            source["factor_sha256"],
        )
        self.assertEqual(
            scenarios.fingerprint,
            source["optimizer_scenario_set_fingerprint"],
        )
        self.assertEqual(scenarios.role, "INTEGRATION")

    def test_trace_is_bounded_realistic_and_observational_only(self):
        registration = self.registration
        config = registration["solver_configuration"]
        source = registration["formal_source"]

        self.assertEqual(config["max_iterations"], 5)
        self.assertEqual(config["max_wall_seconds"], 1200.0)
        self.assertEqual(config["core_budget"], 4)
        self.assertFalse(config["require_branching_certificate"])
        self.assertEqual(config["initial_tap_vector"], [0, 0])
        self.assertEqual(source["tap_values"], list(range(-6, 7)))
        self.assertEqual(source["step_degrees"], 2.5)
        self.assertEqual(source["direct_tap_cost"], 0.0)
        self.assertFalse(
            registration["post_result_authority"][
                "algorithm_change_authorized"
            ]
        )
        self.assertFalse(
            registration["post_result_authority"][
                "formal_rerun_authorized"
            ]
        )

    def test_runtime_does_not_name_or_load_prior_result_artifacts(self):
        source = RUNNER.read_text()
        for forbidden in (
            "reference_lexicographic_v7_formal_v1.json",
            "reference_lexicographic_v7_formal_v1.checkpoint.json",
            "reference_lexicographic_v7_formal_v1.trajectory.csv",
            "dual_recipient_ac_funnel_v1.json",
            "dual_recipient_m_preflight_v1.json",
        ):
            self.assertNotIn(forbidden, source)
        firewall = self.registration["information_firewall"]
        self.assertFalse(
            firewall["optimizer_receives_prior_failure_reason"]
        )
        self.assertFalse(
            firewall["optimizer_receives_prior_tap_bound_gap_cut_or_state"]
        )

    def test_v7_phase_names_match_the_frozen_two_phase_program(self):
        self.assertEqual(
            _v7_phase_name("reference_dual_feasible", 0),
            "reference_primary_without_epigraph",
        )
        self.assertEqual(
            _v7_phase_name("reference_dual_feasible", 1),
            "linf_on_reference_optimal_face",
        )

    def test_gate_requires_both_later_round_failure_classes(self):
        summary = {
            "partition_reference_round_count": 4,
            "missing_dual_leaf_count": 0,
            "missing_dual_row_count": 0,
        }
        phase = {
            "program": {"matrix_nnz": 10},
            "result": {
                "raw_status": "Solved",
                "primal_residual": 1e-9,
                "dual_residual": 2e-9,
                "objective_gap": 3e-9,
            },
        }
        records = tuple(
            {
                "reference_id": reference_id,
                "selection": {"failure_reason": reason},
                "phases": [phase],
            }
            for reference_id, reason in (
                ("current_master", "reference_first_not_solved"),
                ("product_simplex_core", "dual_cone_residual"),
            )
        )

        status, gate = _trace_gate(
            summary,
            records,
            self.registration,
        )
        self.assertEqual(
            status,
            "TRACE_COMPLETE_REQUIRED_LATER_ROUND_FAILURES_REPRODUCED",
        )
        self.assertTrue(gate["required_failures_reproduced"])

        status, gate = _trace_gate(
            summary,
            records[:1],
            self.registration,
        )
        self.assertEqual(
            status,
            "TRACE_COMPLETE_DIFFERENT_LATER_ROUND_FAILURE",
        )
        self.assertFalse(gate["required_failures_reproduced"])


if __name__ == "__main__":
    unittest.main()
