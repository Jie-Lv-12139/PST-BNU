import copy
import json
import unittest
from pathlib import Path

from pst_decomp.case30_stress_oos import (
    run_case30_stress_oos_batch,
    summarize_case30_stress_oos,
    tail_quality_indices,
)
from pst_decomp.case30_stress_protocol import (
    Case30StressProtocolConfig,
    build_case30_stress_formal_batches,
)


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "experiments/pglib_case30_stress_protocol.json"


def _fake_row(task):
    batch_index, scenario_index, scenario, tap, time_limit = task
    baseline = tuple(tap) == (1, -1)
    objective = 100.0 + scenario_index
    if not baseline:
        objective += 0.01
        if scenario_index == 19:
            objective -= 0.51
    if time_limit >= 60.0 and not baseline and scenario_index == 19:
        objective -= 0.02
    return {
        "batch_index": batch_index,
        "scenario_index": scenario_index,
        "scenario_name": scenario.name,
        "scenario_factor_sha256": scenario.factor_sha256,
        "tap_vector": list(tap),
        "solver_status": "TIME_LIMIT_WITH_SOLUTION",
        "objective": objective,
        "lower_bound": 0.0,
        "relative_gap": 1.0,
        "max_power_balance_residual_mva": 1e-10,
        "max_limit_violation": 0.0,
        "runtime_seconds": time_limit,
        "physical_status": "PASS",
        "globally_cost_certified": False,
        "worker_error": None,
    }


class Case30StressOOSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = Case30StressProtocolConfig.from_record(
            json.loads(SPEC.read_text(encoding="utf-8"))
        )
        _, cls.batches = build_case30_stress_formal_batches(
            cls.config,
            role="CALIBRATION",
            project_root=ROOT,
        )

    def test_batch_always_recomputes_empirical_tail_symmetrically(self):
        calls = []

        def runner(tasks, _workers):
            calls.extend(tasks)
            return tuple(_fake_row(task) for task in tasks)

        record = run_case30_stress_oos_batch(
            0,
            self.batches[0],
            ((1, -1), (1, 0)),
            initial_time_limit_seconds=10.0,
            retry_time_limit_seconds=30.0,
            terminal_time_limit_seconds=60.0,
            paired_objective_consistency_threshold=1.0,
            cvar_level=0.95,
            terminal_quality_max_rounds=3,
            workers=4,
            run_tasks=runner,
        )

        self.assertTrue(record["physical_complete"])
        self.assertTrue(record["quality_complete"])
        self.assertEqual(record["tail_quality_scenario_indices"], [19])
        self.assertEqual(record["terminal_validated_scenario_indices"], [19])
        self.assertEqual(record["ac_oracle_calls"], 42)
        terminal = [task for task in calls if task[-1] == 60.0]
        self.assertEqual(len(terminal), 2)
        self.assertEqual({tuple(task[3]) for task in terminal}, {
            (1, -1),
            (1, 0),
        })

    def test_tail_union_covers_each_policy_tail(self):
        rows = []
        for scenario_index in range(20):
            for tap in ((1, -1), (1, 0)):
                objective = float(scenario_index)
                if tap == (1, 0) and scenario_index == 0:
                    objective = 30.0
                rows.append({
                    "scenario_index": scenario_index,
                    "tap_vector": list(tap),
                    "objective": objective,
                    "physical_status": "PASS",
                })
        self.assertEqual(
            tail_quality_indices(rows, ((1, -1), (1, 0)), 0.95),
            (0, 19),
        )

    def test_positive_summary_requires_physical_and_quality_closure(self):
        base = run_case30_stress_oos_batch(
            0,
            self.batches[0],
            ((1, -1), (1, 0)),
            initial_time_limit_seconds=10.0,
            retry_time_limit_seconds=30.0,
            terminal_time_limit_seconds=60.0,
            paired_objective_consistency_threshold=1.0,
            cvar_level=0.95,
            terminal_quality_max_rounds=3,
            workers=4,
            run_tasks=lambda tasks, _: tuple(_fake_row(task) for task in tasks),
        )
        batches = []
        for index in range(20):
            row = copy.deepcopy(base)
            row["batch_index"] = index
            row["batch_fingerprint"] = f"batch-{index}"
            for ac_row in row["ac_rows"]:
                ac_row["batch_index"] = index
            batches.append(row)
        summary = summarize_case30_stress_oos(
            batches,
            baseline_tap_vector=(1, -1),
            candidate_tap_vector=(1, 0),
            cvar_level=0.95,
            confidence_level=0.95,
            maximum_mean_cost_increase_fraction=0.02,
            minimum_batch_count=20,
        )
        self.assertEqual(summary["status"], "PASS")
        self.assertLess(
            summary["paired_conditional_cvar_comparison"][
                "confidence_interval_upper"
            ],
            0.0,
        )
        self.assertFalse(summary["global_cost_certification_complete"])

        batches[0]["quality_complete"] = False
        partial = summarize_case30_stress_oos(
            batches,
            baseline_tap_vector=(1, -1),
            candidate_tap_vector=(1, 0),
            cvar_level=0.95,
            confidence_level=0.95,
            maximum_mean_cost_increase_fraction=0.02,
            minimum_batch_count=20,
        )
        self.assertEqual(partial["status"], "PARTIAL")


if __name__ == "__main__":
    unittest.main()
