import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "results/experiments/jabr_nesta_table_v_bnb_core_scaling_matrix_v1.json"
REPORT = MATRIX.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JabrTableVBNBCoreScalingArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = json.loads(MATRIX.read_text(encoding="utf-8"))

    def test_complete_case_core_method_product(self):
        self.assertEqual(
            self.matrix["status"],
            "PASS_COMPLETE_13_CASE_CORE_SCALING_MATRIX",
        )
        self.assertEqual(self.matrix["case_count"], 13)
        self.assertEqual(len(self.matrix["rows"]), 13 * 2 * 3)
        for case_key in self.matrix["case_order"]:
            rows = [row for row in self.matrix["rows"] if row["case_key"] == case_key]
            self.assertEqual(len(rows), 6)
            self.assertEqual(sorted({row["core_budget"] for row in rows}), [1, 4, 8])

    def test_case_hashes_and_physical_gates(self):
        for output in self.matrix["case_outputs"]:
            path = ROOT / output["path"]
            self.assertEqual(_sha256(path), output["sha256"])
            case = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(case["status"], "PASS_VALID_CORE_SCALING_CASE")
            self.assertTrue(all(case["checks"].values()))

    def test_report_records_renderer_incident_and_claim_boundary(self):
        report = REPORT.read_text(encoding="utf-8")
        self.assertIn("str.format() got multiple values", report)
        self.assertIn("not a statistical performance study", report)
        self.assertIn(_sha256(MATRIX), report)


if __name__ == "__main__":
    unittest.main()
