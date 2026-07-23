import hashlib
import json
import subprocess
import unittest
from pathlib import Path

from experiments.run_case30_13tap_dual_recipient_reference_lexicographic_v7_formal import (
    _formal_scenario_set,
)
from experiments.run_case30_13tap_reference_lexicographic_v7_formal import (
    _scientific_gate,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/"
    "case30_13tap_dual_recipient_reference_lexicographic_v7_formal_"
    "preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments/"
    "run_case30_13tap_dual_recipient_reference_lexicographic_v7_formal.py"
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
        "status": "PASS",
        "strict_luo_status": "PASS",
        "integrated_kocuk_luo_status": "PASS",
        "branching_certificate_status": "PASS",
        "branching_certificate_solved_nodes": 3,
        "lower_bound": 99.1,
        "upper_bound": 100.0,
        "relative_gap": 0.009,
        "best_tap_vector": [4, 0],
        "partition_reference_round_count": 6,
        "partition_reference_failure_count": 0,
        "partition_reference_selection_failure_count": 0,
        "partition_reference_selection_fallback_count": 0,
        "partition_reference_selection_recovery_attempted_count": 0,
        "partition_reference_selection_recovery_failure_count": 0,
        "missing_dual_leaf_count": 0,
        "cut_backing_missing_dual_leaf_count": 0,
        "missing_dual_row_count": 0,
        "max_cglp_certificate_residual": 1e-9,
        "final_master_status": "optimal",
        "final_master_max_cut_violation": 1e-9,
        "leaf_parametric_solver_failure_count": 0,
        "leaf_parametric_certificate_failure_count": 0,
        "leaf_parametric_time_limit_count": 0,
        "partition_fractional_reanchor_master_cut_count": 1,
        "scenario_parallel_worker_failure_count": 0,
        "perspective_obbt_workers_effective": 4,
        "master_model_build_count": 1,
        "full_oracle_and_reference_tap_fraction": 0.1,
        "active_path_materialized_tap_vectors": False,
        "active_path_uses_exhaustive_truth": False,
        "tap_cost_total": 0.0,
    }


def _ac(objective):
    return {
        "physical_status": "PASS",
        "objective": float(objective),
        "relative_gap": 0.005,
        "max_power_balance_residual_mva": 1e-8,
        "max_limit_violation": 1e-8,
    }


class Case30DualRecipientReferenceLexicographicV7FormalProtocolTests(
    unittest.TestCase
):
    def test_protocol_runner_gate_and_inputs_are_hash_locked(self):
        registration = json.loads(REGISTRATION.read_text())
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_FORMAL_EXECUTION",
        )
        self.assertEqual(
            _sha256(ROOT / registration["runner"]["path"]),
            registration["runner"]["sha256"],
        )
        gate = registration["information_firewall"][
            "boolean_release_gate"
        ]
        self.assertEqual(_sha256(ROOT / gate["path"]), gate["sha256"])
        for item in registration["frozen_inputs"]:
            self.assertEqual(
                _git_blob_sha256(
                    registration["frozen_code_commit"],
                    item["path"],
                ),
                item["sha256"],
                item["path"],
            )

    def test_sanitized_factor_rebuilds_optimizer_scenario(self):
        registration = json.loads(REGISTRATION.read_text())
        physical = build_preregistered_physical_bundle(
            ROOT / registration["base_physical_protocol"]["path"]
        )
        _study, scenario_set, factors = _formal_scenario_set(
            physical,
            registration,
        )
        source = registration["formal_source"]
        self.assertEqual(
            scenario_set.scenarios[0].factor_sha256,
            source["factor_sha256"],
        )
        self.assertEqual(
            scenario_set.fingerprint,
            source["optimizer_scenario_set_fingerprint"],
        )
        self.assertEqual(tuple(source["bus_load_multipliers"]), factors)
        self.assertEqual(scenario_set.role, "INTEGRATION")

    def test_runtime_source_does_not_load_train_or_predecessor_results(self):
        registration = json.loads(REGISTRATION.read_text())
        source = RUNNER.read_text()
        firewall = registration["information_firewall"]

        self.assertFalse(firewall["runtime_loads_train_result"])
        self.assertFalse(
            firewall["runtime_loads_predecessor_formal_result"]
        )
        self.assertFalse(
            firewall["runtime_loads_predecessor_protocol"]
        )
        self.assertNotIn(
            "case30_13tap_dual_recipient_ac_funnel_v1.json",
            source,
        )
        self.assertNotIn(
            "case30_13tap_dual_recipient_m_preflight_v1.json",
            source,
        )
        self.assertNotIn(
            "case30_13tap_reference_lexicographic_v7_formal_v1.json",
            source,
        )
        self.assertEqual(
            registration["m_configuration"]["initial_tap_vector"],
            [0, 0],
        )

    def test_boolean_gate_contains_no_optimizer_or_train_state(self):
        registration = json.loads(REGISTRATION.read_text())
        gate_path = registration["information_firewall"][
            "boolean_release_gate"
        ]["path"]
        gate = json.loads((ROOT / gate_path).read_text())

        self.assertEqual(
            gate["status"],
            "BACKUP_FORMAL_PROTOCOL_FREEZE_AUTHORIZED",
        )
        self.assertTrue(
            gate["authority"][
                "backup_formal_protocol_freeze_authorized"
            ]
        )
        self.assertFalse(
            gate["authority"]["unfrozen_backup_formal_run_authorized"]
        )
        self.assertTrue(
            gate["information_firewall"][
                "gate_contains_only_hashes_booleans_and_authority"
            ]
        )
        self.assertFalse(
            gate["information_firewall"][
                "gate_contains_taps_bounds_gaps_cuts_or_solver_state"
            ]
        )
        self.assertFalse(
            gate["information_firewall"][
                "gate_contains_train_objectives_or_ac_states"
            ]
        )

    def test_budget_and_realistic_pst_filters_are_frozen(self):
        registration = json.loads(REGISTRATION.read_text())
        config = registration["m_configuration"]
        filters = registration["paper_value_filters"]

        self.assertEqual(config["wall_seconds"], 14400.0)
        self.assertEqual(config["main_phase_wall_seconds"], 11520.0)
        self.assertEqual(
            config["final_certificate_reserve_seconds"],
            2880.0,
        )
        self.assertEqual(
            registration["maximum_task_wall_seconds"],
            16800.0,
        )
        self.assertTrue(filters["near_zero_closure_forbidden"])
        self.assertEqual(filters["far_tap_minimum_index"], 4)
        self.assertEqual(filters["far_tap_minimum_degrees"], 10.0)
        self.assertEqual(
            filters["minimum_original_ac_improvement"],
            0.05,
        )
        self.assertEqual(
            filters["minimum_benefit_to_certified_gap_ratio"],
            5.0,
        )
        self.assertEqual(
            registration["fixed_physics"]["step_degrees"],
            2.5,
        )
        self.assertEqual(
            len(registration["fixed_physics"]["tap_values"]),
            13,
        )

    def test_scientific_gate_rejects_near_zero_and_small_benefit(self):
        registration = json.loads(REGISTRATION.read_text())
        summary = _passing_summary()
        passed = _scientific_gate(
            summary,
            _ac(100.0),
            _ac(90.0),
            registration,
        )
        self.assertEqual(passed["status"], "PASS")

        near_zero = {
            **summary,
            "best_tap_vector": [1, 0],
        }
        rejected = _scientific_gate(
            near_zero,
            _ac(100.0),
            _ac(90.0),
            registration,
        )
        self.assertEqual(rejected["status"], "PARTIAL_NO_GO")
        self.assertFalse(
            rejected["gates"]["far_tap_at_least_four_indices"]
        )

        small_benefit = _scientific_gate(
            summary,
            _ac(100.0),
            _ac(99.0),
            registration,
        )
        self.assertEqual(small_benefit["status"], "PARTIAL_NO_GO")
        self.assertFalse(
            small_benefit["gates"][
                "original_ac_improvement_at_least_five_percent"
            ]
        )
        self.assertFalse(
            small_benefit["gates"][
                "benefit_at_least_five_times_certified_gap"
            ]
        )


if __name__ == "__main__":
    unittest.main()
