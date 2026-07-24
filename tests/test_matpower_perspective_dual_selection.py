import itertools
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import cvxpy as cp
import numpy as np
import pst_decomp.matpower_perspective as perspective
import pst_decomp.matpower_perspective_dual_selection as dual_selection
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_kocuk import (
    build_matpower_root_bounds,
    solve_matpower_kocuk_node,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_perspective import (
    solve_matpower_perspective_recourse_cut,
    solve_matpower_perspective_reference_cut,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_two_pst_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


class MatpowerPerspectiveDualSelectionTests(unittest.TestCase):
    def test_dual_feasible_fallback_recovers_on_source_optimal_pareto_face(self):
        initial = dual_selection.MatpowerConicReferenceSelection(
            status="PASS",
            reference_id="remote",
            baseline_anchor_value=10.0,
            baseline_reference_value=2.0,
            source_dual_objective=10.0,
            selection_order="reference_dual_feasible",
            coefficients=(1.0, 0.0),
            constant=9.0,
            secondary_objective_fallback=True,
            secondary_objective_fallback_reason=(
                "reference_dual_feasible_InsufficientProgress"
            ),
        )
        recovered = dual_selection.MatpowerConicReferenceSelection(
            status="PASS",
            reference_id="remote",
            baseline_anchor_value=10.0,
            baseline_reference_value=2.0,
            source_dual_objective=10.0,
            selection_order="reference_then_linf",
            coefficients=(0.0, 1.0),
            constant=9.0,
        )
        model = SimpleNamespace(
            problem=object(),
            selector_parameter=object(),
            selector_block_sizes=(2,),
        )
        baseline = SimpleNamespace(
            coefficients=(1.0, 0.0),
            constant=9.0,
            primal_objective=10.0,
            dual_objective=10.0,
        )

        with patch.object(
            perspective,
            "select_conic_kkt_reference_cut",
            return_value=recovered,
        ) as selector:
            result = perspective._recover_dual_feasible_reference_fallback(
                initial,
                model=model,
                baseline_cut=baseline,
                anchor=(1.0, 0.0),
                reference=(0.0, 1.0),
                reference_id="remote",
                objective_tolerance=1e-5,
                feasibility_tolerance=1e-7,
                reference_linf_weight=1e-6,
                selection_order="reference_dual_feasible",
                deadline=None,
            )

        self.assertTrue(result.success)
        self.assertTrue(result.fallback_recovery_attempted)
        self.assertTrue(result.fallback_recovery_succeeded)
        self.assertFalse(result.secondary_objective_fallback)
        self.assertEqual(result.selection_order, "reference_then_linf")
        self.assertEqual(
            result.fallback_recovery_trigger_reason,
            initial.secondary_objective_fallback_reason,
        )
        self.assertEqual(
            selector.call_args.kwargs["selection_order"],
            "reference_then_linf",
        )

    def test_failed_pareto_recovery_retains_certified_min_linf_fallback(self):
        initial = dual_selection.MatpowerConicReferenceSelection(
            status="PASS",
            reference_id="remote",
            baseline_anchor_value=10.0,
            baseline_reference_value=2.0,
            source_dual_objective=10.0,
            selection_order="reference_dual_feasible",
            coefficients=(1.0, 0.0),
            constant=9.0,
            secondary_objective_fallback=True,
            secondary_objective_fallback_reason=(
                "reference_dual_feasible_InsufficientProgress"
            ),
        )
        failed = dual_selection.MatpowerConicReferenceSelection(
            status="PARTIAL",
            reference_id="remote",
            baseline_anchor_value=10.0,
            baseline_reference_value=2.0,
            source_dual_objective=10.0,
            selection_order="reference_then_linf",
            failure_reason="reference_first_not_solved",
        )
        model = SimpleNamespace(
            problem=object(),
            selector_parameter=object(),
            selector_block_sizes=(2,),
        )
        baseline = SimpleNamespace(
            coefficients=(1.0, 0.0),
            constant=9.0,
            primal_objective=10.0,
            dual_objective=10.0,
        )

        with patch.object(
            perspective,
            "select_conic_kkt_reference_cut",
            return_value=failed,
        ):
            result = perspective._recover_dual_feasible_reference_fallback(
                initial,
                model=model,
                baseline_cut=baseline,
                anchor=(1.0, 0.0),
                reference=(0.0, 1.0),
                reference_id="remote",
                objective_tolerance=1e-5,
                feasibility_tolerance=1e-7,
                reference_linf_weight=1e-6,
                selection_order="reference_dual_feasible",
                deadline=None,
            )

        self.assertTrue(result.success)
        self.assertTrue(result.secondary_objective_fallback)
        self.assertTrue(result.fallback_recovery_attempted)
        self.assertFalse(result.fallback_recovery_succeeded)
        self.assertEqual(result.coefficients, initial.coefficients)
        self.assertEqual(
            result.fallback_recovery_failure_reason,
            "reference_first_not_solved",
        )

    def test_source_dual_consistency_uses_solver_scale_tolerance(self):
        selector = cp.Parameter(2, name="selector_scaled_consistency")
        x = cp.Variable(name="x_scaled_consistency")
        constraints = (x >= selector[0], x >= selector[1])
        problem = cp.Problem(cp.Minimize(2000.0 * x), constraints)
        anchor = (1.0, 0.0)
        reference = (0.0, 1.0)
        selector.value = list(anchor)
        problem.solve(solver=cp.CLARABEL)
        baseline = tuple(
            float(constraint.dual_value) for constraint in constraints
        )

        recovered = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value) + 1e-3,
            reference_id="solver_scale_recovery",
            selection_order="reference_dual_feasible",
        )
        rejected = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value) + 1e-2,
            reference_id="outside_solver_scale",
            selection_order="reference_dual_feasible",
        )

        self.assertTrue(recovered.success)
        self.assertFalse(rejected.success)
        self.assertEqual(
            rejected.failure_reason,
            "canonical_source_dual_mismatch",
        )

    def test_dual_feasible_uses_reference_first_without_linf_epigraph(self):
        selector = cp.Parameter(2, name="selector_reference_first")
        x = cp.Variable(name="x_reference_first")
        constraints = (x >= selector[0], x >= selector[1])
        problem = cp.Problem(cp.Minimize(x), constraints)
        anchor = (1.0, 0.0)
        reference = (0.0, 1.0)
        selector.value = list(anchor)
        problem.solve(solver=cp.CLARABEL)
        baseline = tuple(
            float(constraint.dual_value) for constraint in constraints
        )
        original_solve = dual_selection._solve_conic_lp
        phase_shapes = []

        def observe_phase(
            phase_selector,
            objective,
            *,
            deadline,
            feasibility_tolerance,
        ):
            phase_shapes.append(
                (
                    int(phase_selector.matrix.shape[1]),
                    len(phase_selector.dual_scales),
                    int(np.count_nonzero(objective)),
                    float(objective[-1]),
                )
            )
            return original_solve(
                phase_selector,
                objective,
                deadline=deadline,
                feasibility_tolerance=feasibility_tolerance,
            )

        with patch.object(
            dual_selection,
            "_solve_conic_lp",
            side_effect=observe_phase,
        ):
            selection = dual_selection.select_conic_kkt_reference_cut(
                problem,
                selector,
                y_anchor=anchor,
                y_reference=reference,
                block_sizes=(2,),
                baseline_coefficients=baseline,
                baseline_constant=0.0,
                primal_objective=float(problem.value),
                source_dual_objective=float(problem.value),
                reference_id="reference_first_without_epigraph",
                selection_order="reference_dual_feasible",
            )

        self.assertTrue(selection.success)
        self.assertEqual(len(phase_shapes), 2)
        self.assertEqual(phase_shapes[0][0], phase_shapes[0][1])
        self.assertGreater(phase_shapes[0][2], 0)
        self.assertNotEqual(phase_shapes[0][3], 1.0)
        self.assertEqual(phase_shapes[1][0], phase_shapes[1][1] + 1)
        self.assertEqual(phase_shapes[1][2], 1)
        self.assertEqual(phase_shapes[1][3], 1.0)
        self.assertFalse(selection.secondary_objective_fallback)
        self.assertEqual(
            selection.reference_first_solver_status,
            "optimal",
        )
        self.assertIsNotNone(
            selection.reference_first_support_upper_bound
        )
        self.assertIsNotNone(
            selection.reference_first_support_solver_gap
        )
        self.assertGreaterEqual(
            selection.reference_first_support_upper_bound,
            selection.reference_first_support,
        )
        self.assertAlmostEqual(
            selection.reference_first_support_solver_gap,
            selection.reference_first_support_upper_bound
            - selection.reference_first_support,
            delta=1e-10,
        )

    def test_dual_feasible_primary_failure_returns_no_row_or_fallback(self):
        selector = cp.Parameter(2, name="selector_primary_failure")
        x = cp.Variable(name="x_primary_failure")
        constraints = (x >= selector[0], x >= selector[1])
        problem = cp.Problem(cp.Minimize(x), constraints)
        anchor = (1.0, 0.0)
        reference = (0.0, 1.0)
        selector.value = list(anchor)
        problem.solve(solver=cp.CLARABEL)
        baseline = tuple(
            float(constraint.dual_value) for constraint in constraints
        )
        phase_widths = []

        def fail_primary(
            phase_selector,
            _objective,
            *,
            deadline,
            feasibility_tolerance,
        ):
            del deadline, feasibility_tolerance
            width = int(phase_selector.matrix.shape[1])
            phase_widths.append((width, len(phase_selector.dual_scales)))
            return SimpleNamespace(
                status="NumericalError",
                x=np.zeros(width),
                obj_val=0.0,
                obj_val_dual=1.0,
                r_prim=0.0,
                r_dual=0.0,
            )

        with patch.object(
            dual_selection,
            "_solve_conic_lp",
            side_effect=fail_primary,
        ):
            selection = dual_selection.select_conic_kkt_reference_cut(
                problem,
                selector,
                y_anchor=anchor,
                y_reference=reference,
                block_sizes=(2,),
                baseline_coefficients=baseline,
                baseline_constant=0.0,
                primal_objective=float(problem.value),
                source_dual_objective=float(problem.value),
                reference_id="forced_primary_failure",
                selection_order="reference_dual_feasible",
            )

        self.assertFalse(selection.success)
        self.assertEqual(
            selection.failure_reason,
            "reference_first_not_solved",
        )
        self.assertEqual(len(phase_widths), 1)
        self.assertEqual(phase_widths[0][0], phase_widths[0][1])
        self.assertIsNone(selection.coefficients)
        self.assertIsNone(selection.constant)
        self.assertFalse(selection.secondary_objective_fallback)
        self.assertEqual(
            selection.reference_first_solver_status,
            "numericalerror",
        )

    def test_dual_feasible_reference_can_leave_the_source_optimal_face(self):
        selector = cp.Parameter(2, name="selector_transfer")
        x = cp.Variable(name="x_transfer")
        constraints = (x >= selector[0], x >= selector[1])
        problem = cp.Problem(cp.Minimize(x), constraints)
        anchor = (1.0, 0.0)
        reference = (0.0, 1.0)
        selector.value = list(anchor)
        problem.solve(solver=cp.CLARABEL)
        baseline = tuple(
            float(constraint.dual_value) for constraint in constraints
        )

        source_face = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value),
            reference_id="source_face",
            selection_order="reference_weighted",
        )
        transfer = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value),
            reference_id="dual_feasible",
            selection_order="reference_dual_feasible",
        )

        self.assertTrue(source_face.success)
        self.assertTrue(transfer.success)
        self.assertFalse(transfer.secondary_objective_fallback)
        self.assertLess(source_face.raw_reference_support, 1e-4)
        self.assertAlmostEqual(
            transfer.raw_reference_support,
            1.0,
            delta=2e-5,
        )
        self.assertGreaterEqual(
            transfer.reference_first_support_upper_bound,
            transfer.reference_first_support,
        )
        self.assertLess(
            transfer.reference_first_support_solver_gap,
            1e-6,
        )
        self.assertLess(transfer.raw_anchor_support, 1e-4)

    def test_reference_first_pareto_is_not_confined_to_min_linf_face(self):
        selector = cp.Parameter(2, name="selector")
        x = cp.Variable(name="x")
        constraints = (x >= selector[0], x >= selector[1])
        problem = cp.Problem(cp.Minimize(x), constraints)
        anchor = (0.5, 0.5)
        reference = (1.0, 0.0)
        selector.value = list(anchor)
        problem.solve(solver=cp.CLARABEL)
        baseline = tuple(
            float(constraint.dual_value) for constraint in constraints
        )

        stable = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value),
            reference_id="stable",
            selection_order="linf_then_reference",
        )
        pareto = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value),
            reference_id="pareto",
            selection_order="reference_then_linf",
        )
        weighted = dual_selection.select_conic_kkt_reference_cut(
            problem,
            selector,
            y_anchor=anchor,
            y_reference=reference,
            block_sizes=(2,),
            baseline_coefficients=baseline,
            baseline_constant=0.0,
            primal_objective=float(problem.value),
            source_dual_objective=float(problem.value),
            reference_id="weighted",
            selection_order="reference_weighted",
        )

        self.assertTrue(stable.success)
        self.assertTrue(pareto.success)
        self.assertEqual(pareto.selection_order, "reference_then_linf")
        self.assertIsNone(pareto.min_linf_cap)
        self.assertGreater(
            pareto.certified_reference_support
            - stable.certified_reference_support,
            0.4,
        )
        self.assertAlmostEqual(
            pareto.raw_reference_support,
            1.0,
            delta=2e-5,
        )
        self.assertLessEqual(pareto.reference_optimality_shortfall, 1e-6)
        self.assertTrue(weighted.success)
        self.assertEqual(weighted.selection_order, "reference_weighted")
        self.assertFalse(weighted.secondary_objective_fallback)
        self.assertGreater(
            weighted.certified_reference_support
            - stable.certified_reference_support,
            0.4,
        )
        self.assertAlmostEqual(
            weighted.raw_reference_support,
            1.0,
            delta=2e-5,
        )

    @classmethod
    def setUpClass(cls):
        cls.study = build_two_pst_case5_study()
        cls.layout = cls.study.selector_layout
        cls.bounds = build_matpower_root_bounds(cls.study)
        cls.anchor = cls.layout.encode((0, 0))
        cls.reference = cls.layout.encode((1, 1))
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("dual selector enumerated tap vectors"),
        ):
            cls.bundle = solve_matpower_perspective_reference_cut(
                cls.study,
                cls.anchor,
                cls.reference,
                reference_id="pure_1_1",
                bounds=cls.bounds,
            )
            cls.dual_feasible_bundle = (
                solve_matpower_perspective_reference_cut(
                    cls.study,
                    cls.anchor,
                    cls.reference,
                    reference_id="dual_feasible_pure_1_1",
                    bounds=cls.bounds,
                    selection_order="reference_dual_feasible",
                )
            )
        cls.truth = {
            taps: solve_matpower_kocuk_node(
                cls.study,
                taps,
                cls.bounds,
            ).lower_bound
            for taps in itertools.product((-1, 0, 1), repeat=2)
        }
        cls.uniform = tuple(
            1.0 / size
            for size in cls.layout.block_sizes
            for _ in range(size)
        )
        cls.uniform_recourse = solve_matpower_perspective_recourse_cut(
            cls.study,
            cls.uniform,
            bounds=cls.bounds,
        )

    def test_baseline_is_retained_alongside_reference_selected_cut(self):
        self.assertEqual(self.bundle.status, "PASS")
        self.assertEqual(len(self.bundle.cuts), 2)
        self.assertIs(self.bundle.cuts[0], self.bundle.baseline_cut)
        self.assertIs(self.bundle.cuts[1], self.bundle.selected_cut)
        self.assertEqual(
            self.bundle.selected_cut.selection_mode,
            "kkt_optimal_face_reference",
        )
        self.assertEqual(self.bundle.selected_cut.reference_id, "pure_1_1")

    def test_selected_dual_matches_anchor_face_and_passes_residual_audit(self):
        selection = self.bundle.selection
        self.assertTrue(selection.success)
        self.assertIn(selection.solver_status, {"optimal", "optimal_inaccurate"})
        self.assertIn(
            selection.min_linf_solver_status,
            {"optimal", "optimal_inaccurate"},
        )
        self.assertTrue(math.isfinite(selection.min_linf_value))
        self.assertTrue(math.isfinite(selection.min_linf_cap))
        self.assertLessEqual(
            selection.selected_linf_value,
            selection.min_linf_cap + 1e-4,
        )
        self.assertLessEqual(selection.selector_objective_gap, 1e-5)
        self.assertLessEqual(selection.selector_primal_residual, 1e-6)
        self.assertLessEqual(selection.selector_dual_residual, 1e-6)
        self.assertLess(selection.stationarity_residual, 1e-6)
        self.assertLess(selection.cone_residual, 1e-6)
        self.assertAlmostEqual(
            selection.source_canonical_support,
            selection.source_dual_objective,
            delta=2e-4,
        )
        self.assertLess(
            abs(
                selection.raw_anchor_support
                - self.bundle.baseline_cut.primal_objective
            ),
            5e-3,
        )

    def test_reference_selection_lifts_an_unvisited_tap_by_orders_of_magnitude(self):
        baseline = self.bundle.baseline_cut.value(self.reference)
        selected = self.bundle.selected_cut.value(self.reference)
        self.assertGreater(selected - baseline, 1e5)
        self.assertAlmostEqual(
            selected - baseline,
            self.bundle.selection.reference_improvement,
            delta=1e-6,
        )

    def test_selected_cut_is_valid_at_every_pure_tap_without_enumerating_to_build_it(self):
        for taps, truth in self.truth.items():
            with self.subTest(taps=taps):
                value = self.bundle.selected_cut.value(
                    self.layout.encode(taps)
                )
                self.assertLessEqual(value, truth + 5e-4)

    def test_selected_cut_is_valid_at_fractional_product_simplex_core(self):
        selected = self.bundle.selected_cut.value(self.uniform)
        self.assertLessEqual(
            selected,
            self.uniform_recourse.primal_objective + 5e-4,
        )

    def test_dual_feasible_cut_is_valid_at_every_pure_tap_and_core(self):
        bundle = self.dual_feasible_bundle
        self.assertEqual(bundle.status, "PASS")
        self.assertTrue(bundle.selection.success)
        self.assertFalse(bundle.selection.secondary_objective_fallback)
        for taps, truth in self.truth.items():
            with self.subTest(taps=taps):
                value = bundle.selected_cut.value(
                    self.layout.encode(taps)
                )
                self.assertLessEqual(value, truth + 5e-4)
        selected = bundle.selected_cut.value(self.uniform)
        self.assertLessEqual(
            selected,
            self.uniform_recourse.primal_objective + 5e-4,
        )

    def test_insufficient_progress_is_accepted_only_with_solver_certificate(self):
        certified = SimpleNamespace(
            status="InsufficientProgress",
            obj_val=-0.9779919906803614,
            obj_val_dual=-0.9779919894333602,
            r_prim=1.55e-11,
            r_dual=6.34e-14,
        )
        self.assertTrue(
            dual_selection._clarabel_solution_is_certified(
                certified,
                (1.0, 2.0),
                expected_size=2,
                feasibility_tolerance=1e-7,
            )
        )
        uncertified = SimpleNamespace(
            status="InsufficientProgress",
            obj_val=0.0,
            obj_val_dual=1e-2,
            r_prim=1e-2,
            r_dual=1e-2,
        )
        self.assertFalse(
            dual_selection._clarabel_solution_is_certified(
                uncertified,
                (1.0, 2.0),
                expected_size=2,
                feasibility_tolerance=1e-7,
            )
        )


if __name__ == "__main__":
    unittest.main()
