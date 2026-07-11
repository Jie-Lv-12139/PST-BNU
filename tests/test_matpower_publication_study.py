import unittest
from pathlib import Path

from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.matpower_publication_study import build_publication_study


PGLIB_DIR = Path("data/pglib/v23.07")


class MatpowerPublicationStudyTests(unittest.TestCase):
    def test_case14_and_case30_are_hash_verified_v2307_inputs(self):
        case14 = load_pglib_case(PGLIB_DIR / "pglib_opf_case14_ieee.m")
        case30 = load_pglib_case(PGLIB_DIR / "pglib_opf_case30_ieee.m")

        self.assertEqual((len(case14.buses), case14.cycle_rank), (14, 7))
        self.assertEqual((len(case30.buses), case30.cycle_rank), (30, 12))
        self.assertEqual(case14.dataset_version, "v23.07")
        self.assertEqual(case30.dataset_version, "v23.07")

    def test_zero_tap_loading_rule_returns_nontransformer_cycle_edges(self):
        publication = build_publication_study(
            PGLIB_DIR / "pglib_opf_case14_ieee.m",
            pst_count=2,
            tap_values=(-1, 0, 1),
        )

        self.assertEqual(publication.placement.rule, "zero_tap_ac_loading")
        self.assertEqual(publication.placement.information_scope, "zero_tap_ac_only")
        self.assertEqual(publication.baseline_ac.tap_vector, (0,))
        self.assertEqual(len(publication.study.pst_devices), 2)
        self.assertEqual(
            publication.placement.selected_branch_indices,
            tuple(score.branch_index for score in publication.placement.scores[:2]),
        )
        self.assertTrue(publication.placement.scores)
        loading_scores = tuple(score.loading_ratio for score in publication.placement.scores)
        self.assertEqual(loading_scores, tuple(sorted(loading_scores, reverse=True)))
        cycle_indices = frozenset(cycle_branch_indices(publication.study.network))
        for device in publication.study.pst_devices:
            branch = publication.study.network.branches[device.branch_index]
            self.assertIn(device.branch_index, cycle_indices)
            self.assertGreater(branch.rate_a_mva, 0.0)
            self.assertAlmostEqual(branch.effective_ratio, 1.0)
            self.assertAlmostEqual(branch.angle_deg, 0.0)

    def test_invalid_publication_study_inputs_fail_fast(self):
        case_path = PGLIB_DIR / "pglib_opf_case14_ieee.m"

        with self.assertRaisesRegex(ValueError, "PST count"):
            build_publication_study(case_path, pst_count=0, tap_values=(-1, 0, 1))
        with self.assertRaisesRegex(ValueError, "tap domain"):
            build_publication_study(case_path, pst_count=1, tap_values=(0, 1))


if __name__ == "__main__":
    unittest.main()
