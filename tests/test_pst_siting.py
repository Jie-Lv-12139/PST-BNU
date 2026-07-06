import unittest
from pathlib import Path

from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import (
    PSTSizeOption,
    default_case54_candidate_sites,
    default_case54_size_options,
    enumerate_siting_sizing,
    optimize_siting_sizing,
)


DATA_DIR = Path("data/54_nodes")


class PSTSitingSizingTests(unittest.TestCase):
    def test_default_sites_prefer_source_connected_branches(self):
        case = load_case54(DATA_DIR)

        sites = default_case54_candidate_sites(case, limit=3)

        self.assertEqual(sites, ((51, 1), (51, 3), (52, 11)))

    def test_default_size_options_have_distinct_capacity_domains(self):
        sizes = default_case54_size_options()

        self.assertGreaterEqual(len(sizes), 2)
        self.assertTrue(all(size.install_cost >= 0.0 for size in sizes))
        self.assertGreater(len({size.step_deg for size in sizes}), 1)
        self.assertGreater(len({size.tap_values for size in sizes}), 1)

    def test_enumeration_solves_each_site_size_tap_combination(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (
            PSTSizeOption("narrow", (-1, 0, 1), 1.25, 0.001),
            PSTSizeOption("wide", (-1, 0, 1), 2.50, 0.004),
        )

        candidates = enumerate_siting_sizing(case, sites, sizes)

        self.assertEqual(len(candidates), 12)
        self.assertTrue(all(item.status == "converged" for item in candidates))
        self.assertTrue(all(item.max_residual < 1e-6 for item in candidates))

    def test_optimizer_selects_lowest_objective_candidate(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1), (52, 11))
        sizes = (
            PSTSizeOption("narrow", (-1, 0, 1), 1.25, 0.001),
            PSTSizeOption("wide", (-1, 0, 1), 2.50, 0.004),
        )

        candidates = enumerate_siting_sizing(case, sites, sizes)
        expected = min(
            candidates,
            key=lambda item: (item.objective, item.site, item.size.name, item.tap),
        )
        result = optimize_siting_sizing(case, sites, sizes)

        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.best_site, expected.site)
        self.assertEqual(result.best_size_name, expected.size.name)
        self.assertEqual(result.best_tap, expected.tap)
        self.assertAlmostEqual(result.objective, expected.objective)

    def test_size_rating_filters_overloaded_candidates(self):
        case = load_case54(DATA_DIR)
        sites = ((51, 1),)
        sizes = (
            PSTSizeOption("undersized", (0,), 1.25, 0.0, rating_mva=0.0001),
            PSTSizeOption("adequate", (0,), 1.25, 0.0, rating_mva=1.0),
        )

        candidates = enumerate_siting_sizing(case, sites, sizes)
        by_size = {item.size.name: item for item in candidates}
        result = optimize_siting_sizing(case, sites, sizes)

        self.assertGreater(by_size["undersized"].pst_flow_mva, 0.0001)
        self.assertEqual(by_size["undersized"].status, "capacity_violation")
        self.assertEqual(by_size["adequate"].status, "converged")
        self.assertEqual(result.status, "optimal")
        self.assertEqual(result.best_size_name, "adequate")


if __name__ == "__main__":
    unittest.main()
