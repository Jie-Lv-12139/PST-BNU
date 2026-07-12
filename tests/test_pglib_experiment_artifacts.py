import json
import unittest
from pathlib import Path

from pst_decomp.pglib_publication_benchmark import (
    PGLibPublicationBenchmarkResult,
    PGLibPublicationComparatorRow,
    render_pglib_publication_benchmark_report,
)


RESULTS = Path("results/experiments")
DIRECT_SOLVER_TERMINATIONS = frozenset({"optimal", "optimal_inaccurate"})
LUO_TERMINATIONS = frozenset({
    "gap_tolerance",
    "iteration_limit",
    "master_infeasible",
    "repeated_master_point_no_progress",
    "wall_time_limit",
})


def _benchmark_result_from_record(raw):
    rows = tuple(
        PGLibPublicationComparatorRow(
            **{
                **row,
                "tap_vector": tuple(row["tap_vector"]),
                "cuts_by_family": tuple(row["cuts_by_family"].items()),
            }
        )
        for row in raw["rows"]
    )
    truth_tap_vector = raw["truth_tap_vector"]
    return PGLibPublicationBenchmarkResult(
        status=raw["status"],
        case=raw["case"],
        dataset_version=raw["dataset_version"],
        source_sha256=raw["source_sha256"],
        source_repository=raw["source_repository"],
        source_license=raw["source_license"],
        pst_count=raw["pst_count"],
        pst_branch_indices=tuple(raw["pst_branch_indices"]),
        pst_endpoints=tuple(tuple(value) for value in raw["pst_endpoints"]),
        pst_on_cycle=raw["pst_on_cycle"],
        tap_domains=tuple(tuple(value) for value in raw["tap_domains"]),
        tap_steps_deg=tuple(raw["tap_steps_deg"]),
        direct_tap_cost=raw["direct_tap_cost"],
        placement_rule=raw["placement_rule"],
        placement_information_scope=raw["placement_information_scope"],
        placement_scores=tuple(
            (value["branch_index"], value["loading_ratio"])
            for value in raw["placement_scores"]
        ),
        truth_tap_vector=(
            tuple(truth_tap_vector) if truth_tap_vector is not None else None
        ),
        truth_objective=raw["truth_objective"],
        rows=rows,
    )


class PGLibExperimentArtifactTests(unittest.TestCase):
    def test_case14_exactness_artifact_is_physical_and_nonzero(self):
        raw = json.loads((RESULTS / "pglib_case14_comparators.json").read_text())
        report = (RESULTS / "pglib_case14_comparators.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(raw["source_sha256"], "bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106")
        self.assertEqual(raw["pst_branch_indices"], [1])
        self.assertEqual(raw["truth_tap_vector"], [-2])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(tuple(rows), ("B0", "B1", "B2", "B3", "B4", "B5", "M"))

        self.assertEqual(rows["B0"]["selector_encoding"], "NOT_APPLICABLE")
        self.assertFalse(rows["B0"]["active_path_materialized_tap_vectors"])
        self.assertEqual(rows["B1"]["selector_encoding"], "EXHAUSTIVE_CARTESIAN_AUDIT")
        self.assertEqual(rows["B1"]["cartesian_tap_vector_count"], 7)
        self.assertTrue(rows["B1"]["active_path_materialized_tap_vectors"])

        for method in ("B2", "B3", "B4", "B5", "M"):
            self.assertEqual(
                rows[method]["selector_encoding"],
                "factorized_per_pst_one_hot",
            )
            self.assertEqual(rows[method]["selector_binary_count"], 7)
            self.assertEqual(rows[method]["cartesian_tap_vector_count"], 7)
            self.assertFalse(rows[method]["active_path_materialized_tap_vectors"])
            self.assertTrue(rows[method]["termination_reason"])

        for method, row in rows.items():
            self.assertGreater(row["wall_seconds"], 0.0, method)
            self.assertGreaterEqual(row["gap_percent"], 0.0, method)
        self.assertEqual(len(rows["B2"]["tap_vector"]), raw["pst_count"])
        for tap, domain in zip(rows["B2"]["tap_vector"], raw["tap_domains"]):
            self.assertIn(tap, domain)
        self.assertIn(
            rows["B2"]["termination_reason"],
            DIRECT_SOLVER_TERMINATIONS,
        )

        for method in ("B2", "B5", "M"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 28)
            self.assertEqual(rows[method]["perspective_anchor_count"], 8)
        for method in ("B3", "B4"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 0)
            self.assertEqual(rows[method]["perspective_anchor_count"], 0)

        materializing_methods = {
            method
            for method, row in rows.items()
            if row["active_path_materialized_tap_vectors"]
        }
        self.assertEqual(materializing_methods, {"B1"})
        for method in ("B1", "B3", "B4", "B5", "M"):
            self.assertEqual(rows[method]["tap_vector"], [-2])
        for method in ("B3", "B4", "B5", "M"):
            self.assertIn(rows[method]["termination_reason"], LUO_TERMINATIONS)
        for method, row in rows.items():
            self.assertEqual(row["status"], "PASS", method)
            self.assertLessEqual(row["ac_balance_residual"], 1e-6, method)
            self.assertLessEqual(row["max_limit_violation"], 1e-6, method)
        self.assertEqual(rows["B2"]["model_solve_count"], 1)
        self.assertEqual(rows["M"]["branching_oracles"], 0)
        self.assertIn("Selector encoding", report)
        self.assertIn("Cartesian points", report)
        self.assertIn("Trans readiness: PARTIAL", report)

    def test_case14_markdown_is_exact_production_render_of_json(self):
        raw = json.loads((RESULTS / "pglib_case14_comparators.json").read_text())
        report = (RESULTS / "pglib_case14_comparators.md").read_text()
        result = _benchmark_result_from_record(raw)

        status_line = next(
            line for line in report.splitlines() if line.startswith("Status: ")
        )
        self.assertEqual(status_line, f"Status: {raw['status']}")
        self.assertIn(
            f"The external B1 audit selects tap `{tuple(raw['truth_tap_vector'])}` "
            f"with objective `{raw['truth_objective']:.9f}`.",
            report,
        )
        self.assertEqual(report, render_pglib_publication_benchmark_report(result))

    def test_two_pst_artifact_closes_correctness_but_not_scaling_claim(self):
        raw = json.loads((RESULTS / "pglib_case5_pst2_comparators.json").read_text())
        report = (RESULTS / "pglib_case5_pst2_comparators.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertIn(raw["status"], {"PASS", "PARTIAL"})
        self.assertEqual(raw["pst_count"], 2)
        self.assertEqual(raw["pst_branch_indices"], [5, 2])
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["truth_tap_vector"], [-1, 1])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(tuple(rows), ("B0", "B1", "B2", "B3", "B4", "B5", "M"))

        self.assertEqual(rows["B0"]["selector_encoding"], "NOT_APPLICABLE")
        self.assertFalse(rows["B0"]["active_path_materialized_tap_vectors"])
        self.assertEqual(rows["B1"]["selector_encoding"], "EXHAUSTIVE_CARTESIAN_AUDIT")
        self.assertEqual(rows["B1"]["cartesian_tap_vector_count"], 9)
        self.assertTrue(rows["B1"]["active_path_materialized_tap_vectors"])
        self.assertEqual(rows["B1"]["tap_vector"], [-1, 1])

        for method in ("B2", "B3", "B4", "B5", "M"):
            self.assertEqual(
                rows[method]["selector_encoding"],
                "factorized_per_pst_one_hot",
            )
            self.assertEqual(rows[method]["selector_binary_count"], 6)
            self.assertEqual(rows[method]["cartesian_tap_vector_count"], 9)
            self.assertFalse(rows[method]["active_path_materialized_tap_vectors"])
            self.assertTrue(rows[method]["termination_reason"])
            self.assertGreaterEqual(rows[method]["perspective_local_copy_count"], 0)
            self.assertGreaterEqual(rows[method]["perspective_anchor_count"], 0)

        self.assertEqual(rows["B2"]["model_solve_count"], 1)
        self.assertEqual(len(rows["B2"]["tap_vector"]), raw["pst_count"])
        for tap, domain in zip(rows["B2"]["tap_vector"], raw["tap_domains"]):
            self.assertIn(tap, domain)
        self.assertIn(
            rows["B2"]["termination_reason"],
            DIRECT_SOLVER_TERMINATIONS,
        )
        for method in ("B2", "B5", "M"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 24)
            self.assertEqual(rows[method]["perspective_anchor_count"], 7)
        for method in ("B3", "B4"):
            self.assertEqual(rows[method]["perspective_local_copy_count"], 0)
            self.assertEqual(rows[method]["perspective_anchor_count"], 0)
        for method in ("B3", "B4", "B5", "M"):
            self.assertIn(rows[method]["termination_reason"], LUO_TERMINATIONS)
        for method in ("B3", "B4", "B5", "M"):
            self.assertEqual(rows[method]["tap_vector"], [-1, 1])
        for method in ("B1", "B2", "B3", "B4", "B5", "M"):
            if rows[method]["status"] == "PASS":
                self.assertLessEqual(rows[method]["ac_balance_residual"], 1e-6)
                self.assertLessEqual(rows[method]["max_limit_violation"], 1e-6)

        expected_status = "PASS" if (
            all(row["status"] == "PASS" for row in rows.values())
            and all(
                rows[method]["tap_vector"] == [-1, 1]
                for method in ("B3", "B4", "B5", "M")
            )
        ) else "PARTIAL"
        self.assertEqual(raw["status"], expected_status)
        self.assertIn("Selector encoding", report)
        self.assertIn("Cartesian points", report)
        self.assertIn("Trans readiness: PARTIAL", report)


if __name__ == "__main__":
    unittest.main()
