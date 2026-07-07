import unittest

from pst_decomp.theory_mainline_closure import (
    build_theory_mainline_closure,
    render_theory_mainline_closure_report,
)


class TheoryMainlineClosureTests(unittest.TestCase):
    def test_closure_passes_user_terminal_conditions(self):
        closure = build_theory_mainline_closure()

        self.assertEqual(closure.status, "PASS")
        self.assertEqual(closure.best_tap, -1)
        self.assertNotEqual(closure.best_tap, 0)
        self.assertTrue(closure.has_ring_network)
        self.assertTrue(closure.pst_on_ring)
        self.assertTrue(all(item.status == "PASS" for item in closure.items))

    def test_closure_lists_full_theory_mainline_without_omissions(self):
        closure = build_theory_mainline_closure()
        requirements = {item.requirement for item in closure.items}

        self.assertEqual(
            requirements,
            {
                "First-stage master contains only discrete y and eta",
                "Second-stage AC recourse receives fixed first-stage choices",
                "Master cuts are valid recourse lower bounds",
                "Luo-Mehrotra node dual rows pass strong-duality gates",
                "Leaf CGLP and worst-case aggregation are validated",
                "Parametric OBBT signs are validated",
                "Fixed-incumbent OBBT constants are rejected globally",
                "Kocuk lifted minor/SOCP local relaxation evidence passes",
                "Kocuk spatial BNB closes the ring PST demo with solver-backed nodes",
                "Spatial leaf boxes cover the branch domain",
                "Strict two-stage AC decomposition selects the nonzero PST tap",
                "Finite-convergence and partial-tree claims stay scoped",
                "PST one-stage discrete decision and second-stage AC inclusion",
                "Demo ring network with PST on ring and nonzero best tap",
            },
        )

    def test_report_records_sources_patch_and_nonzero_ring_demo(self):
        text = render_theory_mainline_closure_report(build_theory_mainline_closure())

        self.assertIn("Status: PASS", text)
        self.assertIn("Luo-Mehrotra", text)
        self.assertIn("Kocuk", text)
        self.assertIn("phase_shifter_DistFlow.md", text)
        self.assertIn("solver_backed_spatial_bnb", text)
        self.assertIn("PST one-stage discrete decision", text)
        self.assertIn("small_ring_ac_pst_nonzero_tap", text)
        self.assertIn("best_tap: `-1`", text)


if __name__ == "__main__":
    unittest.main()
