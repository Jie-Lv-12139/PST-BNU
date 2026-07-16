import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from experiments import assess_pglib_g4_suite as suite_cli
from pst_decomp.pglib_g4_protocol import (
    G4ArtifactObservation,
    G4ProtocolConfig,
    build_g4_protocol_plan,
)
from pst_decomp.pglib_g4_suite import (
    G4SuiteProtocol,
    analyze_g4_suite,
    assess_g4_suite_artifacts,
    build_g4_suite_plan,
    load_g4_suite_config,
)


ROOT = Path(__file__).resolve().parents[1]
SUITE_SPEC = ROOT / "experiments/pglib_g4_suite.json"
CASE5_SPEC = ROOT / "experiments/pglib_case5_g4_protocol.json"


def _observation(entry, status, *, eligible=True, fingerprint=None):
    return G4ArtifactObservation(
        protocol_id=entry.protocol_id,
        plan_fingerprint=fingerprint or entry.plan_fingerprint,
        artifact_path=f"{entry.protocol_id}.json",
        artifact_sha256="a" * 64,
        scenario_manifest_path=f"{entry.protocol_id}-manifest.json",
        scenario_manifest_sha256="b" * 64,
        eligible=eligible,
        audit_errors=() if eligible else ("synthetic_audit_failure",),
        artifact_status=status,
        termination_reason="synthetic_test",
        selected_policy_name=None,
        selected_total_variation_radius=None,
        selected_tap_vector=(),
        selected_tap_nonzero=None,
        training_policy_count=5,
        calibration_ac_oracle_calls=1600,
        test_ac_oracle_calls=800,
    )


class PGLibG4SuiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_g4_suite_config(SUITE_SPEC)
        cls.plan = build_g4_suite_plan(cls.config, project_root=ROOT)
        cls.entries = {
            entry.case_name: entry for entry in cls.plan.protocols
        }

    def test_cross_instance_plan_is_frozen_and_resource_accounted(self):
        self.assertEqual(
            self.plan.fingerprint,
            "0c1c44626d837d2f48020f0d1d095c8fec6fbf47b4b76fe2015ccf72f3ac0c2a",
        )
        self.assertEqual(
            tuple(entry.case_name for entry in self.plan.protocols),
            ("case5", "case14", "case30"),
        )
        self.assertEqual(self.plan.total_unique_factor_count, 3420)
        self.assertEqual(self.plan.maximum_oos_ac_request_count, 11280)
        self.assertEqual(
            self.plan.declared_serial_hard_wall_upper_bound_seconds,
            196200.0,
        )
        self.assertEqual(self.entries["case5"].pst_branch_indices, (5, 2))
        self.assertEqual(self.entries["case14"].pst_branch_indices, (1,))
        self.assertEqual(self.entries["case30"].pst_branch_indices, (0, 17))
        self.assertEqual(
            self.config.anchor_protocol_id,
            self.entries["case30"].protocol_id,
        )
        self.assertEqual(self.config.required_pass_count, 2)
        self.assertTrue(
            all(
                entry.paired_test_design_power >= 0.8
                for entry in self.plan.protocols
            )
        )

    def test_strict_majority_still_requires_case30_anchor(self):
        case5 = self.entries["case5"]
        case14 = self.entries["case14"]
        case30 = self.entries["case30"]

        result = analyze_g4_suite(self.plan, (
            _observation(case5, "PASS"),
            _observation(case14, "NO_DRO_BENEFIT"),
            _observation(case30, "PASS"),
        ))
        self.assertEqual(result.status, "PASS")
        self.assertTrue(result.anchor_pass)

        small_cases_only = analyze_g4_suite(self.plan, (
            _observation(case5, "PASS"),
            _observation(case14, "PASS"),
            _observation(case30, "NO_DRO_BENEFIT"),
        ))
        self.assertEqual(small_cases_only.status, "NO_DRO_BENEFIT")
        self.assertFalse(small_cases_only.anchor_pass)

        one_positive = analyze_g4_suite(self.plan, (
            _observation(case5, "NO_DRO_BENEFIT"),
            _observation(case14, "NO_DRO_BENEFIT"),
            _observation(case30, "PASS"),
        ))
        self.assertEqual(one_positive.status, "NO_DRO_BENEFIT")

    def test_missing_partial_or_ineligible_evidence_cannot_pass(self):
        case5 = self.entries["case5"]
        case14 = self.entries["case14"]
        case30 = self.entries["case30"]

        missing = analyze_g4_suite(self.plan, (
            _observation(case5, "PASS"),
            _observation(case30, "PASS"),
        ))
        self.assertEqual(missing.status, "PARTIAL")
        self.assertEqual(missing.missing_protocol_ids, (case14.protocol_id,))

        partial = analyze_g4_suite(self.plan, (
            _observation(case5, "PASS"),
            _observation(case14, "PARTIAL"),
            _observation(case30, "PASS"),
        ))
        self.assertEqual(partial.status, "PARTIAL")
        self.assertEqual(partial.partial_protocol_ids, (case14.protocol_id,))

        ineligible = analyze_g4_suite(self.plan, (
            _observation(case5, "PASS"),
            _observation(case14, "PASS", eligible=False),
            _observation(case30, "PASS"),
        ))
        self.assertEqual(ineligible.status, "PARTIAL")
        self.assertEqual(
            ineligible.ineligible_protocol_ids,
            (case14.protocol_id,),
        )
        self.assertNotIn(case14.protocol_id, ineligible.pass_protocol_ids)

        changed_plan = analyze_g4_suite(self.plan, (
            _observation(case5, "PASS"),
            _observation(case14, "PASS"),
            _observation(case30, "PASS", fingerprint="0" * 64),
        ))
        self.assertEqual(changed_plan.status, "PARTIAL")
        self.assertFalse(changed_plan.anchor_pass)
        self.assertNotIn(case30.protocol_id, changed_plan.pass_protocol_ids)

    def test_duplicate_and_unknown_observations_are_rejected(self):
        case5 = self.entries["case5"]
        duplicate = _observation(case5, "PASS")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analyze_g4_suite(self.plan, (duplicate, duplicate))

        unknown = replace(duplicate, protocol_id="unknown-g4-protocol")
        with self.assertRaisesRegex(ValueError, "unknown"):
            analyze_g4_suite(self.plan, (unknown,))

    def test_anchor_and_common_statistical_contract_cannot_drift(self):
        wrong_anchor = replace(
            self.config,
            anchor_protocol_id=self.entries["case5"].protocol_id,
        )
        with self.assertRaisesRegex(ValueError, "anchor must be case30"):
            build_g4_suite_plan(wrong_anchor, project_root=ROOT)

        original = G4ProtocolConfig.from_record(
            json.loads(CASE5_SPEC.read_text(encoding="utf-8"))
        )
        changed = replace(
            original,
            maximum_mean_cost_increase_fraction=0.03,
        )
        changed_plan = build_g4_protocol_plan(changed, project_root=ROOT)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            spec = root / "changed-spec.json"
            registration = root / "changed-registration.json"
            spec.write_text(json.dumps(changed.to_record()), encoding="utf-8")
            registration.write_text(json.dumps({
                "protocol_id": changed.protocol_id,
                "spec_path": str(spec),
                "plan_fingerprint": changed_plan.fingerprint,
            }), encoding="utf-8")
            protocols = list(self.config.protocols)
            protocols[0] = G4SuiteProtocol(
                protocol_id=changed.protocol_id,
                registration_path=str(registration),
                plan_fingerprint=changed_plan.fingerprint,
            )
            drifted = replace(self.config, protocols=tuple(protocols))
            with self.assertRaisesRegex(ValueError, "statistical contract"):
                build_g4_suite_plan(drifted, project_root=ROOT)

    def test_missing_raw_artifacts_assess_as_partial(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            protocols = tuple(
                replace(
                    entry,
                    expected_raw_artifact_path=str(
                        root / f"{entry.protocol_id}.json"
                    ),
                    expected_scenario_manifest_path=str(
                        root / f"{entry.protocol_id}-manifest.json"
                    ),
                )
                for entry in self.plan.protocols
            )
            result = assess_g4_suite_artifacts(
                replace(self.plan, protocols=protocols),
                project_root=ROOT,
            )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(len(result.ineligible_protocol_ids), 3)
        self.assertTrue(
            all(item.artifact_status == "MISSING" for item in result.observations)
        )

    def test_plan_only_cli_writes_no_assessment(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "g4-suite-output"
            stdout = io.StringIO()
            with (
                patch.object(suite_cli, "PROJECT_ROOT", ROOT),
                patch.object(suite_cli.sys, "argv", (
                    "assess_pglib_g4_suite.py",
                    "--suite-spec",
                    str(SUITE_SPEC),
                    "--output-root",
                    str(output),
                    "--plan-only",
                )),
                redirect_stdout(stdout),
            ):
                suite_cli.main()

            record = json.loads(stdout.getvalue())
            self.assertEqual(record["fingerprint"], self.plan.fingerprint)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
