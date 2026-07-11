import json
import unittest
from pathlib import Path


RESULTS = Path("results/experiments")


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
        for method in ("B1", "B3", "B4", "B5", "M"):
            self.assertEqual(rows[method]["tap_vector"], [-2])
            self.assertLessEqual(rows[method]["ac_balance_residual"], 1e-6)
            self.assertLessEqual(rows[method]["max_limit_violation"], 1e-6)
        self.assertEqual(rows["B2"]["model_solve_count"], 1)
        self.assertEqual(rows["M"]["branching_oracles"], 0)
        self.assertIn("Trans readiness: PARTIAL", report)

    def test_two_pst_artifact_closes_correctness_but_not_scaling_claim(self):
        raw = json.loads((RESULTS / "pglib_case5_pst2_comparators.json").read_text())
        report = (RESULTS / "pglib_case5_pst2_comparators.md").read_text()
        rows = {row["method"]: row for row in raw["rows"]}

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(raw["pst_count"], 2)
        self.assertEqual(raw["pst_branch_indices"], [5, 2])
        self.assertEqual(raw["truth_tap_vector"], [-1, 1])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        for method in ("B3", "B4", "B5", "M"):
            self.assertEqual(rows[method]["tap_vector"], [-1, 1])
            self.assertEqual(rows[method]["unique_tap_vectors_evaluated"], 9)
        self.assertGreater(rows["M"]["branching_oracles"], 0)
        self.assertIn("Trans readiness: PARTIAL", report)


if __name__ == "__main__":
    unittest.main()
