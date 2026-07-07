import unittest

from pst_decomp.luo_mehrotra_decomposition import (
    FirstStageRegion,
    ScenarioNodeCut,
    aggregate_scenario_cuts,
    audit_scenario_node_dual_status,
    build_scenario_node_cut_from_recourse_dual,
    build_luo_mehrotra_toy_validation,
    render_luo_mehrotra_report,
    solve_scenario_cut_by_cglp,
    solve_worst_case_distribution,
)


class LuoMehrotraDecompositionTests(unittest.TestCase):
    def _two_leaf_region(self):
        return FirstStageRegion(
            f_matrix=((1.0, 0.0), (0.0, 1.0), (1.0, 1.0)),
            a_vector=(0.0, 0.0, 1.0),
        )

    def test_node_dual_certificate_generates_leaf_epigraph_row(self):
        node = build_scenario_node_cut_from_recourse_dual(
            leaf_id="v_dual",
            objective=(1.0,),
            recourse_matrix=((1.0,),),
            recourse_rhs=(0.2,),
            technology_matrix=((-0.4, -1.1),),
            dual=(1.0,),
        )

        self.assertEqual(node.leaf_id, "v_dual")
        self.assertEqual(node.coefficients, (0.4, 1.1))
        self.assertAlmostEqual(node.constant, 0.2)
        self.assertAlmostEqual(node.value((1.0, 1.0)), 1.7)

    def test_node_dual_status_records_strong_duality_gate(self):
        region = self._two_leaf_region()
        audit = audit_scenario_node_dual_status(
            leaf_id="v_dual",
            objective=(1.0,),
            recourse_matrix=((1.0,),),
            recourse_rhs=(0.2,),
            technology_matrix=((-0.4, -1.1),),
            dual=(1.0,),
            y_current=(1.0, 1.0),
            primal_status="optimal",
            primal_objective=1.7,
            region=region,
            node_lower_bounds=tuple(
                ((y, 0.2 + 0.4 * y[0] + 1.1 * y[1])
                 for y in region.binary_points())
            ),
        )

        self.assertTrue(audit.primal_feasible)
        self.assertTrue(audit.dual_feasible)
        self.assertEqual(audit.dual_status, "dual_feasible")
        self.assertAlmostEqual(audit.dual_objective, 1.7, places=8)
        self.assertLessEqual(audit.duality_gap, 1e-8)
        self.assertTrue(audit.dual_objective_gives_node_lower_bound)
        self.assertTrue(audit.cut_valid_all_y)

    def test_two_leaf_cglp_reproduces_luo_mehrotra_scenario_cut(self):
        leaves = (
            ScenarioNodeCut("v21", (0.75, 0.75), 0.0),
            ScenarioNodeCut("v22", (1.0, 1.0), 0.5),
        )

        cut = solve_scenario_cut_by_cglp(
            scenario="omega_2",
            y_current=(1.0, 1.0),
            region=self._two_leaf_region(),
            node_cuts=leaves,
        )

        self.assertEqual(cut.scenario, "omega_2")
        self.assertEqual(cut.leaf_count, 2)
        self.assertAlmostEqual(cut.coefficients[0], 0.75, places=7)
        self.assertAlmostEqual(cut.coefficients[1], 0.75, places=7)
        self.assertAlmostEqual(cut.constant, 0.0, places=7)
        self.assertAlmostEqual(cut.value((1.0, 1.0)), 1.5, places=7)
        self.assertTrue(cut.valid_against_nodes(leaves, self._two_leaf_region()))

    def test_worst_case_total_variation_distribution_aggregates_scenario_cuts(self):
        values = (2.0, 0.5)
        distribution = solve_worst_case_distribution(
            values,
            nominal=(0.5, 0.5),
            total_variation_radius=0.4,
        )

        self.assertAlmostEqual(sum(distribution), 1.0, places=9)
        self.assertAlmostEqual(distribution[0], 0.7, places=7)
        self.assertAlmostEqual(distribution[1], 0.3, places=7)

        cut = aggregate_scenario_cuts(
            probabilities=distribution,
            scenario_cuts=(
                solve_scenario_cut_by_cglp(
                    scenario="omega_high",
                    y_current=(1.0, 0.0),
                    region=FirstStageRegion.unit_box(2),
                    node_cuts=(ScenarioNodeCut("root", (1.0, 0.0), 1.0),),
                ),
                solve_scenario_cut_by_cglp(
                    scenario="omega_low",
                    y_current=(1.0, 0.0),
                    region=FirstStageRegion.unit_box(2),
                    node_cuts=(ScenarioNodeCut("root", (0.0, 1.0), 0.5),),
                ),
            ),
        )

        self.assertEqual(cut.source, "worst_case_probability_aggregation")
        self.assertAlmostEqual(cut.coefficients[0], 0.7, places=7)
        self.assertAlmostEqual(cut.coefficients[1], 0.3, places=7)
        self.assertAlmostEqual(cut.constant, 0.85, places=7)

    def test_toy_validation_closes_leaf_cglp_and_aggregation_loop(self):
        result = build_luo_mehrotra_toy_validation()
        report = render_luo_mehrotra_report(result)

        self.assertEqual(result.status, "PASS")
        self.assertTrue(result.scenario_cuts_valid_all_y)
        self.assertTrue(result.aggregated_cut_valid_all_y)
        self.assertTrue(result.worst_distribution_sums_to_one)
        self.assertTrue(result.master_cut_uses_scenario_cuts)
        self.assertTrue(result.node_primal_feasible)
        self.assertTrue(result.node_dual_feasible)
        self.assertTrue(result.node_duality_gap_closed)
        self.assertTrue(result.node_dual_objectives_give_lower_bounds)
        self.assertTrue(result.node_cuts_valid_all_y)
        self.assertGreaterEqual(result.total_leaf_count, 3)
        self.assertIn("luo_mehrotra_leaf_epigraph_cglp", report)
        self.assertIn("scenario_cuts_valid_all_y", report)
        self.assertIn("aggregated_cut_valid_all_y", report)
        self.assertIn("node_primal_feasible", report)
        self.assertIn("node_duality_gap_closed", report)
        self.assertIn("node_dual_objectives_give_lower_bounds", report)
        self.assertIn("node_dual_cut_count", report)
        self.assertIn("worst_case_probability_aggregation", report)


if __name__ == "__main__":
    unittest.main()
