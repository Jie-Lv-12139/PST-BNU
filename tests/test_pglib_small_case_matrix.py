import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

import pst_decomp.pglib_small_case_matrix as matrix_module
from experiments.run_pglib_small_case_matrix import _parser, main
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase
from pst_decomp.matpower_uncertainty import SpatialLoadGeneratorConfig
from pst_decomp.pglib_small_case_matrix import (
    NamedPublicationStudy,
    build_named_publication_study,
    parse_float_list,
    parse_integer_list,
    publication_case_path,
    publication_result_paths,
    run_named_publication_matrix,
)


class PGLibSmallCaseMatrixTests(unittest.TestCase):
    PILOT_REFERENCE = Path(
        "results/experiments/pglib_case30_pst2_comparators_pilot.json"
    )
    TRUTH_REFERENCE = Path(
        "results/experiments/"
        "pglib_case30_pst2_truth_closure_scheme-a.json"
    )
    CASE118_PILOT_REFERENCE = Path(
        "results/experiments/"
        "pglib_case118_pst4_comparators_scale-pst4-tap13-placement60s.json"
    )
    CASE5_COMPLETE_REFERENCE = Path(
        "results/experiments/pglib_case5_pst2_comparators.json"
    )
    CASE14_COMPLETE_REFERENCE = Path(
        "results/experiments/pglib_case14_comparators.json"
    )

    def test_case_names_resolve_to_versioned_inputs(self):
        self.assertEqual(
            publication_case_path("case14"),
            Path("data/pglib/v23.07/pglib_opf_case14_ieee.m"),
        )
        self.assertEqual(
            publication_case_path("case24"),
            Path("data/pglib/v23.07/pglib_opf_case24_ieee_rts.m"),
        )
        self.assertEqual(
            publication_case_path("case30"),
            Path("data/pglib/v23.07/pglib_opf_case30_ieee.m"),
        )
        self.assertEqual(
            publication_case_path("case39"),
            Path("data/pglib/v23.07/pglib_opf_case39_epri.m"),
        )
        self.assertEqual(
            publication_case_path("case57"),
            Path("data/pglib/v23.07/pglib_opf_case57_ieee.m"),
        )
        self.assertEqual(
            publication_case_path("case118"),
            Path("data/pglib/v23.07/pglib_opf_case118_ieee.m"),
        )
        with self.assertRaisesRegex(ValueError, "supported publication case"):
            publication_case_path("case9")

    def test_case24_input_has_pinned_identity_and_expected_mesh_scale(self):
        case_path = publication_case_path("case24")
        case = load_pglib_case(case_path)
        raw = case_path.read_bytes()
        manifest = json.loads((case_path.parent / "manifest.json").read_text())
        manifest_entry = manifest["files"][case_path.name]

        self.assertEqual(case.name, "pglib_opf_case24_ieee_rts")
        self.assertEqual(case.dataset_version, "v23.07")
        self.assertEqual(
            case.source_sha256,
            "5d4fc2d4a1a282f700c51747e592f5a5ac15fa6d5eadb7df7ae937bbe3063374",
        )
        self.assertEqual(len(case.buses), 24)
        self.assertEqual(len(case.generators), 33)
        self.assertEqual(len(case.branches), 38)
        self.assertEqual(case.cycle_rank, 15)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), case.source_sha256)
        self.assertEqual(
            hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest(),
            manifest_entry["git_blob_sha"],
        )
        self.assertEqual(
            manifest_entry["git_blob_sha"],
            "00b024c2e583b82452392514d2c22881c708ba7c",
        )

    def test_case57_input_has_pinned_identity_and_expected_mesh_scale(self):
        case = load_pglib_case(publication_case_path("case57"))

        self.assertEqual(case.name, "pglib_opf_case57_ieee")
        self.assertEqual(case.dataset_version, "v23.07")
        self.assertEqual(
            case.source_sha256,
            "aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22",
        )
        self.assertEqual(len(case.buses), 57)
        self.assertEqual(len(case.generators), 7)
        self.assertEqual(len(case.branches), 80)
        self.assertEqual(case.cycle_rank, 24)

    def test_case39_input_has_pinned_identity_and_expected_mesh_scale(self):
        case = load_pglib_case(publication_case_path("case39"))

        self.assertEqual(case.name, "pglib_opf_case39_epri")
        self.assertEqual(case.dataset_version, "v23.07")
        self.assertEqual(
            case.source_sha256,
            "83a1a6ec49c9a0533b51e928f6bd95b93aea745a620e5123bedcd88f716c286b",
        )
        self.assertEqual(len(case.buses), 39)
        self.assertEqual(len(case.generators), 10)
        self.assertEqual(len(case.branches), 46)
        self.assertEqual(case.cycle_rank, 8)

    def test_case118_input_has_pinned_identity_and_expected_mesh_scale(self):
        case_path = publication_case_path("case118")
        case = load_pglib_case(case_path)
        raw = case_path.read_bytes()
        manifest = json.loads((case_path.parent / "manifest.json").read_text())
        manifest_entry = manifest["files"][case_path.name]

        self.assertEqual(case.name, "pglib_opf_case118_ieee")
        self.assertEqual(case.dataset_version, "v23.07")
        self.assertEqual(
            case.source_sha256,
            "b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78",
        )
        self.assertEqual(len(case.buses), 118)
        self.assertEqual(len(case.generators), 54)
        self.assertEqual(len(case.branches), 186)
        self.assertEqual(case.cycle_rank, 69)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), case.source_sha256)
        self.assertEqual(
            hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest(),
            manifest_entry["git_blob_sha"],
        )
        self.assertEqual(
            manifest_entry["git_blob_sha"],
            "59f5b27205f8aff56339d9aa666460ce056e6482",
        )

    def test_cli_lists_are_strictly_parsed(self):
        self.assertEqual(parse_integer_list("-3,-2,-1,0,1,2,3"), (-3, -2, -1, 0, 1, 2, 3))
        self.assertEqual(parse_float_list("0.95,1,1.05"), (0.95, 1.0, 1.05))
        with self.assertRaisesRegex(ValueError, "integer list"):
            parse_integer_list("")
        with self.assertRaisesRegex(ValueError, "integer list"):
            parse_integer_list("-1,x,1")
        with self.assertRaisesRegex(ValueError, "finite number list"):
            parse_float_list("0.5,nan")
        with self.assertRaisesRegex(ValueError, "finite number list"):
            parse_float_list("")

    def test_cli_exposes_pilot_flags_without_changing_defaults(self):
        defaults = _parser().parse_args(("--case", "case30", "--taps=-1,0,1"))
        self.assertEqual(defaults.placement_baseline_policy, "strict_optimal")
        self.assertEqual(defaults.placement_time_limit_seconds, 300.0)
        self.assertEqual(defaults.direct_time_limit_seconds, 300.0)
        self.assertEqual(defaults.direct_ac_time_limit_seconds, 60.0)
        self.assertEqual(defaults.direct_relative_gap_tolerance, 1e-6)
        self.assertIsNone(defaults.direct_pobbt_time_limit_seconds)
        self.assertEqual(defaults.baseline_ac_time_limit_seconds, 300.0)
        self.assertEqual(defaults.truth_ac_time_limit_seconds, 300.0)
        self.assertEqual(defaults.truth_ac_parallel_workers, 1)
        self.assertEqual(defaults.truth_ac_parallel_backend, "auto")
        self.assertEqual(defaults.truth_ac_solver_threads_per_worker, 1)
        self.assertEqual(defaults.truth_global_gap_tolerance, 1e-6)
        self.assertFalse(defaults.record_truth_tap_audit)
        self.assertIsNone(defaults.comparison_core_budget)
        self.assertIsNone(defaults.placement_reference_artifact)
        self.assertIsNone(defaults.truth_reference_artifact)
        self.assertEqual(defaults.luo_max_wall_seconds, 1800.0)
        self.assertIsNone(defaults.luo_max_iterations)
        self.assertEqual(defaults.luo_relative_gap_tolerance, 1e-6)
        self.assertEqual(defaults.oracle_ac_time_limit_seconds, 300.0)
        self.assertEqual(defaults.obbt_solver_name, "GUROBI_NATIVE")
        self.assertEqual(defaults.obbt_solver_threads, 1)
        self.assertEqual(defaults.perspective_obbt_wall_fraction, 0.5)
        self.assertEqual(defaults.perspective_anchor_interaction_order, 1)
        self.assertIsNone(defaults.fractional_reanchor_interaction_order)
        self.assertEqual(defaults.fractional_reanchor_max_rounds, 1)
        self.assertEqual(defaults.branching_certificate_wall_fraction, 0.0)
        self.assertEqual(defaults.scenario_load_multipliers, (1.0,))
        self.assertIsNone(defaults.nominal_probabilities)
        self.assertEqual(defaults.total_variation_radius, 0.0)
        self.assertIsNone(defaults.artifact_suffix)

        case57 = _parser().parse_args(("--case", "case57", "--taps=-1,0,1"))
        self.assertEqual(case57.case, "case57")

        case39 = _parser().parse_args(("--case", "case39", "--taps=-1,0,1"))
        self.assertEqual(case39.case, "case39")

        case118 = _parser().parse_args(("--case", "case118", "--taps=-1,0,1"))
        self.assertEqual(case118.case, "case118")

        pilot = _parser().parse_args((
            "--case",
            "case30",
            "--taps=-1,0,1",
            "--placement-baseline-policy",
            "feasible_incumbent_pilot",
            "--placement-time-limit-seconds",
            "47",
            "--direct-time-limit-seconds",
            "19",
            "--direct-ac-time-limit-seconds",
            "7",
            "--direct-relative-gap-tolerance",
            "0.01",
            "--direct-pobbt-time-limit-seconds",
            "13",
            "--baseline-ac-time-limit-seconds",
            "11",
            "--scenario-load-multipliers",
            "0.95,1.05",
            "--nominal-probabilities",
            "0.7,0.3",
            "--total-variation-radius",
            "0.2",
            "--artifact-suffix",
            "pilot",
        ))
        self.assertEqual(pilot.placement_baseline_policy, "feasible_incumbent_pilot")
        self.assertEqual(pilot.placement_time_limit_seconds, 47.0)
        self.assertEqual(pilot.direct_time_limit_seconds, 19.0)
        self.assertEqual(pilot.direct_ac_time_limit_seconds, 7.0)
        self.assertEqual(pilot.direct_relative_gap_tolerance, 0.01)
        self.assertEqual(pilot.direct_pobbt_time_limit_seconds, 13.0)
        self.assertEqual(pilot.baseline_ac_time_limit_seconds, 11.0)
        self.assertEqual(pilot.scenario_load_multipliers, (0.95, 1.05))
        self.assertEqual(pilot.nominal_probabilities, (0.7, 0.3))
        self.assertEqual(pilot.total_variation_radius, 0.2)
        self.assertEqual(pilot.artifact_suffix, "pilot")

        referenced = _parser().parse_args((
            "--case",
            "case30",
            "--taps=-1,0,1",
            "--placement-reference-artifact",
            str(self.PILOT_REFERENCE),
            "--truth-reference-artifact",
            str(self.TRUTH_REFERENCE),
            "--luo-max-wall-seconds",
            "43",
            "--luo-max-iterations",
            "2",
            "--luo-relative-gap-tolerance",
            "0.01",
            "--oracle-ac-time-limit-seconds",
            "17",
            "--perspective-obbt-wall-fraction",
            "0.25",
            "--perspective-anchor-interaction-order",
            "2",
            "--fractional-reanchor-interaction-order",
            "3",
            "--fractional-reanchor-max-rounds",
            "4",
            "--branching-certificate-wall-fraction",
            "0.2",
            "--truth-ac-time-limit-seconds",
            "19",
            "--truth-global-gap-tolerance",
            "0.0001",
            "--record-truth-tap-audit",
        ))
        self.assertEqual(referenced.placement_baseline_policy, "strict_optimal")
        self.assertEqual(referenced.placement_time_limit_seconds, 300.0)
        self.assertEqual(referenced.placement_reference_artifact, self.PILOT_REFERENCE)
        self.assertEqual(referenced.truth_reference_artifact, self.TRUTH_REFERENCE)
        self.assertEqual(referenced.luo_max_wall_seconds, 43.0)
        self.assertEqual(referenced.luo_max_iterations, 2)
        self.assertEqual(referenced.luo_relative_gap_tolerance, 0.01)
        self.assertEqual(referenced.oracle_ac_time_limit_seconds, 17.0)
        self.assertEqual(referenced.perspective_obbt_wall_fraction, 0.25)
        self.assertEqual(referenced.perspective_anchor_interaction_order, 2)
        self.assertEqual(referenced.fractional_reanchor_interaction_order, 3)
        self.assertEqual(referenced.fractional_reanchor_max_rounds, 4)
        self.assertEqual(
            referenced.branching_certificate_wall_fraction,
            0.2,
        )
        self.assertEqual(referenced.truth_ac_time_limit_seconds, 19.0)
        self.assertEqual(referenced.truth_global_gap_tolerance, 1e-4)
        self.assertTrue(referenced.record_truth_tap_audit)

    def test_result_paths_are_stable_and_case_specific(self):
        raw, report = publication_result_paths("case14")
        multi_raw, multi_report = publication_result_paths("case5", pst_count=2)
        case57_raw, case57_report = publication_result_paths(
            "case57",
            pst_count=4,
        )
        case118_raw, case118_report = publication_result_paths(
            "case118",
            pst_count=4,
        )

        self.assertEqual(raw, Path("results/experiments/pglib_case14_comparators.json"))
        self.assertEqual(report, Path("results/experiments/pglib_case14_comparators.md"))
        self.assertEqual(
            multi_raw,
            Path("results/experiments/pglib_case5_pst2_comparators.json"),
        )
        self.assertEqual(
            multi_report,
            Path("results/experiments/pglib_case5_pst2_comparators.md"),
        )
        self.assertEqual(
            case57_raw,
            Path("results/experiments/pglib_case57_pst4_comparators.json"),
        )
        self.assertEqual(
            case57_report,
            Path("results/experiments/pglib_case57_pst4_comparators.md"),
        )
        self.assertEqual(
            case118_raw,
            Path("results/experiments/pglib_case118_pst4_comparators.json"),
        )
        self.assertEqual(
            case118_report,
            Path("results/experiments/pglib_case118_pst4_comparators.md"),
        )

    def test_pilot_suffix_is_separate_and_strictly_validated(self):
        raw, report = publication_result_paths(
            "case30",
            pst_count=2,
            artifact_suffix="pilot",
        )

        self.assertEqual(
            raw,
            Path("results/experiments/pglib_case30_pst2_comparators_pilot.json"),
        )
        self.assertEqual(
            report,
            Path("results/experiments/pglib_case30_pst2_comparators_pilot.md"),
        )
        for invalid in ("", "Pilot", "../pilot", "pilot.json", "_pilot", "pilot_", 123):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "artifact suffix"):
                    publication_result_paths(
                        "case30",
                        pst_count=2,
                        artifact_suffix=invalid,
                    )

    def test_named_writer_threads_artifact_suffix(self):
        result = SimpleNamespace(pst_count=2, to_json=lambda: "{}\n")
        raw = Path("results/experiments/test_case30_pilot.json")
        report = Path("results/experiments/test_case30_pilot.md")
        with (
            patch.object(
                matrix_module,
                "publication_result_paths",
                return_value=(raw, report),
            ) as result_paths,
            patch.object(
                matrix_module,
                "render_pglib_publication_benchmark_report",
                return_value="pilot report\n",
            ),
            patch.object(Path, "mkdir") as mkdir,
            patch.object(Path, "write_text") as write_text,
        ):
            written = matrix_module.write_named_publication_matrix(
                "case30",
                result,
                artifact_suffix="pilot",
            )

        result_paths.assert_called_once_with(
            "case30",
            pst_count=2,
            artifact_suffix="pilot",
        )
        mkdir.assert_called_once_with(parents=True, exist_ok=True)
        write_text.assert_has_calls((
            call("{}\n", encoding="utf-8"),
            call("pilot report\n", encoding="utf-8"),
        ))
        self.assertEqual(written, (raw, report))

    def test_case5_multi_pst_uses_the_same_zero_tap_placement_rule(self):
        named = build_named_publication_study(
            "case5",
            pst_count=2,
            tap_values=(-1, 0, 1),
        )

        self.assertEqual(len(named.study.pst_devices), 2)
        self.assertEqual(named.placement_evidence.rule, "zero_tap_ac_loading")
        self.assertEqual(named.placement_evidence.information_scope, "zero_tap_ac_only")

    def test_named_study_threads_pilot_policy_budget_and_baseline(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        baseline_ac = object()
        publication = SimpleNamespace(
            study=study,
            placement=object(),
            baseline_ac=baseline_ac,
        )
        with patch.object(
            matrix_module,
            "build_publication_study",
            return_value=publication,
        ) as build_publication:
            named = build_named_publication_study(
                "case30",
                pst_count=2,
                tap_values=(-1, 0, 1),
                placement_baseline_policy="feasible_incumbent_pilot",
                placement_time_limit_seconds=47.0,
            )

        build_publication.assert_called_once_with(
            Path("data/pglib/v23.07/pglib_opf_case30_ieee.m"),
            pst_count=2,
            tap_values=(-1, 0, 1),
            baseline_time_limit_seconds=47.0,
            placement_baseline_policy="feasible_incumbent_pilot",
        )
        self.assertIs(named.study, study)
        self.assertIs(named.placement_evidence, publication.placement)
        self.assertEqual(named.baseline_ac.network_name, study.network.name)
        self.assertEqual(named.baseline_ac.dataset_version, study.network.dataset_version)
        self.assertEqual(named.baseline_ac.source_sha256, study.network.source_sha256)
        self.assertIs(named.baseline_ac.ac_result, baseline_ac)

    def test_referenced_case30_study_is_audited_and_bypasses_placement_ac(self):
        expected_sha = hashlib.sha256(self.PILOT_REFERENCE.read_bytes()).hexdigest()
        with patch.object(
            matrix_module,
            "build_publication_study",
            side_effect=AssertionError("reference path repeated placement AC"),
        ) as build_publication:
            named = build_named_publication_study(
                "case30",
                pst_count=2,
                tap_values=(-1, 0, 1),
                placement_reference_artifact=self.PILOT_REFERENCE,
            )

        build_publication.assert_not_called()
        self.assertEqual(
            tuple(device.branch_index for device in named.study.pst_devices),
            (0, 17),
        )
        self.assertIsNone(named.baseline_ac)
        self.assertEqual(
            named.placement_evidence.rule,
            "predeclared_from_audited_pilot_artifact",
        )
        self.assertIn("physical_audit=PASS", named.placement_evidence.information_scope)
        self.assertIn(
            "zero_tap_ac_feasible_incumbent_not_global_truth",
            named.placement_evidence.information_scope,
        )
        self.assertIn(expected_sha, named.placement_evidence.information_scope)
        self.assertEqual(named.placement_reference_path, str(self.PILOT_REFERENCE))
        self.assertEqual(named.placement_reference_sha256, expected_sha)

    def test_referenced_case118_study_matches_byte_exact_official_input(self):
        expected_sha = hashlib.sha256(
            self.CASE118_PILOT_REFERENCE.read_bytes()
        ).hexdigest()
        with patch.object(
            matrix_module,
            "build_publication_study",
            side_effect=AssertionError("reference path repeated placement AC"),
        ) as build_publication:
            named = build_named_publication_study(
                "case118",
                pst_count=4,
                tap_values=tuple(range(-6, 7)),
                placement_reference_artifact=self.CASE118_PILOT_REFERENCE,
            )

        build_publication.assert_not_called()
        self.assertEqual(
            tuple(device.branch_index for device in named.study.pst_devices),
            (105, 162, 104, 154),
        )
        self.assertEqual(
            named.study.network.source_sha256,
            "b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78",
        )
        self.assertEqual(named.placement_reference_sha256, expected_sha)
        self.assertEqual(
            expected_sha,
            "c30836323bff384ea639e30864901c6fade5afcd4066ba67b497f7c83a6afbda",
        )

    def test_complete_benchmark_reference_uses_zero_tap_placement_firewall(self):
        cases = (
            (
                "case5",
                2,
                (-1, 0, 1),
                self.CASE5_COMPLETE_REFERENCE,
                (5, 2),
            ),
            (
                "case14",
                1,
                tuple(range(-3, 4)),
                self.CASE14_COMPLETE_REFERENCE,
                (1,),
            ),
        )
        for case_name, pst_count, taps, path, branches in cases:
            with self.subTest(case=case_name):
                named = build_named_publication_study(
                    case_name,
                    pst_count=pst_count,
                    tap_values=taps,
                    placement_reference_artifact=path,
                )

                self.assertEqual(
                    tuple(
                        device.branch_index
                        for device in named.study.pst_devices
                    ),
                    branches,
                )
                self.assertEqual(
                    named.placement_evidence.rule,
                    "predeclared_from_zero_tap_firewalled_artifact",
                )
                self.assertIn(
                    "reference_information_firewall="
                    "identity_placement_scores_and_b0_only",
                    named.placement_evidence.information_scope,
                )
                self.assertEqual(
                    named.placement_reference_sha256,
                    hashlib.sha256(path.read_bytes()).hexdigest(),
                )

    def test_complete_reference_truth_fields_cannot_change_placement(self):
        payload = json.loads(
            self.CASE5_COMPLETE_REFERENCE.read_text(encoding="utf-8")
        )
        changed = copy.deepcopy(payload)
        changed["truth_tap_vector"] = [999, 999]
        changed["truth_objective"] = -1e99
        b1 = next(row for row in changed["rows"] if row["method"] == "B1")
        b1["tap_vector"] = [999, 999]
        with patch.object(
            matrix_module,
            "_read_reference_artifact",
            return_value=(changed, "a" * 64),
        ):
            named = build_named_publication_study(
                "case5",
                pst_count=2,
                tap_values=(-1, 0, 1),
                placement_reference_artifact=self.CASE5_COMPLETE_REFERENCE,
            )

        self.assertEqual(
            tuple(device.branch_index for device in named.study.pst_devices),
            (5, 2),
        )

    def test_complete_reference_rejects_nonzero_information_or_open_b0_gap(self):
        payload = json.loads(
            self.CASE5_COMPLETE_REFERENCE.read_text(encoding="utf-8")
        )
        invalid_payloads = {
            "scope": {
                **payload,
                "placement_information_scope": "truth_tap_used",
            },
            "rule": {**payload, "placement_rule": "predeclared_external"},
        }
        open_gap = copy.deepcopy(payload)
        b0 = next(row for row in open_gap["rows"] if row["method"] == "B0")
        b0["lower_bound"] = 0.0
        b0["gap_percent"] = 100.0
        invalid_payloads["b0_gap"] = open_gap
        truth_path = copy.deepcopy(payload)
        b0 = next(row for row in truth_path["rows"] if row["method"] == "B0")
        b0["active_path_uses_exhaustive_truth"] = True
        invalid_payloads["truth_path"] = truth_path

        for label, invalid in invalid_payloads.items():
            with self.subTest(label=label), patch.object(
                matrix_module,
                "_read_reference_artifact",
                return_value=(invalid, "a" * 64),
            ):
                with self.assertRaisesRegex(ValueError, "placement reference"):
                    build_named_publication_study(
                        "case5",
                        pst_count=2,
                        tap_values=(-1, 0, 1),
                        placement_reference_artifact=(
                            self.CASE5_COMPLETE_REFERENCE
                        ),
                    )

    def test_reference_rejects_mismatched_shape_identity_and_physics(self):
        payload = json.loads(self.PILOT_REFERENCE.read_text(encoding="utf-8"))
        invalid_payloads = {
            "shape": [],
            "case": {**payload, "case": "pglib_opf_case14_ieee"},
            "dataset": {**payload, "dataset_version": "v0"},
            "source": {**payload, "source_sha256": "f" * 64},
            "pst_count": {**payload, "pst_count": 1},
            "tap_domains": {**payload, "tap_domains": [[-2, 0, 2]] * 2},
            "direct_cost": {**payload, "direct_tap_cost": 1.0},
            "cycle_flag": {**payload, "pst_on_cycle": False},
            "status": {**payload, "status": "PASS"},
            "tap_steps": {**payload, "tap_steps_deg": [2.0, 2.0]},
            "endpoints": {**payload, "pst_endpoints": [[1, 3], [12, 15]]},
            "audit": {
                **payload,
                "placement_information_scope": (
                    "zero_tap_ac_feasible_incumbent_not_global_truth"
                ),
            },
            "global_truth": {
                **payload,
                "placement_information_scope": "physical_audit=PASS",
            },
        }
        score_mismatch = copy.deepcopy(payload)
        score_mismatch["placement_scores"][0]["branch_index"] = 17
        invalid_payloads["first_scores"] = score_mismatch
        ineligible = copy.deepcopy(payload)
        ineligible["pst_branch_indices"][0] = 11
        ineligible["placement_scores"][0]["branch_index"] = 11
        invalid_payloads["eligible"] = ineligible
        with_b1 = copy.deepcopy(payload)
        with_b1["rows"] = [*with_b1["rows"], {"method": "B1"}]
        invalid_payloads["b1"] = with_b1
        for label, update in (
            ("b0_status", {"status": "PARTIAL"}),
            ("b0_tap", {"tap_vector": [1, 0]}),
            ("b0_residual", {"ac_balance_residual": 1e-3}),
            ("b0_violation", {"max_limit_violation": 1e-3}),
        ):
            changed = copy.deepcopy(payload)
            b0_index = next(
                index for index, row in enumerate(changed["rows"])
                if row["method"] == "B0"
            )
            changed["rows"][b0_index] = {
                **changed["rows"][b0_index],
                **update,
            }
            invalid_payloads[label] = changed
        without_b0 = copy.deepcopy(payload)
        without_b0["rows"] = [
            row for row in without_b0["rows"] if row["method"] != "B0"
        ]
        invalid_payloads["b0_missing"] = without_b0
        for field in (
            "configured_placement_time_limit_seconds",
            "baseline_status",
            "physical_audit_tolerance",
        ):
            changed = copy.deepcopy(payload)
            changed["placement_information_scope"] = ";".join(
                token for token in changed["placement_information_scope"].split(";")
                if not token.startswith(f"{field}=")
            )
            invalid_payloads[f"scope_{field}"] = changed

        for label, invalid in invalid_payloads.items():
            with self.subTest(label=label):
                with patch.object(
                    matrix_module,
                    "_read_reference_artifact",
                    return_value=(invalid, "a" * 64),
                ):
                    with self.assertRaisesRegex(ValueError, "placement reference"):
                        build_named_publication_study(
                            "case30",
                            pst_count=2,
                            tap_values=(-1, 0, 1),
                            placement_reference_artifact=self.PILOT_REFERENCE,
                        )

    def test_reference_rejects_ignored_nondefault_placement_settings(self):
        cases = (
            ({"placement_baseline_policy": "feasible_incumbent_pilot"}, "policy"),
            ({"placement_time_limit_seconds": 301.0}, "time limit"),
        )
        for kwargs, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(
                    ValueError,
                    f"placement reference.*{message}",
                ):
                    build_named_publication_study(
                        "case30",
                        pst_count=2,
                        tap_values=(-1, 0, 1),
                        placement_reference_artifact=self.PILOT_REFERENCE,
                        **kwargs,
                    )

    def test_named_runner_threads_pilot_and_direct_budgets_with_strict_defaults(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=object(),
        )
        sentinel = object()
        cases = (
            ({}, "strict_optimal", 300.0, 300.0, 60.0, 1800.0, 300.0),
            (
                {
                    "placement_baseline_policy": "feasible_incumbent_pilot",
                    "placement_time_limit_seconds": 41.0,
                    "direct_time_limit_seconds": 17.0,
                    "direct_ac_time_limit_seconds": 7.0,
                    "direct_pobbt_time_limit_seconds": 11.0,
                    "luo_max_wall_seconds": 43.0,
                    "oracle_ac_time_limit_seconds": 13.0,
                    "perspective_obbt_wall_fraction": 0.25,
                },
                "feasible_incumbent_pilot",
                41.0,
                17.0,
                7.0,
                43.0,
                13.0,
            ),
        )
        for (
            kwargs,
            expected_policy,
            expected_placement_time,
            expected_direct_time,
            expected_direct_ac_time,
            expected_luo_wall,
            expected_oracle_time,
        ) in cases:
            with self.subTest(policy=expected_policy):
                with (
                    patch.object(
                        matrix_module,
                        "build_named_publication_study",
                        return_value=named,
                    ) as build_named,
                    patch.object(
                        matrix_module,
                        "run_pglib_publication_benchmark",
                        return_value=sentinel,
                    ) as run_benchmark,
                ):
                    result = run_named_publication_matrix(
                        "case30",
                        tap_values=(-1, 0, 1),
                        pst_count=2,
                        methods=("B0", "B2"),
                        **kwargs,
                    )

                self.assertIs(result, sentinel)
                build_named.assert_called_once_with(
                    "case30",
                    pst_count=2,
                    tap_values=(-1, 0, 1),
                    placement_baseline_policy=expected_policy,
                    placement_time_limit_seconds=expected_placement_time,
                    placement_reference_artifact=None,
                )
                self.assertIs(
                    run_benchmark.call_args.kwargs["precomputed_zero_tap_ac"],
                    named.baseline_ac,
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs["direct_time_limit_seconds"],
                    expected_direct_time,
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs[
                        "direct_ac_time_limit_seconds"
                    ],
                    expected_direct_ac_time,
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs[
                        "direct_relative_gap_tolerance"
                    ],
                    kwargs.get("direct_relative_gap_tolerance", 1e-6),
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs[
                        "direct_pobbt_time_limit_seconds"
                    ],
                    kwargs.get("direct_pobbt_time_limit_seconds"),
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs["luo_max_wall_seconds"],
                    expected_luo_wall,
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs[
                        "luo_relative_gap_tolerance"
                    ],
                    kwargs.get("luo_relative_gap_tolerance", 1e-6),
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs["oracle_ac_time_limit_seconds"],
                    expected_oracle_time,
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs[
                        "perspective_obbt_wall_fraction"
                    ],
                    kwargs.get("perspective_obbt_wall_fraction", 0.5),
                )

    def test_referenced_b5_runner_records_budgets_and_has_no_b1_side_effect(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        sentinel = object()
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ) as build_named,
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=sentinel,
            ) as run_benchmark,
            patch.object(
                MatpowerPSTCase,
                "tap_vectors",
                side_effect=AssertionError("referenced B5 materialized Cartesian taps"),
            ) as tap_vectors,
        ):
            result = run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B5",),
                max_spatial_nodes=7,
                placement_reference_artifact=self.PILOT_REFERENCE,
                luo_max_wall_seconds=43.0,
                luo_relative_gap_tolerance=0.01,
                oracle_ac_time_limit_seconds=17.0,
                perspective_obbt_wall_fraction=0.25,
            )

        self.assertIs(result, sentinel)
        tap_vectors.assert_not_called()
        build_named.assert_called_once_with(
            "case30",
            pst_count=2,
            tap_values=(-1, 0, 1),
            placement_baseline_policy="strict_optimal",
            placement_time_limit_seconds=300.0,
            placement_reference_artifact=self.PILOT_REFERENCE,
        )
        self.assertIsNone(
            run_benchmark.call_args.kwargs["precomputed_zero_tap_ac"]
        )
        self.assertEqual(
            run_benchmark.call_args.kwargs["run_configuration"],
            {
                "placement_reference_artifact": str(self.PILOT_REFERENCE),
                "placement_reference_sha256": "a" * 64,
                "luo_max_wall_seconds": 43.0,
                "luo_relative_gap_tolerance": 0.01,
                "oracle_ac_time_limit_seconds": 17.0,
                "scenario_parallel_workers": 1,
                "scenario_parallel_backend": "auto",
                "ac_solver_threads_per_worker": 1,
                "obbt_solver_name": "CLARABEL",
                "obbt_solver_threads": 1,
                "perspective_obbt_wall_fraction": 0.25,
                "perspective_anchor_interaction_order": 1,
                "max_spatial_nodes_requested": 7,
                "effective_main_loop_max_spatial_nodes_by_method": '{"B5":1}',
            },
        )

    def test_named_runner_threads_one_multiscenario_definition_to_all_methods(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=None,
            baseline_ac=object(),
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B0", "B2", "B5", "M"),
                scenario_load_multipliers=(0.95, 1.0, 1.05),
                nominal_probabilities=(0.2, 0.5, 0.3),
                total_variation_radius=0.2,
                baseline_ac_time_limit_seconds=11.0,
            )

        kwargs = run_benchmark.call_args.kwargs
        self.assertEqual(
            kwargs["scenario_load_multipliers"],
            (0.95, 1.0, 1.05),
        )
        self.assertEqual(kwargs["nominal_probabilities"], (0.2, 0.5, 0.3))
        self.assertEqual(kwargs["total_variation_radius"], 0.2)
        self.assertEqual(kwargs["baseline_ac_time_limit_seconds"], 11.0)
        self.assertIsNone(kwargs["precomputed_zero_tap_ac"])

    def test_named_runner_builds_one_spatial_manifest_for_all_methods(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=None,
            baseline_ac=object(),
        )
        config = SpatialLoadGeneratorConfig(scenario_count=3, seed=101)
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B0", "B2", "B5", "M"),
                spatial_load_generator_config=config,
                total_variation_radius=0.1,
            )

        kwargs = run_benchmark.call_args.kwargs
        scenario_set = kwargs["load_scenario_set"]
        self.assertEqual(scenario_set.role, "TRAIN")
        self.assertEqual(len(scenario_set.scenarios), 3)
        self.assertEqual(
            dict(scenario_set.generator_configuration)["seed"],
            101,
        )
        self.assertEqual(kwargs["total_variation_radius"], 0.1)
        self.assertIsNone(kwargs["precomputed_zero_tap_ac"])

    def test_mixed_b5_m_run_config_records_effective_nodes_and_omits_non_luo(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B0", "B2", "B5", "M"),
                max_spatial_nodes=9,
                placement_reference_artifact=self.PILOT_REFERENCE,
            )

        configuration = run_benchmark.call_args.kwargs["run_configuration"]
        self.assertNotIn("max_spatial_nodes", configuration)
        self.assertEqual(configuration["direct_time_limit_seconds"], 300.0)
        self.assertEqual(configuration["luo_max_wall_seconds"], 1800.0)
        self.assertEqual(configuration["oracle_ac_time_limit_seconds"], 300.0)
        self.assertEqual(configuration["perspective_obbt_wall_fraction"], 0.5)
        self.assertEqual(configuration["max_spatial_nodes_requested"], 9)
        self.assertEqual(
            json.loads(
                configuration["effective_main_loop_max_spatial_nodes_by_method"]
            ),
            {"B5": 1, "M": 9},
        )
        self.assertNotIn(
            "effective_certificate_max_spatial_nodes_by_method",
            configuration,
        )

    def test_referenced_b2_run_config_records_only_active_direct_budget(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B0", "B2"),
                max_spatial_nodes=9,
                direct_time_limit_seconds=19.0,
                direct_pobbt_time_limit_seconds=13.0,
                comparison_core_budget=5,
                placement_reference_artifact=self.PILOT_REFERENCE,
                luo_max_wall_seconds=43.0,
                oracle_ac_time_limit_seconds=17.0,
            )

        self.assertEqual(
            run_benchmark.call_args.kwargs["run_configuration"],
            {
                "placement_reference_artifact": str(self.PILOT_REFERENCE),
                "placement_reference_sha256": "a" * 64,
                "direct_time_limit_seconds": 19.0,
                "direct_ac_time_limit_seconds": 60.0,
                "direct_relative_gap_tolerance": 1e-6,
                "direct_pobbt_time_limit_seconds": 13.0,
                "comparison_core_budget": 5,
                "comparison_resource_policy": (
                    "stagewise_concurrency_not_above_declared_core_budget"
                ),
            },
        )

    def test_referenced_b1_run_config_records_only_active_truth_budget(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B1",),
                placement_reference_artifact=self.PILOT_REFERENCE,
                truth_ac_time_limit_seconds=19.0,
                truth_global_gap_tolerance=1e-4,
                record_truth_tap_audit=True,
            )

        kwargs = run_benchmark.call_args.kwargs
        self.assertEqual(kwargs["truth_ac_time_limit_seconds"], 19.0)
        self.assertEqual(kwargs["truth_global_gap_tolerance"], 1e-4)
        self.assertTrue(kwargs["record_truth_tap_audit"])
        self.assertEqual(
            kwargs["run_configuration"],
            {
                "placement_reference_artifact": str(self.PILOT_REFERENCE),
                "placement_reference_sha256": "a" * 64,
                "truth_ac_time_limit_seconds": 19.0,
                "truth_ac_parallel_workers": 1,
                "truth_ac_parallel_backend": "auto",
                "truth_ac_solver_threads_per_worker": 1,
                "truth_global_gap_tolerance": 1e-4,
                "record_truth_tap_audit": "true",
            },
        )

    def test_referenced_default_b1_preserves_legacy_run_configuration(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B1",),
                placement_reference_artifact=self.PILOT_REFERENCE,
            )

        self.assertEqual(
            run_benchmark.call_args.kwargs["run_configuration"],
            {
                "placement_reference_artifact": str(self.PILOT_REFERENCE),
                "placement_reference_sha256": "a" * 64,
            },
        )

    def test_strict_truth_reference_is_loaded_once_and_recorded(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        truth_reference = SimpleNamespace(
            artifact_path=str(self.TRUTH_REFERENCE),
            artifact_sha256="b" * 64,
            claim_scope="STRICT_B1_AC_KOCUK_TRUTH_CLOSURE",
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "load_precomputed_pglib_truth_audit",
                return_value=truth_reference,
            ) as load_truth,
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B1", "B5"),
                max_spatial_nodes=7,
                placement_reference_artifact=self.PILOT_REFERENCE,
                truth_reference_artifact=self.TRUTH_REFERENCE,
                record_truth_tap_audit=True,
                luo_max_wall_seconds=43.0,
                oracle_ac_time_limit_seconds=17.0,
            )

        load_truth.assert_called_once_with(self.TRUTH_REFERENCE)
        kwargs = run_benchmark.call_args.kwargs
        self.assertIs(kwargs["precomputed_truth_audit"], truth_reference)
        self.assertEqual(
            kwargs["run_configuration"],
            {
                "placement_reference_artifact": str(self.PILOT_REFERENCE),
                "placement_reference_sha256": "a" * 64,
                "truth_reference_artifact": str(self.TRUTH_REFERENCE),
                "truth_reference_sha256": "b" * 64,
                "truth_reference_claim_scope": (
                    "STRICT_B1_AC_KOCUK_TRUTH_CLOSURE"
                ),
                "record_truth_tap_audit": "true",
                "luo_max_wall_seconds": 43.0,
                "oracle_ac_time_limit_seconds": 17.0,
                "scenario_parallel_workers": 1,
                "scenario_parallel_backend": "auto",
                "ac_solver_threads_per_worker": 1,
                "obbt_solver_name": "CLARABEL",
                "obbt_solver_threads": 1,
                "perspective_obbt_wall_fraction": 0.5,
                "perspective_anchor_interaction_order": 1,
                "max_spatial_nodes_requested": 7,
                "effective_main_loop_max_spatial_nodes_by_method": '{"B5":1}',
            },
        )
        self.assertNotIn("truth_ac_time_limit_seconds", kwargs["run_configuration"])

    def test_truth_reference_rejects_live_b1_budget_overrides(self):
        for kwargs in (
            {"truth_ac_time_limit_seconds": 17.0},
            {"truth_global_gap_tolerance": 1e-3},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaisesRegex(
                    ValueError,
                    "truth reference.*live truth-audit",
                ):
                    run_named_publication_matrix(
                        "case30",
                        tap_values=(-1, 0, 1),
                        pst_count=2,
                        methods=("B1",),
                        placement_reference_artifact=self.PILOT_REFERENCE,
                        truth_reference_artifact=self.TRUTH_REFERENCE,
                        **kwargs,
                    )

    def test_truth_reference_requires_the_b1_comparator(self):
        with self.assertRaisesRegex(ValueError, "truth reference.*B1"):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B5",),
                placement_reference_artifact=self.PILOT_REFERENCE,
                truth_reference_artifact=self.TRUTH_REFERENCE,
            )

    def test_requested_one_certificate_limits_are_separate_for_mixed_methods(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=None,
            placement_reference_path=str(self.PILOT_REFERENCE),
            placement_reference_sha256="a" * 64,
        )
        with (
            patch.object(
                matrix_module,
                "build_named_publication_study",
                return_value=named,
            ),
            patch.object(
                matrix_module,
                "run_pglib_publication_benchmark",
                return_value=object(),
            ) as run_benchmark,
        ):
            run_named_publication_matrix(
                "case30",
                tap_values=(-1, 0, 1),
                pst_count=2,
                methods=("B0", "B3", "B4", "B5", "M"),
                max_spatial_nodes=1,
                require_branching_certificate=True,
                placement_reference_artifact=self.PILOT_REFERENCE,
            )

        configuration = run_benchmark.call_args.kwargs["run_configuration"]
        self.assertEqual(configuration["max_spatial_nodes_requested"], 1)
        self.assertEqual(
            json.loads(
                configuration["effective_main_loop_max_spatial_nodes_by_method"]
            ),
            {"B3": 1, "B4": 1, "B5": 1, "M": 1},
        )
        self.assertEqual(
            json.loads(
                configuration["effective_certificate_max_spatial_nodes_by_method"]
            ),
            {"B4": 3, "M": 3},
        )

    def test_cli_threads_reference_and_luo_budgets_to_runner(self):
        sentinel = SimpleNamespace(case="pglib_opf_case30_ieee", status="PARTIAL")
        argv = (
            "run_pglib_small_case_matrix.py",
            "--case",
            "case30",
            "--taps=-1,0,1",
            "--pst-count",
            "2",
            "--methods",
            "B5",
            "--placement-reference-artifact",
            str(self.PILOT_REFERENCE),
            "--truth-reference-artifact",
            str(self.TRUTH_REFERENCE),
            "--luo-max-wall-seconds",
            "43",
            "--luo-max-iterations",
            "2",
            "--luo-relative-gap-tolerance",
            "0.01",
            "--oracle-ac-time-limit-seconds",
            "17",
            "--direct-pobbt-time-limit-seconds",
            "13",
            "--comparison-core-budget",
            "5",
            "--perspective-obbt-wall-fraction",
            "0.25",
            "--perspective-anchor-interaction-order",
            "2",
            "--fractional-reanchor-interaction-order",
            "3",
            "--fractional-reanchor-max-rounds",
            "4",
            "--branching-certificate-wall-fraction",
            "0.2",
            "--scenario-load-multipliers",
            "0.95,1.05",
            "--nominal-probabilities",
            "0.7,0.3",
            "--total-variation-radius",
            "0.2",
            "--baseline-ac-time-limit-seconds",
            "11",
            "--max-spatial-nodes",
            "7",
            "--warm-up",
        )
        with (
            patch.object(sys, "argv", argv),
            patch(
                "experiments.run_pglib_small_case_matrix.run_named_publication_matrix",
                return_value=sentinel,
            ) as run_matrix,
            patch("builtins.print"),
        ):
            main()

        self.assertEqual(run_matrix.call_args.kwargs["methods"], ("B5",))
        self.assertEqual(
            run_matrix.call_args.kwargs["placement_reference_artifact"],
            self.PILOT_REFERENCE,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["truth_reference_artifact"],
            self.TRUTH_REFERENCE,
        )
        self.assertEqual(run_matrix.call_args.kwargs["luo_max_wall_seconds"], 43.0)
        self.assertEqual(run_matrix.call_args.kwargs["luo_max_iterations"], 2)
        self.assertEqual(
            run_matrix.call_args.kwargs["luo_relative_gap_tolerance"],
            0.01,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["oracle_ac_time_limit_seconds"],
            17.0,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["direct_pobbt_time_limit_seconds"],
            13.0,
        )
        self.assertEqual(run_matrix.call_args.kwargs["comparison_core_budget"], 5)
        self.assertEqual(
            run_matrix.call_args.kwargs["perspective_obbt_wall_fraction"],
            0.25,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs[
                "perspective_anchor_interaction_order"
            ],
            2,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs[
                "fractional_reanchor_interaction_order"
            ],
            3,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs[
                "fractional_reanchor_max_rounds"
            ],
            4,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs[
                "branching_certificate_wall_fraction"
            ],
            0.2,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["scenario_load_multipliers"],
            (0.95, 1.05),
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["nominal_probabilities"],
            (0.7, 0.3),
        )
        self.assertIsNone(
            run_matrix.call_args.kwargs["spatial_load_generator_config"]
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["spatial_scenario_role"],
            "TRAIN",
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["total_variation_radius"],
            0.2,
        )
        self.assertEqual(
            run_matrix.call_args.kwargs["baseline_ac_time_limit_seconds"],
            11.0,
        )
        self.assertEqual(run_matrix.call_args.kwargs["max_spatial_nodes"], 7)


if __name__ == "__main__":
    unittest.main()
