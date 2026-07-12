import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import call, patch

import pst_decomp.pglib_small_case_matrix as matrix_module
from experiments.run_pglib_small_case_matrix import _parser
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.pglib_small_case_matrix import (
    NamedPublicationStudy,
    build_named_publication_study,
    parse_integer_list,
    publication_case_path,
    publication_result_paths,
    run_named_publication_matrix,
)


class PGLibSmallCaseMatrixTests(unittest.TestCase):
    def test_case_names_resolve_to_versioned_inputs(self):
        self.assertEqual(
            publication_case_path("case14"),
            Path("data/pglib/v23.07/pglib_opf_case14_ieee.m"),
        )
        self.assertEqual(
            publication_case_path("case30"),
            Path("data/pglib/v23.07/pglib_opf_case30_ieee.m"),
        )
        with self.assertRaisesRegex(ValueError, "supported publication case"):
            publication_case_path("case9")

    def test_cli_lists_are_strictly_parsed(self):
        self.assertEqual(parse_integer_list("-3,-2,-1,0,1,2,3"), (-3, -2, -1, 0, 1, 2, 3))
        with self.assertRaisesRegex(ValueError, "integer list"):
            parse_integer_list("")
        with self.assertRaisesRegex(ValueError, "integer list"):
            parse_integer_list("-1,x,1")

    def test_cli_exposes_pilot_flags_without_changing_defaults(self):
        defaults = _parser().parse_args(("--case", "case30", "--taps=-1,0,1"))
        self.assertEqual(defaults.placement_baseline_policy, "strict_optimal")
        self.assertEqual(defaults.placement_time_limit_seconds, 300.0)
        self.assertEqual(defaults.direct_time_limit_seconds, 300.0)
        self.assertIsNone(defaults.artifact_suffix)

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
            "--artifact-suffix",
            "pilot",
        ))
        self.assertEqual(pilot.placement_baseline_policy, "feasible_incumbent_pilot")
        self.assertEqual(pilot.placement_time_limit_seconds, 47.0)
        self.assertEqual(pilot.direct_time_limit_seconds, 19.0)
        self.assertEqual(pilot.artifact_suffix, "pilot")

    def test_result_paths_are_stable_and_case_specific(self):
        raw, report = publication_result_paths("case14")
        multi_raw, multi_report = publication_result_paths("case5", pst_count=2)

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

    def test_named_runner_threads_pilot_and_direct_budgets_with_strict_defaults(self):
        study = build_case5_publication_study(tap_values=(-1, 0, 1))
        named = NamedPublicationStudy(
            study=study,
            placement_evidence=object(),
            baseline_ac=object(),
        )
        sentinel = object()
        cases = (
            ({}, "strict_optimal", 300.0, 300.0),
            (
                {
                    "placement_baseline_policy": "feasible_incumbent_pilot",
                    "placement_time_limit_seconds": 41.0,
                    "direct_time_limit_seconds": 17.0,
                },
                "feasible_incumbent_pilot",
                41.0,
                17.0,
            ),
        )
        for kwargs, expected_policy, expected_placement_time, expected_direct_time in cases:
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
                )
                self.assertIs(
                    run_benchmark.call_args.kwargs["precomputed_zero_tap_ac"],
                    named.baseline_ac,
                )
                self.assertEqual(
                    run_benchmark.call_args.kwargs["direct_time_limit_seconds"],
                    expected_direct_time,
                )


if __name__ == "__main__":
    unittest.main()
