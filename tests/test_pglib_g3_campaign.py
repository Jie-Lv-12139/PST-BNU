import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import experiments.run_pglib_g3_campaign as campaign_cli
import experiments.assess_pglib_g3_suite as suite_cli
from pst_decomp.pglib_g3_campaign import (
    G3CampaignConfig,
    analyze_g3_campaign,
    assess_g3_suite,
    build_g3_campaign_plan,
    g3_matrix_command,
    observe_g3_artifact,
    render_g3_campaign_report,
)


def _config(**overrides):
    values = {
        "campaign_id": "case118-tv5-core4",
        "methods": ("B2", "B3", "B4", "B5", "M"),
        "warmup_count": 1,
        "timed_repetition_count": 3,
        "method_order_seed": 20260716,
        "process_timeout_seconds": 450.0,
        "matrix_arguments": (
            "--case",
            "case118",
            "--pst-count",
            "4",
            "--taps=-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6",
            "--scenario-load-multipliers",
            "0.98,1.02",
            "--nominal-probabilities",
            "0.5,0.5",
            "--total-variation-radius",
            "0.20",
            "--comparison-core-budget",
            "4",
            "--direct-pobbt-time-limit-seconds",
            "75",
            "--direct-time-limit-seconds",
            "165",
            "--direct-ac-time-limit-seconds",
            "60",
            "--luo-max-wall-seconds",
            "300",
            "--oracle-ac-time-limit-seconds",
            "300",
            "--perspective-obbt-wall-fraction",
            "0.25",
            "--spatial-continuation-wall-fraction",
            "0.25",
            "--luo-initial-tap-policy",
            "zero_tap_then_master",
            "--max-spatial-nodes",
            "31",
        ),
    }
    values.update(overrides)
    return G3CampaignConfig(**values)


def _artifact(method, *, gap, wall, oracle_calls, scenario_names="[\"a\",\"b\"]"):
    configuration = {
        "comparison_core_budget": 4,
        "scenario_count_declared": 2,
        "scenario_count_active": 2,
        "scenario_definition_kind": "uniform_scalar",
        "scenario_names_json": scenario_names,
        "scenario_load_multipliers_json": "[0.98,1.02]",
        "nominal_probabilities_json": "[0.5,0.5]",
        "total_variation_radius": 0.2,
        "total_variation_radius_convention": "l1_probability_distance",
    }
    if method == "B2":
        configuration.update({
            "direct_misocp_solver_threads": 4,
            "direct_ac_parallel_workers": 2,
            "direct_ac_parallel_backend": "spawn_process",
            "direct_ac_solver_threads_per_worker": 2,
            "direct_maximum_concurrent_solver_threads": 4,
            "direct_pobbt_time_limit_seconds": 75.0,
            "direct_time_limit_seconds": 165.0,
            "direct_ac_time_limit_seconds": 60.0,
        })
    else:
        configuration.update({
            "scenario_parallel_workers": 2,
            "scenario_parallel_backend": "spawn_process",
            "ac_solver_threads_per_worker": 2,
            "maximum_concurrent_ac_solver_threads": 4,
            "scenario_parallel_stage_policy": (
                "scenario_preprocessing_and_fixed_tap_oracles"
            ),
            "luo_initial_tap_policy": "zero_tap_then_master",
            "luo_max_wall_seconds": 300.0,
            "oracle_ac_time_limit_seconds": 300.0,
            "perspective_obbt_wall_fraction": 0.25,
            "max_spatial_nodes_requested": 31,
            "effective_main_loop_max_spatial_nodes_by_method": json.dumps({
                method: 1 if method in {"B3", "B5"} else 31,
            }, sort_keys=True, separators=(",", ":")),
        })
        if method == "M":
            configuration.update({
                "m_root_first_schedule": (
                    "b5_equivalent_root_cut_then_same_tree_continuation"
                ),
                "spatial_continuation_wall_fraction": 0.25,
            })
    configuration["comparison_resource_policy"] = (
        "stagewise_concurrency_not_above_declared_core_budget"
    )
    return {
        "status": "PARTIAL",
        "case": "pglib_opf_case118_ieee",
        "dataset_version": "v23.07",
        "source_sha256": "a" * 64,
        "pst_count": 4,
        "pst_branch_indices": [105, 162, 104, 154],
        "pst_endpoints": [[49, 69], [100, 103], [47, 69], [94, 100]],
        "pst_on_cycle": True,
        "tap_domains": [list(range(-6, 7)) for _ in range(4)],
        "tap_steps_deg": [1.0] * 4,
        "direct_tap_cost": 0.0,
        "run_configuration": configuration,
        "rows": [{
            "method": method,
            "status": "PARTIAL",
            "tap_vector": [-1, 0, 1, 0],
            "tap_cost": 0.0,
            "lower_bound": 100.0 - gap,
            "upper_bound": 100.0,
            "gap_percent": gap,
            "wall_seconds": wall,
            "scenario_oracle_calls": oracle_calls,
            "ac_balance_residual": 1e-8,
            "max_limit_violation": 0.0,
            "declared_core_budget": 4,
            "primary_solver_threads": 4 if method == "B2" else 2,
            "parallel_stage": (
                "selected_tap_ac_recovery"
                if method == "B2"
                else "scenario_preprocessing_and_fixed_tap_oracles"
            ),
            "scenario_parallel_workers_requested": 2,
            "scenario_parallel_workers_effective": 2,
            "scenario_parallel_backend": "spawn_process",
            "ac_solver_threads_per_worker": 2,
            "scenario_parallel_worker_failure_count": 0,
            "selector_encoding": "factorized_per_pst_one_hot",
            "selector_binary_count": 52,
            "cartesian_tap_vector_count": 28561,
            "active_path_uses_exhaustive_truth": False,
            "active_path_materialized_tap_vectors": False,
            "model_solve_count": 2,
            "strict_luo_status": (
                "NOT_APPLICABLE" if method == "B2" else "PASS"
            ),
            "integrated_kocuk_luo_status": (
                "PARTIAL" if method in {"B4", "B5", "M"}
                else "NOT_APPLICABLE"
            ),
            "termination_reason": "wall_time_limit",
            "root_first_cglp_cuts": 1 if method == "M" else 0,
            "spatial_refinement_cglp_cuts": 1 if method == "M" else 0,
            "root_snapshot_oracles": 2 if method == "M" else 0,
            "root_phase_work_seconds": 10.0 if method == "M" else 0.0,
            "branch_phase_work_seconds": 5.0 if method == "M" else 0.0,
            "spatial_continuation_wall_fraction": (
                0.25 if method == "M" else None
            ),
            "branching_oracles": 1 if method == "M" else 0,
        }],
    }


class PGLibG3CampaignPlanTests(unittest.TestCase):
    def test_plan_has_warmups_and_seeded_cyclic_timed_repetitions(self):
        plan = build_g3_campaign_plan(_config())
        warmups = tuple(run for run in plan.runs if run.phase == "WARMUP")
        timed = tuple(run for run in plan.runs if run.phase == "TIMED")

        self.assertEqual(len(warmups), 5)
        self.assertEqual(len(timed), 15)
        self.assertEqual(len({run.run_id for run in plan.runs}), 20)
        self.assertEqual(len(plan.fingerprint), 64)
        for repetition in range(1, 4):
            rows = tuple(run for run in timed if run.repetition == repetition)
            self.assertEqual({run.method for run in rows}, set(_config().methods))
            self.assertEqual(
                {run.sequence_position for run in rows},
                {1, 2, 3, 4, 5},
            )
        first_order = tuple(
            run.method for run in timed if run.repetition == 1
        )
        second_order = tuple(
            run.method for run in timed if run.repetition == 2
        )
        self.assertEqual(second_order, first_order[1:] + first_order[:1])

    def test_commands_keep_campaign_owned_options_out_of_base_arguments(self):
        plan = build_g3_campaign_plan(_config())
        warmup = next(run for run in plan.runs if run.phase == "WARMUP")
        timed = next(run for run in plan.runs if run.phase == "TIMED")

        warmup_command = g3_matrix_command(
            plan,
            warmup,
            python_executable="python",
        )
        timed_command = g3_matrix_command(
            plan,
            timed,
            python_executable="python",
        )

        self.assertIn("--warm-up", warmup_command)
        self.assertNotIn("--artifact-suffix", warmup_command)
        self.assertIn("--artifact-suffix", timed_command)
        self.assertNotIn("--warm-up", timed_command)
        self.assertEqual(timed_command[timed_command.index("--methods") + 1], timed.method)

    def test_invalid_campaign_contracts_fail_before_any_solver_call(self):
        with self.assertRaisesRegex(ValueError, "at least three"):
            _config(timed_repetition_count=2)
        with self.assertRaisesRegex(ValueError, "requires B2-B5 and M"):
            _config(methods=("B2", "B5", "M"))
        with self.assertRaisesRegex(ValueError, "requires B2, B3, B4, and B5"):
            _config(required_comparators=("B3", "B4"))
        with self.assertRaisesRegex(ValueError, "owns matrix option"):
            _config(matrix_arguments=_config().matrix_arguments + ("--methods", "M"))
        invalid_core = list(_config().matrix_arguments)
        invalid_core[invalid_core.index("--comparison-core-budget") + 1] = "0"
        with self.assertRaisesRegex(ValueError, "comparison core budget"):
            _config(matrix_arguments=tuple(invalid_core))
        with self.assertRaisesRegex(ValueError, "at least 30 seconds"):
            _config(process_timeout_seconds=320.0)
        single_scenario = list(_config().matrix_arguments)
        multiplier_index = single_scenario.index("--scenario-load-multipliers") + 1
        probability_index = single_scenario.index("--nominal-probabilities") + 1
        single_scenario[multiplier_index] = "1.0"
        single_scenario[probability_index] = "1.0"
        with self.assertRaisesRegex(ValueError, "at least two scenarios"):
            _config(matrix_arguments=tuple(single_scenario))

    def test_configuration_record_roundtrip_checks_derived_fields(self):
        config = _config()

        self.assertEqual(
            G3CampaignConfig.from_record(config.to_record()),
            config,
        )
        inconsistent = {**config.to_record(), "comparison_core_budget": 9}
        with self.assertRaisesRegex(ValueError, "derived.*inconsistent"):
            G3CampaignConfig.from_record(inconsistent)

    def test_plan_only_cli_does_not_create_campaign_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "spec.json"
            output = root / "campaign-output"
            spec.write_text(json.dumps({
                key: value
                for key, value in _config().to_record().items()
                if key not in {"case_name", "pst_count", "comparison_core_budget"}
            }))
            stdout = io.StringIO()
            with (
                patch.object(sys, "argv", (
                    "run_pglib_g3_campaign.py",
                    "--spec",
                    str(spec),
                    "--output-root",
                    str(output),
                    "--plan-only",
                )),
                redirect_stdout(stdout),
            ):
                campaign_cli.main()

            record = json.loads(stdout.getvalue())
            self.assertEqual(record["config"]["campaign_id"], _config().campaign_id)
            self.assertEqual(len(record["runs"]), 20)
            self.assertFalse(output.exists())

    def test_frozen_suite_plan_has_three_campaigns_and_writes_nothing(self):
        suite_spec = (
            Path(__file__).resolve().parents[1]
            / "experiments/pglib_g3_suite.json"
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "suite-output"
            stdout = io.StringIO()
            with (
                patch.object(sys, "argv", (
                    "assess_pglib_g3_suite.py",
                    "--suite-spec",
                    str(suite_spec),
                    "--output-root",
                    str(output),
                    "--plan-only",
                )),
                redirect_stdout(stdout),
            ):
                suite_cli.main()

            record = json.loads(stdout.getvalue())
            self.assertEqual(len(record["campaigns"]), 3)
            self.assertEqual(record["required_positive_count"], 2)
            self.assertEqual(
                record["required_comparators"],
                ["B2", "B3", "B4", "B5"],
            )
            self.assertEqual(
                record["decision_rule"],
                "claim_aligned_strict_positive_instance_majority",
            )
            self.assertEqual(
                sum(item["timed_run_count"] for item in record["campaigns"]),
                45,
            )
            self.assertFalse(output.exists())

    def test_suite_assessor_keeps_missing_campaigns_partial(self):
        suite_spec = (
            Path(__file__).resolve().parents[1]
            / "experiments/pglib_g3_suite.json"
        )
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "suite-output"
            with (
                patch.object(sys, "argv", (
                    "assess_pglib_g3_suite.py",
                    "--suite-spec",
                    str(suite_spec),
                    "--output-root",
                    str(output),
                )),
                redirect_stdout(io.StringIO()),
            ):
                suite_cli.main()
            raw_path = (
                output
                / "g3-pglib-case30-case57-case118-tv5-core5-budget300s-claim-gated"
                / "report.json"
            )
            record = json.loads(raw_path.read_text())

        self.assertEqual(record["trans_g3_status"], "PARTIAL")
        self.assertEqual(
            len(record["assessment"]["missing_campaign_ids"]),
            3,
        )

    def test_process_wrapper_records_real_peak_memory_without_heavy_solver(self):
        result = campaign_cli._run_process(
            (sys.executable, "-c", "print('runner-ok')"),
            timeout_seconds=5.0,
        )

        self.assertEqual(result.status, "SUCCESS")
        self.assertEqual(result.return_code, 0)
        self.assertEqual(result.stdout.strip(), "runner-ok")
        self.assertIsNotNone(result.peak_memory_mb)
        self.assertGreater(result.peak_memory_mb, 0.0)

    def test_resume_state_never_retries_an_existing_execution_record(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            plan = {"fingerprint": "plan"}
            environment = {"git_commit": "abc"}
            state = campaign_cli._load_or_create_state(
                path,
                plan=plan,
                environment=environment,
                resume=False,
            )
            state["executions"].append({
                "run_id": "rep-01-m",
                "status": "FAILED",
            })
            campaign_cli._write_state(path, state)

            resumed = campaign_cli._load_or_create_state(
                path,
                plan=plan,
                environment=environment,
                resume=True,
            )

        self.assertEqual(len(resumed["executions"]), 1)
        self.assertEqual(resumed["executions"][0]["status"], "FAILED")

    def test_failed_warmup_blocks_timed_runs_without_retrying(self):
        plan = build_g3_campaign_plan(_config())
        warmups = tuple(run for run in plan.runs if run.phase == "WARMUP")
        incomplete = [
            {"run_id": run.run_id, "status": "SUCCESS"}
            for run in warmups[:-1]
        ]
        complete = incomplete + [{
            "run_id": warmups[-1].run_id,
            "status": "FAILED",
        }]

        self.assertFalse(campaign_cli._warmup_gate_failed(plan, incomplete))
        self.assertTrue(campaign_cli._warmup_gate_failed(plan, complete))


class PGLibG3CampaignAnalysisTests(unittest.TestCase):
    def _observations(
        self,
        directory,
        *,
        m_gap=4.0,
        b2_metrics=(6.0, 80.0, 2),
        b5_metrics=(5.0, 85.0, 7),
    ):
        plan = build_g3_campaign_plan(_config())
        metrics = {
            "B2": b2_metrics,
            "B3": (10.0, 100.0, 10),
            "B4": (8.0, 90.0, 8),
            "B5": b5_metrics,
            "M": (m_gap, 80.0, 6),
        }
        observations = []
        for run in (item for item in plan.runs if item.phase == "TIMED"):
            gap, wall, calls = metrics[run.method]
            path = Path(directory) / f"{run.run_id}.json"
            path.write_text(json.dumps(_artifact(
                run.method,
                gap=gap,
                wall=wall + run.repetition,
                oracle_calls=calls,
            )))
            observations.append(observe_g3_artifact(
                plan,
                run,
                path,
                process_wall_seconds=wall + run.repetition + 1.0,
                peak_memory_mb=500.0 + run.repetition,
            ))
        return plan, tuple(observations)

    def test_complete_positive_instance_is_not_promoted_to_trans_g3(self):
        with tempfile.TemporaryDirectory() as directory:
            plan, observations = self._observations(directory)
            report = analyze_g3_campaign(plan, observations)

        pairs = {item.comparator: item for item in report.pairwise_comparisons}
        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.instance_conclusion, "POSITIVE")
        self.assertEqual(report.trans_g3_status, "NOT_COMPLETE_SINGLE_INSTANCE")
        self.assertEqual(report.eligible_timed_runs, 15)
        self.assertIn("gap", pairs["B3"].positive_metrics)
        self.assertIn("gap", pairs["B4"].positive_metrics)
        self.assertIn("gap", pairs["B5"].positive_metrics)
        self.assertIn("gap", pairs["B2"].positive_metrics)
        self.assertIn("single instance cannot close", render_g3_campaign_report(report))
        json.loads(report.to_json())
        self.assertEqual(
            type(report).from_record(json.loads(report.to_json())),
            report,
        )

    def test_winning_ablations_but_losing_direct_b2_is_negative(self):
        with tempfile.TemporaryDirectory() as directory:
            plan, observations = self._observations(
                directory,
                b2_metrics=(3.0, 70.0, 100),
            )
            report = analyze_g3_campaign(plan, observations)

        pairs = {item.comparator: item for item in report.pairwise_comparisons}
        self.assertEqual(report.status, "PASS")
        self.assertEqual(pairs["B3"].conclusion, "POSITIVE")
        self.assertEqual(pairs["B4"].conclusion, "POSITIVE")
        self.assertEqual(pairs["B5"].conclusion, "POSITIVE")
        self.assertEqual(pairs["B2"].median_oracle_reduction, 94.0)
        self.assertNotIn("scenario_oracles", pairs["B2"].positive_metrics)
        self.assertEqual(pairs["B2"].conclusion, "NEGATIVE")
        self.assertEqual(report.instance_conclusion, "NEGATIVE")

    def test_winning_direct_and_weaker_ablations_but_losing_b5_is_negative(self):
        with tempfile.TemporaryDirectory() as directory:
            plan, observations = self._observations(
                directory,
                b5_metrics=(3.0, 70.0, 100),
            )
            report = analyze_g3_campaign(plan, observations)

        pairs = {item.comparator: item for item in report.pairwise_comparisons}
        self.assertEqual(pairs["B2"].conclusion, "POSITIVE")
        self.assertEqual(pairs["B3"].conclusion, "POSITIVE")
        self.assertEqual(pairs["B4"].conclusion, "POSITIVE")
        self.assertEqual(pairs["B5"].conclusion, "NEGATIVE")
        self.assertEqual(report.instance_conclusion, "NEGATIVE")

    def test_missing_memory_or_scenario_mismatch_makes_campaign_partial(self):
        with tempfile.TemporaryDirectory() as directory:
            plan, observations = self._observations(directory)
            first = observations[0]
            broken = replace(
                first,
                eligible=False,
                audit_errors=("peak_memory_missing",),
                peak_memory_mb=None,
                scenario_signature="different",
            )
            report = analyze_g3_campaign(
                plan,
                (broken,) + observations[1:],
            )

        self.assertEqual(report.status, "PARTIAL")
        self.assertEqual(report.instance_conclusion, "PARTIAL")
        self.assertIn("scenario_identity_mismatch", report.integrity_errors)
        self.assertIn("ineligible_timed_observation", report.integrity_errors)

    def test_artifact_audit_rejects_missing_peak_memory_and_resource_drift(self):
        plan = build_g3_campaign_plan(_config())
        run = next(item for item in plan.runs if item.phase == "TIMED")
        payload = _artifact(run.method, gap=5.0, wall=80.0, oracle_calls=3)
        payload["rows"][0]["declared_core_budget"] = 8
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "artifact.json"
            path.write_text(json.dumps(payload))
            observation = observe_g3_artifact(
                plan,
                run,
                path,
                process_wall_seconds=81.0,
                peak_memory_mb=None,
            )

        self.assertFalse(observation.eligible)
        self.assertIn("row_core_budget_mismatch", observation.audit_errors)
        self.assertIn("peak_memory_missing", observation.audit_errors)

    def test_artifact_audit_checks_frozen_protocol_not_only_cross_run_identity(self):
        plan = build_g3_campaign_plan(_config())
        run = next(
            item for item in plan.runs
            if item.phase == "TIMED" and item.method == "B4"
        )
        payload = _artifact("B4", gap=5.0, wall=80.0, oracle_calls=3)
        payload["case"] = "pglib_opf_case57_ieee"
        payload["run_configuration"]["scenario_load_multipliers_json"] = (
            "[0.97,1.03]"
        )
        payload["run_configuration"]["luo_max_wall_seconds"] = 30.0
        payload["rows"][0]["active_path_uses_exhaustive_truth"] = True
        payload["rows"][0]["scenario_parallel_workers_effective"] = 1
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "artifact.json"
            path.write_text(json.dumps(payload))
            observation = observe_g3_artifact(
                plan,
                run,
                path,
                process_wall_seconds=81.0,
                peak_memory_mb=500.0,
            )

        self.assertFalse(observation.eligible)
        self.assertIn("case_mismatch", observation.audit_errors)
        self.assertIn("scenario_multipliers_mismatch", observation.audit_errors)
        self.assertIn(
            "method_budget_mismatch:luo_max_wall_seconds",
            observation.audit_errors,
        )
        self.assertIn("exhaustive_truth_path_forbidden", observation.audit_errors)
        self.assertIn(
            "row_resource_mismatch:scenario_parallel_workers_effective",
            observation.audit_errors,
        )

    def test_suite_requires_predeclared_complete_majority(self):
        with tempfile.TemporaryDirectory() as directory:
            plan, observations = self._observations(directory)
            base = analyze_g3_campaign(plan, observations)
        reports = (
            replace(base, campaign_id="instance-a", instance_conclusion="POSITIVE"),
            replace(base, campaign_id="instance-b", instance_conclusion="POSITIVE"),
            replace(base, campaign_id="instance-c", instance_conclusion="NEGATIVE"),
        )

        passed = assess_g3_suite(
            reports,
            expected_campaign_ids=("instance-a", "instance-b", "instance-c"),
        )
        partial = assess_g3_suite(
            reports[:2],
            expected_campaign_ids=("instance-a", "instance-b", "instance-c"),
        )
        failed = assess_g3_suite(
            (
                reports[0],
                replace(reports[1], instance_conclusion="NEGATIVE"),
                reports[2],
            ),
            expected_campaign_ids=("instance-a", "instance-b", "instance-c"),
        )

        self.assertEqual(passed.status, "PASS")
        self.assertEqual(passed.positive_instance_count, 2)
        self.assertEqual(partial.status, "PARTIAL")
        self.assertEqual(partial.missing_campaign_ids, ("instance-c",))
        self.assertEqual(failed.status, "FAIL")


if __name__ == "__main__":
    unittest.main()
