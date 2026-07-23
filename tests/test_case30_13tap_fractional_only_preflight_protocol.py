import hashlib
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from experiments.case30_fractional_only_preflight_gate import (
    evaluate_fractional_only_gate,
)
from experiments.run_case30_13tap_dual_recipient_reference_lexicographic_v7_formal import (
    _formal_scenario_set,
)
from experiments.run_case30_13tap_fractional_only_preflight import (
    _SelectorCounter,
    _run_m,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_fractional_only_preflight_"
    "preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments/run_case30_13tap_fractional_only_preflight.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_blob_sha256(commit: str, path: str) -> str:
    blob = subprocess.check_output(
        ["git", "show", f"{commit}:{path}"],
        cwd=ROOT,
    )
    return hashlib.sha256(blob).hexdigest()


def _passing_summary():
    return {
        "strict_luo_status": "PASS",
        "integrated_kocuk_luo_status": "PASS",
        "lower_bound": 7000.0,
        "upper_bound": 7200.0,
        "relative_gap": 0.0278,
        "best_tap_vector": [4, 0],
        "iterations": [{}] * 12,
        "partition_reference_round_count": 6,
        "partition_reference_failure_count": 0,
        "partition_reference_selection_failure_count": 0,
        "partition_reference_selection_fallback_count": 0,
        "partition_reference_selection_recovery_attempted_count": 0,
        "partition_reference_selection_recovery_failure_count": 0,
        "partition_fractional_reanchor_master_cut_count": 24,
        "partition_baseline_master_cut_count": 6,
        "partition_pareto_master_cut_count": 0,
        "partition_reanchor_solver_recovery_attempt_count": 0,
        "partition_reanchor_solver_recovered_cut_count": 0,
        "partition_reanchor_solver_recovery_failure_count": 0,
        "missing_dual_leaf_count": 0,
        "cut_backing_missing_dual_leaf_count": 0,
        "missing_dual_row_count": 0,
        "max_cglp_certificate_residual": 1e-9,
        "final_master_status": "optimal",
        "final_master_max_cut_violation": 1e-9,
        "leaf_parametric_solver_failure_count": 0,
        "leaf_parametric_certificate_failure_count": 0,
        "leaf_parametric_time_limit_count": 0,
        "scenario_parallel_worker_failure_count": 0,
        "full_oracle_and_reference_tap_fraction": 0.1,
        "active_path_materialized_tap_vectors": False,
        "active_path_uses_exhaustive_truth": False,
        "tap_cost_total": 0.0,
    }


def _ac(tap, objective):
    return {
        "tap_vector": list(tap),
        "physical_status": "PASS",
        "objective": float(objective),
        "relative_gap": 0.005,
        "max_power_balance_residual_mva": 1e-8,
        "max_limit_violation": 1e-8,
    }


class Case30FractionalOnlyPreflightProtocolTests(unittest.TestCase):
    def setUp(self):
        self.registration = json.loads(REGISTRATION.read_text())

    def test_protocol_hash_locks_runner_gate_and_preexisting_inputs(self):
        registration = self.registration
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_FRACTIONAL_PREFLIGHT",
        )
        self.assertEqual(
            _sha256(ROOT / registration["runner"]["path"]),
            registration["runner"]["sha256"],
        )
        self.assertEqual(
            _sha256(ROOT / registration["gate_module"]["path"]),
            registration["gate_module"]["sha256"],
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

    def test_sanitized_development_factor_rebuilds_exactly(self):
        source = self.registration["scenario_source"]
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

    def test_solver_invocation_is_fractional_without_certificate(self):
        config = self.registration["m_configuration"]
        sentinel = object()
        with patch(
            "experiments.run_case30_13tap_fractional_only_preflight."
            "solve_matpower_luo_decomposition",
            return_value=sentinel,
        ) as solve:
            self.assertIs(_run_m(object(), object(), config), sentinel)
        kwargs = solve.call_args.kwargs
        self.assertEqual(kwargs["partition_reference_max_rounds"], 6)
        self.assertEqual(kwargs["partition_transfer_mode"], "fractional")
        self.assertEqual(kwargs["fractional_reanchor_interaction_order"], 1)
        self.assertFalse(kwargs["require_branching_certificate"])
        self.assertEqual(kwargs["initial_tap_vector"], (0, 0))
        self.assertTrue(kwargs["use_leaf_parametric_cuts"])

    def test_identity_observer_counts_without_changing_return_value(self):
        sentinel = object()
        with patch(
            "experiments.run_case30_13tap_fractional_only_preflight."
            "perspective.select_conic_kkt_reference_cut",
            return_value=sentinel,
        ):
            counter = _SelectorCounter()
            self.assertIs(counter("row"), sentinel)
            self.assertEqual(counter.count, 1)

    def test_budget_realistic_pst_and_decision_thresholds_are_frozen(self):
        registration = self.registration
        config = registration["m_configuration"]
        source = registration["scenario_source"]
        gate = registration["success_gate"]
        self.assertEqual(config["max_iterations"], 20)
        self.assertEqual(config["max_wall_seconds"], 1800.0)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(source["tap_values"], list(range(-6, 7)))
        self.assertEqual(source["step_degrees"], 2.5)
        self.assertEqual(source["direct_tap_cost"], 0.0)
        self.assertEqual(gate["maximum_relative_gap"], 0.05)
        self.assertEqual(gate["far_tap_minimum_index"], 4)
        self.assertEqual(gate["minimum_ac_improvement"], 0.05)
        self.assertEqual(gate["minimum_benefit_to_gap_ratio"], 2.0)

    def test_runtime_does_not_load_results_or_unused_holdout(self):
        source = RUNNER.read_text()
        for forbidden in (
            "baseline_only_strict_luo_preflight_v1.json",
            "later_round_trace_v1.json",
            "reference_lexicographic_v7_formal_v1.json",
            "74b75b4af8703cae5ff1fa699b1d63fa455f49332a803e52ec8146a43f2911e1",
        ):
            self.assertNotIn(forbidden, source)
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["runtime_loads_prior_result"])
        self.assertFalse(firewall["runtime_loads_unused_holdout"])

    def test_gate_requires_fractional_rows_and_zero_selector_calls(self):
        summary = _passing_summary()
        zero = _ac((0, 0), 8400.0)
        selected = _ac((4, 0), 7000.0)
        gate = evaluate_fractional_only_gate(
            summary,
            zero,
            selected,
            self.registration,
            selector_call_count=0,
        )
        self.assertEqual(
            gate["status"],
            "GO_TO_UNUSED_14P70_HOLDOUT_FREEZE",
        )
        self.assertTrue(all(gate["gates"].values()))

        gate = evaluate_fractional_only_gate(
            summary,
            zero,
            selected,
            self.registration,
            selector_call_count=1,
        )
        self.assertEqual(
            gate["status"],
            "FRACTIONAL_ONLY_PREFLIGHT_NO_GO",
        )
        self.assertFalse(gate["gates"]["pareto_selector_never_called"])

        summary["relative_gap"] = 0.06
        gate = evaluate_fractional_only_gate(
            summary,
            zero,
            selected,
            self.registration,
            selector_call_count=0,
        )
        self.assertFalse(gate["gates"]["gap_at_most_preflight_limit"])


if __name__ == "__main__":
    unittest.main()
