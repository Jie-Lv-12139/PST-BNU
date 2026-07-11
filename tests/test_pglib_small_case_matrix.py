import unittest
from pathlib import Path

from pst_decomp.pglib_small_case_matrix import (
    parse_integer_list,
    publication_case_path,
    publication_result_paths,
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

    def test_result_paths_are_stable_and_case_specific(self):
        raw, report = publication_result_paths("case14")

        self.assertEqual(raw, Path("results/experiments/pglib_case14_comparators.json"))
        self.assertEqual(report, Path("results/experiments/pglib_case14_comparators.md"))


if __name__ == "__main__":
    unittest.main()
