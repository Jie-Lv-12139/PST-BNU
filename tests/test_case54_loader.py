import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54, load_top_level_params


DATA_DIR = Path("data/54_nodes")


class Case54LoaderTests(unittest.TestCase):
    def test_load_case54_counts_nodes_branches_and_sources(self):
        case = load_case54(DATA_DIR)

        self.assertEqual(len(case.nodes), 54)
        self.assertEqual(len(case.branches), 61)
        self.assertEqual(case.source_nodes, (51, 52, 53, 54))

    def test_load_case54_parses_representative_fields(self):
        case = load_case54(DATA_DIR)

        self.assertAlmostEqual(case.nodes[1].load_kva, 520.70)
        self.assertFalse(case.nodes[1].is_source)
        self.assertTrue(case.nodes[51].is_source)
        self.assertEqual(case.branches[0].from_node, 1)
        self.assertEqual(case.branches[0].to_node, 2)
        self.assertAlmostEqual(case.branches[0].length_km, 0.066)

    def test_load_top_level_params_extracts_scalar_values(self):
        params = load_top_level_params(DATA_DIR / "params.yaml")

        self.assertEqual(params["V_BASE"], 13.5)
        self.assertEqual(params["S_BASE"], 1.0)
        self.assertEqual(params["R_PER_KILO"], 0.1)
        self.assertEqual(params["X_PER_KILO"], 0.5)


if __name__ == "__main__":
    unittest.main()
