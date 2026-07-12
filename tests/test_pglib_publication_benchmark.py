import json
import unittest
from unittest.mock import patch

import pst_decomp.pglib_publication_benchmark as benchmark_module
from pst_decomp.matpower_network import MatpowerPSTCase
from pst_decomp.pglib_case5_benchmark import build_case5_publication_study
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
    run_pglib_publication_benchmark,
)


class PGLibPublicationBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case5_publication_study(tap_values=(-2, 0, 2))
        cls.result = run_pglib_publication_benchmark(
            cls.study,
            methods=("B0", "B1", "B2", "B3", "B4", "B5", "M"),
            require_branching_certificate=False,
            max_spatial_nodes=3,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
        )

    def test_matrix_contains_all_required_solver_backed_comparators(self):
        rows = {row.method: row for row in self.result.rows}

        self.assertEqual(tuple(rows), ("B0", "B1", "B2", "B3", "B4", "B5", "M"))
        self.assertEqual(self.result.status, "PASS")
        self.assertEqual(self.result.direct_tap_cost, 0.0)
        self.assertNotEqual(self.result.truth_tap_vector, (0,))
        self.assertEqual(rows["B2"].model_solve_count, 1)
        self.assertEqual(rows["B2"].unique_tap_vectors_evaluated, 1)
        self.assertEqual(rows["B5"].branching_oracles, 0)
        self.assertGreater(rows["M"].branching_oracles, 0)
        self.assertLessEqual(rows["B2"].lower_bound, self.result.truth_objective + 1e-6)
        for method in ("B1", "B3", "B4", "B5", "M"):
            self.assertEqual(rows[method].tap_vector, self.result.truth_tap_vector)
            self.assertEqual(rows[method].tap_cost, 0.0)
            self.assertLessEqual(rows[method].lower_bound, rows[method].upper_bound + 1e-6)

    def test_only_external_truth_row_uses_exhaustive_tap_values(self):
        rows = {row.method: row for row in self.result.rows}

        self.assertTrue(rows["B1"].active_path_uses_exhaustive_truth)
        self.assertEqual(rows["B1"].selector_encoding, "EXHAUSTIVE_CARTESIAN_AUDIT")
        self.assertEqual(rows["B1"].cartesian_tap_vector_count, 3)
        self.assertTrue(rows["B1"].active_path_materialized_tap_vectors)
        self.assertEqual(rows["B0"].selector_encoding, "NOT_APPLICABLE")
        self.assertFalse(rows["B0"].active_path_materialized_tap_vectors)
        self.assertTrue(
            all(
                not row.active_path_uses_exhaustive_truth
                for method, row in rows.items()
                if method != "B1"
            )
        )
        self.assertEqual(rows["B5"].certificate_spatial_nodes, 0)
        self.assertEqual(rows["M"].certificate_spatial_nodes, 0)
        self.assertGreater(rows["B5"].cuts_by_family_dict["parametric_obbt"], 0)

    def test_algorithm_rows_expose_factorized_selector_evidence(self):
        rows = {row.method: row for row in self.result.rows}

        for method in ("B2", "B3", "B4", "B5", "M"):
            with self.subTest(method=method):
                row = rows[method]
                self.assertEqual(row.selector_encoding, "factorized_per_pst_one_hot")
                self.assertEqual(row.selector_binary_count, 3)
                self.assertEqual(row.cartesian_tap_vector_count, 3)
                self.assertFalse(row.active_path_materialized_tap_vectors)
                self.assertIsInstance(row.termination_reason, str)
                self.assertTrue(row.termination_reason)
                self.assertGreaterEqual(row.perspective_local_copy_count, 0)
                self.assertGreaterEqual(row.perspective_anchor_count, 0)

    def test_raw_and_rendered_artifacts_expose_work_breakdown(self):
        record = json.loads(self.result.to_json())
        report = render_pglib_publication_benchmark_report(self.result)

        self.assertEqual(record["pst_count"], 1)
        self.assertEqual(len(record["rows"]), 7)
        self.assertIn("B2", report)
        self.assertIn("B5", report)
        self.assertIn("Root-only oracles", report)
        self.assertIn("Branching oracles", report)
        self.assertIn("Certificate nodes", report)
        self.assertIn("Selector encoding", report)
        self.assertIn("Cartesian points", report)
        self.assertIn("Termination", report)
        self.assertIn("Trans readiness: PARTIAL", report)


class PGLibPublicationBenchmarkStructureTests(unittest.TestCase):
    def test_zero_tap_cost_validation_does_not_materialize_cartesian_product(self):
        study = build_case5_publication_study(tap_values=(-2, 0, 2))
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("zero-cost validation materialized tap vectors"),
        ):
            zero = benchmark_module._validate_zero_tap_cost(study)

        self.assertEqual(zero, (0,))

    def test_luo_benchmark_call_has_no_product_derived_iteration_limit(self):
        class StudyWithoutCartesianIterationBudget:
            @property
            def tap_vector_count(self):
                raise AssertionError("benchmark read Cartesian product size")

        sentinel = object()
        with (
            patch.object(
                benchmark_module,
                "solve_matpower_luo_decomposition",
                return_value=sentinel,
            ) as solve_luo,
            patch.object(benchmark_module, "_luo_row", return_value=sentinel),
        ):
            row = benchmark_module._run_method(
                "B3",
                StudyWithoutCartesianIterationBudget(),
                None,
                0.0,
                None,
                (),
                0.0,
                None,
                False,
                3,
                0.9,
                None,
            )

        self.assertIs(row, sentinel)
        self.assertNotIn("max_iterations", solve_luo.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
