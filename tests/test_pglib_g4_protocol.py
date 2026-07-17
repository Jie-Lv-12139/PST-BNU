import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

from experiments import run_pglib_g4_protocol as protocol_cli
from experiments.run_pglib_dro_oos import _parser as dro_parser
from pst_decomp.pglib_g4_protocol import (
    G4_CHECKPOINT_VERSION,
    G4ArtifactObservation,
    G4ProtocolConfig,
    G4ProtocolRegistration,
    build_g4_protocol_plan,
    g4_command,
    observe_g4_artifact,
    paired_upper_ci_detection_power,
    validate_g4_registration,
)


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "experiments/pglib_case30_g4_protocol.json"
REGISTRATION = ROOT / "experiments/pglib_case30_g4_registration.json"


def _config():
    return G4ProtocolConfig.from_record(json.loads(SPEC.read_text()))


def _plan():
    return build_g4_protocol_plan(_config(), project_root=ROOT)


def _fingerprint(record):
    payload = json.dumps(
        record,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def _evaluation(plan, role, policy_names):
    if role == "CALIBRATION":
        fingerprints = plan.calibration_batch_fingerprints
        scenarios_per_batch = plan.config.calibration_scenarios_per_batch
    else:
        fingerprints = plan.test_batch_fingerprints
        scenarios_per_batch = plan.config.test_scenarios_per_batch
    return {
        "status": "PASS",
        "evaluation_role": role,
        "common_random_numbers": True,
        "minimum_batch_count": len(fingerprints),
        "batch_requirement_met": True,
        "cost_certification_complete": True,
        "uncertified_cost_row_count": 0,
        "batch_fingerprints": list(fingerprints),
        "scenarios_per_batch": scenarios_per_batch,
        "cvar_level": plan.config.cvar_level,
        "ac_time_limit_seconds_per_solve": (
            plan.config.oos_ac_time_limit_seconds_per_solve
        ),
        "ac_relative_gap_tolerance": plan.config.oos_ac_relative_gap_tolerance,
        "power_balance_tolerance_mva": 1e-6,
        "limit_violation_tolerance": 1e-6,
        "ac_oracle_calls": (
            len(fingerprints) * scenarios_per_batch * len(policy_names)
        ),
        "parallel_workers_requested": plan.config.oos_parallel_workers,
        "parallel_workers_effective": plan.config.oos_parallel_workers,
        "parallel_backend": plan.config.oos_parallel_backend,
        "ac_solver_threads_per_worker": (
            plan.config.oos_ac_solver_threads_per_worker
        ),
        "parallel_worker_failure_count": 0,
        "policies": [
            {"name": name, "tap_vector": [1, 0]}
            for name in policy_names
        ],
    }


def _training_solver_configuration(plan):
    return {
        "method": "M",
        "max_spatial_nodes": plan.config.max_spatial_nodes,
        "max_wall_seconds": plan.config.luo_max_wall_seconds,
        "oracle_ac_time_limit_seconds": (
            plan.config.oracle_ac_time_limit_seconds
        ),
        "scenario_parallel_workers": plan.config.scenario_parallel_workers,
        "scenario_parallel_backend": plan.config.scenario_parallel_backend,
        "ac_solver_threads_per_worker": (
            plan.config.ac_solver_threads_per_worker
        ),
        "perspective_obbt_wall_fraction": (
            plan.config.perspective_obbt_wall_fraction
        ),
        "spatial_continuation_wall_fraction": (
            plan.config.spatial_continuation_wall_fraction
        ),
        "perspective_core_weight": 0.9,
        "parametric_obbt_variable_names": [
            name
            for branch_index in plan.pst_branch_indices
            for name in (f"cij_{branch_index}", f"sij_{branch_index}")
        ],
        "require_branching_certificate": True,
        "branching_certificate_wall_fraction": 0.0,
        "initial_tap_policy": "zero_tap_then_master",
        "perspective_prepass_max_rounds": 0,
        "perspective_prepass_wall_fraction": 0.25,
        "use_leaf_parametric_cuts": True,
        "leaf_parametric_wall_fraction": (
            plan.config.leaf_parametric_wall_fraction
        ),
        "leaf_artificial_penalty": plan.config.leaf_artificial_penalty,
        "leaf_local_parametric_obbt_max_targets": (
            plan.config.leaf_local_parametric_obbt_max_targets
        ),
        "leaf_local_parametric_obbt_wall_fraction": (
            plan.config.leaf_local_parametric_obbt_wall_fraction
        ),
    }


def _passing_artifact(plan):
    radius_names = (
        "saa_rho0",
        "dro_rho0p05",
        "dro_rho0p1",
        "dro_rho0p2",
    )
    training = []
    for name, radius in (
        ("deterministic", None),
        ("saa_rho0", 0.0),
        ("dro_rho0p05", 0.05),
        ("dro_rho0p1", 0.1),
        ("dro_rho0p2", 0.2),
    ):
        training.append({
            "policy_name": name,
            "source_total_variation_radius": radius,
            "training_scenario_set_fingerprint": (
                None if radius is None
                else plan.training_scenario_set_fingerprint
            ),
            "solver_status": "PASS",
            "strict_luo_status": "PASS",
            "integrated_kocuk_luo_status": "PASS",
            "tap_vector": [1, 0],
            "spatial_nodes": 3,
            "scenario_parallel_workers_requested": (
                plan.config.scenario_parallel_workers
            ),
            "scenario_parallel_workers_effective": (
                1 if radius is None else plan.config.scenario_parallel_workers
            ),
            "scenario_parallel_backend": plan.config.scenario_parallel_backend,
            "ac_solver_threads_per_worker": (
                plan.config.ac_solver_threads_per_worker
            ),
            "scenario_parallel_worker_failure_count": 0,
        })
    selected = "dro_rho0p1"
    assessment = lambda baseline: {
        "status": "PASS",
        "baseline_policy_name": baseline,
        "dro_policy_name": selected,
        "paired_comparison": {
            "batch_count": plan.config.test_batch_count,
            "baseline_policy_name": baseline,
            "candidate_policy_name": selected,
            "confidence_level": plan.config.test_confidence_level,
            "mean_candidate_minus_baseline": -0.02,
            "confidence_interval_upper": -0.01,
        },
    }
    return {
        "protocol_id": plan.config.protocol_id,
        "protocol_plan_fingerprint": plan.fingerprint,
        "checkpoint_version": G4_CHECKPOINT_VERSION,
        "checkpoint_plan_fingerprint": plan.fingerprint,
        "checkpoint_resume_used": False,
        "checkpoint_complete": True,
        "checkpoint_training_policy_count": plan.training_policy_count,
        "checkpoint_calibration_row_count": (
            plan.calibration_ac_request_count
        ),
        "checkpoint_test_row_count": plan.maximum_test_ac_request_count,
        "status": "PASS",
        "case_name": plan.dataset_case_name,
        "dataset_version": plan.dataset_version,
        "source_sha256": plan.source_sha256,
        "pst_branch_indices": list(plan.pst_branch_indices),
        "tap_domains": [list(domain) for domain in plan.tap_domains],
        "tap_cost": 0.0,
        "training_scenario_set_fingerprint": (
            plan.training_scenario_set_fingerprint
        ),
        "calibration_batch_fingerprints": list(
            plan.calibration_batch_fingerprints
        ),
        "test_batch_fingerprints": list(plan.test_batch_fingerprints),
        "radius_candidates": list(plan.config.radius_candidates),
        "maximum_mean_cost_increase_fraction": (
            plan.config.maximum_mean_cost_increase_fraction
        ),
        "cvar_level": plan.config.cvar_level,
        "test_confidence_level": plan.config.test_confidence_level,
        "oos_ac_time_limit_seconds_per_solve": (
            plan.config.oos_ac_time_limit_seconds_per_solve
        ),
        "oos_ac_relative_gap_tolerance": (
            plan.config.oos_ac_relative_gap_tolerance
        ),
        "oos_parallel_workers_requested": plan.config.oos_parallel_workers,
        "oos_parallel_backend_requested": plan.config.oos_parallel_backend,
        "oos_ac_solver_threads_per_worker": (
            plan.config.oos_ac_solver_threads_per_worker
        ),
        "training_solver_configuration": (
            _training_solver_configuration(plan)
        ),
        "training_runs": training,
        "calibration_evaluation": _evaluation(plan, "CALIBRATION", radius_names),
        "radius_decision": {
            "status": "SELECTED_NONZERO_RISK_IMPROVING",
            "calibration_scenario_fingerprints": list(
                plan.calibration_batch_fingerprints
            ),
            "baseline_policy_name": "saa_rho0",
            "selected_policy_name": selected,
            "selected_total_variation_radius": 0.1,
            "maximum_mean_cost_increase_fraction": (
                plan.config.maximum_mean_cost_increase_fraction
            ),
            "declared_risk_metric": (
                "lexicographic_ac_failure_rate_then_conditional_cvar_0.95"
            ),
            "selected_risk_improves_over_radius_zero": True,
            "candidates": [
                {
                    "policy_name": name,
                    "total_variation_radius": radius,
                }
                for name, radius in (
                    ("saa_rho0", 0.0),
                    ("dro_rho0p05", 0.05),
                    ("dro_rho0p1", 0.1),
                    ("dro_rho0p2", 0.2),
                )
            ],
        },
        "test_evaluation": _evaluation(
            plan,
            "TEST",
            ("deterministic", "saa_rho0", selected),
        ),
        "dro_vs_saa_assessment": assessment("saa_rho0"),
        "dro_vs_deterministic_assessment": assessment("deterministic"),
        "selected_dro_tap_vector": [1, 0],
        "selected_dro_tap_nonzero": True,
        "termination_reason": "held_out_dro_benefit_certified",
    }


class PGLibG4ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = _plan()

    def test_formal_plan_is_frozen_and_resource_accounted(self):
        registration = G4ProtocolRegistration.from_record(
            json.loads(REGISTRATION.read_text())
        )
        validate_g4_registration(registration, self.plan)

        self.assertEqual(
            self.plan.fingerprint,
            "73b3d3966d9049f8536084a479c703f40905487e5f8ed4b32dfed5f7d6931355",
        )
        self.assertEqual(self.plan.protocol_version, "g4_solver_certified_v4")
        self.assertEqual(self.plan.checkpoint_version, G4_CHECKPOINT_VERSION)
        self.assertEqual(self.plan.pst_branch_indices, (0, 17))
        self.assertEqual(self.plan.pst_endpoints, ((1, 2), (12, 15)))
        self.assertTrue(self.plan.pst_on_cycle)
        self.assertEqual(self.plan.tap_cost, 0.0)
        self.assertEqual(self.plan.unique_factor_count, 1140)
        self.assertEqual(self.plan.calibration_ac_request_count, 1600)
        self.assertEqual(self.plan.minimum_test_ac_request_count, 1440)
        self.assertEqual(self.plan.maximum_test_ac_request_count, 2160)
        self.assertEqual(self.plan.maximum_oos_ac_request_count, 3760)
        self.assertEqual(self.plan.declared_hard_wall_upper_bound_seconds, 65400.0)
        self.assertEqual(self.plan.paired_test_design_effect_dz, 0.5)
        self.assertAlmostEqual(
            self.plan.paired_test_design_power,
            0.8306650802152632,
        )
        self.assertEqual(self.plan.minimum_paired_test_design_power, 0.8)
        self.assertLess(
            self.plan.declared_hard_wall_upper_bound_seconds + 300.0,
            self.plan.config.process_timeout_seconds,
        )

    def test_command_resolves_plan_fingerprint_and_all_formal_knobs(self):
        checkpoint = ROOT / "checkpoint.json"
        command = g4_command(
            self.plan,
            python_executable="python-test",
            checkpoint_path=checkpoint,
        )

        self.assertEqual(command[0], "python-test")
        self.assertIn("--require-branching-certificate", command)
        self.assertIn("--protocol-plan-fingerprint", command)
        self.assertIn(self.plan.fingerprint, command)
        self.assertIn("--cvar-level", command)
        self.assertIn("--test-confidence-level", command)
        self.assertIn("spawn_process", command)
        self.assertNotIn("{plan_fingerprint}", command)
        self.assertNotIn("{checkpoint_path}", command)
        parsed = dro_parser().parse_args(command[2:])
        self.assertEqual(parsed.protocol_id, self.plan.config.protocol_id)
        self.assertEqual(parsed.protocol_plan_fingerprint, self.plan.fingerprint)
        self.assertEqual(parsed.radius_candidates, self.plan.config.radius_candidates)
        self.assertTrue(parsed.require_branching_certificate)
        self.assertEqual(parsed.branching_certificate_wall_fraction, 0.0)
        self.assertTrue(parsed.use_leaf_parametric_cuts)
        self.assertEqual(parsed.luo_initial_tap_policy, "zero_tap_then_master")
        self.assertEqual(parsed.max_spatial_nodes, 7)
        self.assertEqual(parsed.perspective_obbt_wall_fraction, 0.06)
        self.assertEqual(parsed.spatial_continuation_wall_fraction, 0.5)
        self.assertEqual(parsed.leaf_parametric_wall_fraction, 0.35)
        self.assertEqual(parsed.checkpoint_path, checkpoint)
        self.assertFalse(parsed.resume_from_checkpoint)

        resumed = g4_command(
            self.plan,
            python_executable="python-test",
            checkpoint_path=checkpoint,
            resume=True,
        )
        self.assertIn("--resume-from-checkpoint", resumed)

    def test_weakened_protocol_and_changed_plan_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "branching certificate"):
            replace(self.plan.config, require_branching_certificate=False)
        with self.assertRaisesRegex(ValueError, "all-leaf"):
            replace(self.plan.config, use_leaf_parametric_cuts=False)
        with self.assertRaisesRegex(ValueError, "zero_tap_then_master"):
            replace(self.plan.config, luo_initial_tap_policy="master_selected_only")
        with self.assertRaisesRegex(ValueError, "at least 20"):
            replace(self.plan.config, test_batch_count=19)
        with self.assertRaisesRegex(ValueError, "design-power floor"):
            replace(self.plan.config, test_batch_count=20)
        self.assertAlmostEqual(
            paired_upper_ci_detection_power(
                20,
                effect_size_dz=0.5,
                confidence_level=0.95,
            ),
            0.5644828966786233,
        )
        changed = build_g4_protocol_plan(
            replace(self.plan.config, test_seed=self.plan.config.test_seed + 1),
            project_root=ROOT,
        )
        registration = G4ProtocolRegistration.from_record(
            json.loads(REGISTRATION.read_text())
        )
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            validate_g4_registration(registration, changed)

    def test_plan_only_cli_writes_no_state(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "g4-output"
            stdout = io.StringIO()
            with (
                patch.object(protocol_cli.sys, "argv", (
                    "run_pglib_g4_protocol.py",
                    "--registration",
                    str(REGISTRATION),
                    "--output-root",
                    str(output),
                    "--plan-only",
                )),
                redirect_stdout(stdout),
            ):
                protocol_cli.main()

            record = json.loads(stdout.getvalue())
            self.assertEqual(record["fingerprint"], self.plan.fingerprint)
            self.assertFalse(output.exists())

    def test_registered_runner_records_audited_terminal_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "g4-output"
            raw_path = root / "raw.json"
            report_path = root / "report.md"
            manifest_path = root / "manifest.json"
            plan = replace(
                self.plan,
                expected_raw_artifact_path=str(raw_path),
                expected_report_path=str(report_path),
                expected_scenario_manifest_path=str(manifest_path),
            )
            observation = G4ArtifactObservation(
                protocol_id=plan.config.protocol_id,
                plan_fingerprint=plan.fingerprint,
                artifact_path=str(raw_path),
                artifact_sha256="a" * 64,
                scenario_manifest_path=str(manifest_path),
                scenario_manifest_sha256="b" * 64,
                eligible=True,
                audit_errors=(),
                artifact_status="PASS",
                termination_reason="held_out_dro_benefit_certified",
                selected_policy_name="dro_rho0p1",
                selected_total_variation_radius=0.1,
                selected_tap_vector=(1, 0),
                selected_tap_nonzero=True,
                training_policy_count=5,
                calibration_ac_oracle_calls=1600,
                test_ac_oracle_calls=2160,
            )

            def process_side_effect(_command, *, timeout_seconds):
                self.assertEqual(timeout_seconds, plan.config.process_timeout_seconds)
                self.assertIn("--checkpoint-path", _command)
                checkpoint_path = (
                    output / plan.config.protocol_id / "checkpoint.json"
                )
                checkpoint_path.write_text("{}\n")
                raw_path.write_text("{}\n")
                report_path.write_text("report\n")
                manifest_path.write_text("{}\n")
                return protocol_cli._ProcessResult(
                    status="SUCCESS",
                    return_code=0,
                    wall_seconds=1.0,
                    peak_memory_mb=10.0,
                    stdout="ok\n",
                    stderr="",
                )

            with (
                patch.object(protocol_cli.sys, "argv", (
                    "run_pglib_g4_protocol.py",
                    "--registration",
                    str(REGISTRATION),
                    "--output-root",
                    str(output),
                )),
                patch.object(
                    protocol_cli,
                    "build_g4_protocol_plan",
                    return_value=plan,
                ),
                patch.object(
                    protocol_cli,
                    "_environment_snapshot",
                    return_value={
                        "git_tracked_dirty": False,
                        "logical_cpu_count": 4,
                    },
                ),
                patch.object(
                    protocol_cli,
                    "_run_process",
                    side_effect=process_side_effect,
                ),
                patch.object(
                    protocol_cli,
                    "observe_g4_artifact",
                    return_value=observation,
                ),
                redirect_stdout(io.StringIO()),
            ):
                protocol_cli.main()

            state_path = output / plan.config.protocol_id / "state.json"
            state = json.loads(state_path.read_text())
            self.assertEqual(state["execution_status"], "PASS")
            self.assertEqual(state["g4_gate_status"], "PASS")
            self.assertTrue(state["observation"]["eligible"])
            self.assertEqual(state["state_version"], "g4_runner_state_v2")
            self.assertEqual(len(state["attempts"]), 1)
            self.assertFalse(state["attempts"][0]["resume"])
            self.assertTrue(
                state["attempts"][0]["process"]["stdout_path"].endswith(
                    "attempt-001.stdout.log"
                )
            )
            self.assertEqual(
                state["plan"]["fingerprint"],
                plan.fingerprint,
            )

    def test_runner_resumes_only_with_exact_plan_and_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "g4-output"
            raw_path = root / "raw.json"
            report_path = root / "report.md"
            manifest_path = root / "manifest.json"
            plan = replace(
                self.plan,
                expected_raw_artifact_path=str(raw_path),
                expected_report_path=str(report_path),
                expected_scenario_manifest_path=str(manifest_path),
            )
            observation = G4ArtifactObservation(
                protocol_id=plan.config.protocol_id,
                plan_fingerprint=plan.fingerprint,
                artifact_path=str(raw_path),
                artifact_sha256="a" * 64,
                scenario_manifest_path=str(manifest_path),
                scenario_manifest_sha256="b" * 64,
                eligible=True,
                audit_errors=(),
                artifact_status="PASS",
                termination_reason="held_out_dro_benefit_certified",
                selected_policy_name="dro_rho0p1",
                selected_total_variation_radius=0.1,
                selected_tap_vector=(1, 0),
                selected_tap_nonzero=True,
                training_policy_count=5,
                calibration_ac_oracle_calls=1600,
                test_ac_oracle_calls=2160,
            )
            environment = {
                "git_tracked_dirty": False,
                "logical_cpu_count": 4,
                "synthetic_environment": "stable",
            }
            checkpoint_path = (
                output / plan.config.protocol_id / "checkpoint.json"
            )

            def interrupted_process(command, *, timeout_seconds):
                self.assertNotIn("--resume-from-checkpoint", command)
                self.assertEqual(
                    timeout_seconds,
                    plan.config.process_timeout_seconds,
                )
                checkpoint_path.write_text(json.dumps({
                    "checkpoint_version": G4_CHECKPOINT_VERSION,
                    "protocol_id": plan.config.protocol_id,
                    "protocol_plan_fingerprint": plan.fingerprint,
                    "experiment_checkpoint_sha256": None,
                    "experiment_checkpoint": None,
                }))
                raw_path.write_text("partial artifact")
                return protocol_cli._ProcessResult(
                    status="TIMEOUT",
                    return_code=-15,
                    wall_seconds=2.0,
                    peak_memory_mb=12.0,
                    stdout="partial\n",
                    stderr="timeout\n",
                )

            base_argv = (
                "run_pglib_g4_protocol.py",
                "--registration",
                str(REGISTRATION),
                "--output-root",
                str(output),
            )
            with (
                patch.object(protocol_cli.sys, "argv", base_argv),
                patch.object(
                    protocol_cli,
                    "build_g4_protocol_plan",
                    return_value=plan,
                ),
                patch.object(
                    protocol_cli,
                    "_environment_snapshot",
                    return_value=environment,
                ),
                patch.object(
                    protocol_cli,
                    "_run_process",
                    side_effect=interrupted_process,
                ),
                redirect_stdout(io.StringIO()),
            ):
                protocol_cli.main()

            state_path = output / plan.config.protocol_id / "state.json"
            interrupted_state = json.loads(state_path.read_text())
            self.assertEqual(interrupted_state["execution_status"], "TIMEOUT")
            self.assertEqual(interrupted_state["g4_gate_status"], "PARTIAL")
            self.assertEqual(len(interrupted_state["attempts"]), 1)

            blocked_process = Mock()
            with (
                patch.object(protocol_cli.sys, "argv", (*base_argv, "--resume")),
                patch.object(
                    protocol_cli,
                    "build_g4_protocol_plan",
                    return_value=plan,
                ),
                patch.object(
                    protocol_cli,
                    "_environment_snapshot",
                    return_value={**environment, "synthetic_environment": "changed"},
                ),
                patch.object(protocol_cli, "_run_process", blocked_process),
                self.assertRaisesRegex(RuntimeError, "environment does not match"),
            ):
                protocol_cli.main()
            blocked_process.assert_not_called()

            sealed_checkpoint = checkpoint_path.read_text()
            checkpoint_path.write_text(f"{sealed_checkpoint}\n")
            with (
                patch.object(protocol_cli.sys, "argv", (*base_argv, "--resume")),
                patch.object(
                    protocol_cli,
                    "build_g4_protocol_plan",
                    return_value=plan,
                ),
                patch.object(
                    protocol_cli,
                    "_environment_snapshot",
                    return_value=environment,
                ),
                patch.object(protocol_cli, "_run_process", blocked_process),
                self.assertRaisesRegex(RuntimeError, "checkpoint hash mismatch"),
            ):
                protocol_cli.main()
            blocked_process.assert_not_called()
            checkpoint_path.write_text(sealed_checkpoint)

            def resumed_process(command, *, timeout_seconds):
                self.assertIn("--resume-from-checkpoint", command)
                self.assertEqual(
                    timeout_seconds,
                    plan.config.process_timeout_seconds,
                )
                raw_path.write_text("{}\n")
                report_path.write_text("report\n")
                manifest_path.write_text("{}\n")
                return protocol_cli._ProcessResult(
                    status="SUCCESS",
                    return_code=0,
                    wall_seconds=1.0,
                    peak_memory_mb=11.0,
                    stdout="complete\n",
                    stderr="",
                )

            with (
                patch.object(protocol_cli.sys, "argv", (*base_argv, "--resume")),
                patch.object(
                    protocol_cli,
                    "build_g4_protocol_plan",
                    return_value=plan,
                ),
                patch.object(
                    protocol_cli,
                    "_environment_snapshot",
                    return_value=environment,
                ),
                patch.object(
                    protocol_cli,
                    "_run_process",
                    side_effect=resumed_process,
                ),
                patch.object(
                    protocol_cli,
                    "observe_g4_artifact",
                    return_value=observation,
                ),
                redirect_stdout(io.StringIO()),
            ):
                protocol_cli.main()

            resumed_state = json.loads(state_path.read_text())
            self.assertEqual(resumed_state["execution_status"], "PASS")
            self.assertEqual(resumed_state["g4_gate_status"], "PASS")
            self.assertEqual(len(resumed_state["attempts"]), 2)
            self.assertEqual(
                tuple(
                    item["execution_status"]
                    for item in resumed_state["attempts"]
                ),
                ("TIMEOUT", "PASS"),
            )
            self.assertTrue(resumed_state["attempts"][1]["resume"])
            self.assertTrue(
                resumed_state["attempts"][1]["process"]["stdout_path"].endswith(
                    "attempt-002.stdout.log"
                )
            )

    def test_positive_artifact_requires_exact_plan_and_nonzero_pst(self):
        manifest_payload = {
            "training": {},
            "calibration_batches": [],
            "test_batches": [],
        }
        plan = replace(
            self.plan,
            scenario_manifest_payload_sha256=_fingerprint(manifest_payload),
        )
        artifact = _passing_artifact(plan)
        manifest = {
            **manifest_payload,
            "protocol_id": plan.config.protocol_id,
            "protocol_plan_fingerprint": plan.fingerprint,
        }
        with tempfile.TemporaryDirectory() as directory:
            raw_path = Path(directory) / "raw.json"
            manifest_path = Path(directory) / "manifest.json"
            raw_path.write_text(json.dumps(artifact))
            manifest_path.write_text(json.dumps(manifest))
            observation = observe_g4_artifact(
                plan,
                raw_path,
                scenario_manifest_path=manifest_path,
            )
            self.assertTrue(observation.eligible, observation.audit_errors)

            artifact["selected_dro_tap_vector"] = [0, 0]
            artifact["selected_dro_tap_nonzero"] = False
            raw_path.write_text(json.dumps(artifact))
            zero_tap = observe_g4_artifact(
                plan,
                raw_path,
                scenario_manifest_path=manifest_path,
            )
            self.assertFalse(zero_tap.eligible)
            self.assertIn(
                "positive_g4_requires_nonzero_pst",
                zero_tap.audit_errors,
            )

    def test_artifact_plan_or_confidence_drift_is_ineligible(self):
        manifest_payload = {
            "training": {},
            "calibration_batches": [],
            "test_batches": [],
        }
        plan = replace(
            self.plan,
            scenario_manifest_payload_sha256=_fingerprint(manifest_payload),
        )
        artifact = _passing_artifact(plan)
        artifact["protocol_plan_fingerprint"] = "0" * 64
        artifact["checkpoint_complete"] = False
        artifact["dro_vs_saa_assessment"]["paired_comparison"][
            "confidence_level"
        ] = 0.9
        manifest = {
            **manifest_payload,
            "protocol_id": plan.config.protocol_id,
            "protocol_plan_fingerprint": plan.fingerprint,
        }
        with tempfile.TemporaryDirectory() as directory:
            raw_path = Path(directory) / "raw.json"
            manifest_path = Path(directory) / "manifest.json"
            raw_path.write_text(json.dumps(artifact))
            manifest_path.write_text(json.dumps(manifest))
            observation = observe_g4_artifact(
                plan,
                raw_path,
                scenario_manifest_path=manifest_path,
            )

        self.assertFalse(observation.eligible)
        self.assertIn(
            "frozen_identity_mismatch:protocol_plan_fingerprint",
            observation.audit_errors,
        )
        self.assertIn(
            "frozen_identity_mismatch:checkpoint_complete",
            observation.audit_errors,
        )
        self.assertIn(
            "positive_g4_confidence_rule_failed:dro_vs_saa_assessment",
            observation.audit_errors,
        )

    def test_top_level_pass_cannot_hide_partial_training(self):
        manifest_payload = {
            "training": {},
            "calibration_batches": [],
            "test_batches": [],
        }
        plan = replace(
            self.plan,
            scenario_manifest_payload_sha256=_fingerprint(manifest_payload),
        )
        artifact = _passing_artifact(plan)
        artifact["training_runs"][2]["solver_status"] = "PARTIAL"
        manifest = {
            **manifest_payload,
            "protocol_id": plan.config.protocol_id,
            "protocol_plan_fingerprint": plan.fingerprint,
        }
        with tempfile.TemporaryDirectory() as directory:
            raw_path = Path(directory) / "raw.json"
            manifest_path = Path(directory) / "manifest.json"
            raw_path.write_text(json.dumps(artifact))
            manifest_path.write_text(json.dumps(manifest))
            observation = observe_g4_artifact(
                plan,
                raw_path,
                scenario_manifest_path=manifest_path,
            )

        self.assertFalse(observation.eligible)
        self.assertIn(
            "complete_artifact_training_not_pass:dro_rho0p05",
            observation.audit_errors,
        )


if __name__ == "__main__":
    unittest.main()
