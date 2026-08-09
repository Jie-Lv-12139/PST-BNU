import inspect
import math
import pickle
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pst_decomp.matpower_luo as matpower_luo
import pst_decomp.matpower_luo_support as matpower_luo_support
from pst_decomp.matpower_acopf import MatpowerACOPFResult, solve_fixed_tap_acopf
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_cglp import MatpowerCGLPCertificate, MatpowerCGLPResult
from pst_decomp.matpower_luo import (
    FactorizedMasterWorkspace,
    MatpowerLuoOracle,
    MatpowerMasterCut,
    MatpowerMasterFeasibilityCut,
    MatpowerMasterSolution,
    solve_factorized_master,
    solve_matpower_luo_decomposition,
)
from pst_decomp.matpower_leaf_parametric import (
    MatpowerLeafParametricBundle,
    MatpowerLeafParametricCut,
)
from pst_decomp.luo_mehrotra_decomposition import ScenarioCut
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    PSTSelectorLayout,
)
from pst_decomp.matpower_perspective import (
    MatpowerPerspectiveFeasibilityCut,
    MatpowerPerspectiveRecourseCut,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_case5_study(taps=(-2, 0, 2)) -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(PSTDevice(5, tuple(taps), 1.0),),
    )


def build_two_pst_case5_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


def make_master_cut(
    coefficients,
    constant,
    *,
    source="test_cut",
) -> MatpowerMasterCut:
    return MatpowerMasterCut(
        coefficients=tuple(coefficients),
        constant=float(constant),
        source=source,
        selected_tap_vector=None,
        scenario_names=("test",),
        probabilities=(1.0,),
        cglp_certificate_count=0,
        max_cglp_certificate_residual=0.0,
        raw_dual_row_count=0,
        missing_dual_row_count=0,
    )


def make_master_feasibility_cut(
    coefficients,
    constant,
    *,
    tap=(0,),
    scenario="test",
) -> MatpowerMasterFeasibilityCut:
    return MatpowerMasterFeasibilityCut(
        coefficients=tuple(coefficients),
        constant=float(constant),
        source="test_root_feasibility_cut",
        selected_tap_vector=tuple(tap),
        scenario_name=scenario,
        primal_slack=1.0,
        dual_objective=1.0,
        dual_objective_gap=0.0,
        dual_relative_gap=0.0,
        anchor_margin=1.0,
        numerical_profile="default",
    )


def make_mock_zero_gap_oracle(objective: float) -> MatpowerLuoOracle:
    return MatpowerLuoOracle(
        scenario_name="load_0_1",
        load_multiplier=1.0,
        tap_vector=(0,),
        method="B3",
        lower_bound=objective,
        upper_bound=objective,
        spatial_status="ROOT_SOCP",
        spatial_nodes=1,
        spatial_branch_count=0,
        leaf_count=1,
        coverage_status="PASS",
        raw_dual_row_count=1,
        missing_dual_row_count=0,
        max_dual_objective_gap=0.0,
        obbt_problem_count=0,
        cycle_cut_count=0,
        edge_minor_cut_count=0,
        angle_envelope_count=0,
        parametric_obbt_cut_count=0,
        ac_balance_residual=0.0,
        ac_limit_violation=0.0,
        leaf_nodes=(),
        frontier_leaf_count=1,
        certified_infeasible_leaf_count=0,
        missing_dual_leaf_count=0,
    )


def make_mock_zero_gap_cglp(
    width: int,
    objective: float,
    scenario: str = "load_0_1",
) -> MatpowerCGLPResult:
    leaf_id = f"{scenario}_leaf_0"
    complement_id = f"{scenario}_unvisited_tap_floor"
    return MatpowerCGLPResult(
        scenario_cut=ScenarioCut(
            scenario=scenario,
            coefficients=(0.0,) * width,
            constant=objective,
            leaf_count=2,
            cglp_objective=objective,
            node_ids=(leaf_id, complement_id),
        ),
        certificates=(
            MatpowerCGLPCertificate(
                node_id=leaf_id,
                sigma_multipliers=(),
                gamma_multipliers=(),
                max_residual=0.0,
            ),
            MatpowerCGLPCertificate(
                node_id=complement_id,
                sigma_multipliers=(),
                gamma_multipliers=(),
                max_residual=0.0,
            ),
        ),
        max_certificate_residual=0.0,
    )


def make_complete_mock_leaf_bundle(width: int) -> MatpowerLeafParametricBundle:
    dual_cut = MatpowerPerspectiveRecourseCut(
        coefficients=(0.0,) * width,
        constant=0.0,
        anchor=(0.0,) * width,
        primal_objective=0.0,
        dual_objective=0.0,
        dual_objective_gap=0.0,
        solver_status="optimal",
    )
    record = MatpowerLeafParametricCut(
        leaf_id=0,
        termination="frontier",
        fixed_node_status="optimal",
        cut=dual_cut,
        selected_value=0.0,
        selected_closure_gap=0.0,
        artificial_active=False,
        wall_seconds=0.0,
    )
    return MatpowerLeafParametricBundle(
        status="PASS",
        cuts=(record,),
        frontier_leaf_count=1,
        attempted_leaf_count=1,
        artificial_leaf_count=0,
        max_dual_objective_gap=0.0,
        max_selected_closure_gap=0.0,
        solver_failure_count=0,
        certificate_failure_count=0,
        time_limit_reached=False,
        wall_seconds=0.0,
    )


def scaled_study(study: MatpowerPSTCase, multiplier: float) -> MatpowerPSTCase:
    return replace(
        study,
        network=replace(
            study.network,
            buses=tuple(
                replace(
                    bus,
                    pd_mw=bus.pd_mw * multiplier,
                    qd_mvar=bus.qd_mvar * multiplier,
                )
                for bus in study.network.buses
            ),
        ),
    )


class MatpowerLuoDecompositionTests(unittest.TestCase):
    def test_block_face_reanchors_scale_additively_not_cartesian(self):
        references = matpower_luo._product_simplex_block_face_references(
            (3, 3, 5),
        )
        self.assertEqual(len(references), 11)
        self.assertEqual(
            len({reference_id for reference_id, _point in references}),
            11,
        )
        for reference_id, point in references:
            with self.subTest(reference_id=reference_id):
                self.assertAlmostEqual(sum(point[:3]), 1.0)
                self.assertAlmostEqual(sum(point[3:6]), 1.0)
                self.assertAlmostEqual(sum(point[6:]), 1.0)
                one_hot_blocks = sum(
                    sorted(point[start:stop]) == [0.0] * (stop - start - 1)
                    + [1.0]
                    for start, stop in ((0, 3), (3, 6), (6, 11))
                )
                self.assertEqual(one_hot_blocks, 1)

    def test_second_order_block_faces_remain_fractional_not_cartesian(self):
        references = matpower_luo._product_simplex_block_face_references(
            (3, 3, 3, 3),
            max_interaction_order=2,
        )
        self.assertEqual(len(references), 66)
        self.assertEqual(
            len({reference_id for reference_id, _point in references}),
            66,
        )
        pairwise_count = 0
        for reference_id, point in references:
            with self.subTest(reference_id=reference_id):
                one_hot_blocks = sum(
                    sorted(point[start : start + 3]) == [0.0, 0.0, 1.0]
                    for start in (0, 3, 6, 9)
                )
                self.assertIn(one_hot_blocks, {1, 2})
                self.assertLess(one_hot_blocks, 4)
                pairwise_count += one_hot_blocks == 2
        self.assertEqual(pairwise_count, 54)

    def test_block_faces_reject_a_full_product_interaction(self):
        with self.assertRaisesRegex(ValueError, "fractional selector block"):
            matpower_luo._product_simplex_block_face_references(
                (3, 3),
                max_interaction_order=2,
            )

    def test_fractional_reanchor_order_is_decoupled_but_never_full(self):
        layout = PSTSelectorLayout(((-1, 0, 1),) * 4)
        self.assertEqual(
            matpower_luo._normalise_fractional_reanchor_interaction_order(
                layout,
                3,
                default_order=2,
            ),
            3,
        )
        with self.assertRaisesRegex(ValueError, "fractional selector block"):
            matpower_luo._normalise_fractional_reanchor_interaction_order(
                layout,
                4,
                default_order=2,
            )

    def test_fractional_reanchor_round_limit_is_positive_and_bounded(self):
        self.assertEqual(
            matpower_luo._normalise_fractional_reanchor_rounds(3),
            3,
        )
        for value in (0, -1, True):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "positive integer"):
                    matpower_luo._normalise_fractional_reanchor_rounds(value)

        study = build_two_pst_case5_study()
        with self.assertRaisesRegex(
            ValueError,
            "cannot exceed partition reference",
        ):
            solve_matpower_luo_decomposition(
                study,
                method="M",
                use_leaf_parametric_cuts=True,
                partition_reference_max_rounds=2,
                fractional_reanchor_max_rounds=3,
            )

    def test_fractional_preconditioner_runs_before_any_pure_reference(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        leaf_bundle = make_complete_mock_leaf_bundle(layout.width)
        oracle = replace(
            make_mock_zero_gap_oracle(10.0),
            tap_vector=(0, 0),
            method="M",
            leaf_parametric_bundle=leaf_bundle,
            leaf_parametric_status="PASS",
        )
        context = SimpleNamespace(
            name=oracle.scenario_name,
            study=study,
            pobbt=None,
        )

        def solve_pool(_study, _bundle, references, **_kwargs):
            rows = ()
            for index, (reference_id, point) in enumerate(references):
                scenario_cut = ScenarioCut(
                    scenario=oracle.scenario_name,
                    coefficients=(0.0,) * layout.width,
                    constant=float(index),
                    leaf_count=1,
                    cglp_objective=float(index),
                    node_ids=(f"leaf_{index}",),
                )
                rows += (SimpleNamespace(
                    reference_id=reference_id,
                    y_reference=point,
                    status="PASS",
                    cglp=MatpowerCGLPResult(
                        scenario_cut=scenario_cut,
                        certificates=(MatpowerCGLPCertificate(
                            node_id=f"leaf_{index}",
                            sigma_multipliers=(),
                            gamma_multipliers=(),
                            max_residual=0.0,
                        ),),
                        max_certificate_residual=0.0,
                    ),
                    leaf_baseline_cuts=(object(), object()),
                ),)
            return SimpleNamespace(
                status="PASS",
                rows=rows,
                attempted_leaf_solve_count=2 * len(references),
            )

        with (
            patch.object(
                matpower_luo,
                "solve_matpower_leaf_partition_reference_pool",
                side_effect=solve_pool,
            ) as mocked_pool,
            patch.object(
                MatpowerPSTCase,
                "tap_vectors",
                side_effect=AssertionError(
                    "fractional preconditioner enumerated taps"
                ),
            ),
        ):
            result = matpower_luo._build_partition_fractional_preconditioner(
                contexts=(context,),
                oracles=(oracle,),
                nominal=(1.0,),
                total_variation_radius=0.0,
                artificial_penalty=1e6,
                deadline=None,
            )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(len(result.cuts), 7)
        self.assertEqual(result.leaf_solve_count, 14)
        self.assertTrue(all(
            cut.selected_tap_vector is None for cut in result.cuts
        ))
        references = mocked_pool.call_args.args[2]
        self.assertEqual(len(references), 7)
        self.assertEqual(references[0][0], "product_simplex_core")
        for _reference_id, point in references:
            pure_blocks = sum(
                sorted(point[start:stop]) == [0.0, 0.0, 1.0]
                for start, stop in ((0, 3), (3, 6))
            )
            self.assertLess(pure_blocks, 2)

    def test_fractional_preconditioner_can_follow_new_kocuk_partitions(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        leaf_bundle = make_complete_mock_leaf_bundle(layout.width)
        oracle_template = replace(
            make_mock_zero_gap_oracle(10.0),
            tap_vector=(-1,),
            method="M",
            leaf_parametric_bundle=leaf_bundle,
            leaf_parametric_status="PASS",
        )
        context = SimpleNamespace(
            name=oracle_template.scenario_name,
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )
        fractional_sources = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            return replace(oracle_template, tap_vector=tuple(tap_vector))

        def build_fractional_round(**kwargs):
            tap = tuple(kwargs["oracles"][0].tap_vector)
            fractional_sources.append(tap)
            encoded = layout.encode(tap)
            cut = make_master_cut(
                tuple(5.0 * value for value in encoded),
                0.0,
                source=(
                    "luo_bnu_cglp_m_partition_block_face_"
                    "reanchored_baseline_test"
                ),
            )
            return matpower_luo._PartitionReferenceRound(
                status="PASS",
                cuts=(cut,),
                leaf_solve_count=1,
                selection_failure_count=0,
                wall_seconds=0.0,
            )

        empty_round = matpower_luo._PartitionReferenceRound(
            status="PASS",
            cuts=(),
            leaf_solve_count=0,
            selection_failure_count=0,
            wall_seconds=0.0,
        )
        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(
                matpower_luo,
                "_solve_oracle",
                side_effect=solve_oracle,
            ),
            patch.object(
                matpower_luo,
                "_build_partition_fractional_preconditioner",
                side_effect=build_fractional_round,
            ),
            patch.object(
                matpower_luo,
                "_build_partition_reference_round",
                return_value=empty_round,
            ),
            patch.object(
                matpower_luo,
                "_build_aggregated_luo_cut",
                return_value=None,
            ),
            patch.object(
                matpower_luo,
                "_build_aggregated_selected_perspective_cut",
                return_value=None,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                relative_gap_tolerance=0.0,
                max_iterations=3,
                max_wall_seconds=None,
                require_branching_certificate=False,
                use_leaf_parametric_cuts=True,
                partition_reference_max_rounds=3,
                partition_transfer_mode="full",
                fractional_reanchor_max_rounds=3,
                initial_tap_vector=(-1,),
            )

        self.assertEqual(fractional_sources, [(-1,), (0,), (1,)])
        self.assertEqual(
            result.partition_fractional_reanchor_round_count,
            3,
        )
        self.assertEqual(
            result.partition_fractional_reanchor_master_cut_count,
            3,
        )

    def test_fractional_preconditioner_parallelizes_across_scenarios(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        leaf_bundle = make_complete_mock_leaf_bundle(layout.width)
        scenario_names = ("scenario_a", "scenario_b")
        oracles = tuple(
            replace(
                make_mock_zero_gap_oracle(10.0),
                scenario_name=name,
                tap_vector=(0, 0),
                method="M",
                leaf_parametric_bundle=leaf_bundle,
                leaf_parametric_status="PASS",
            )
            for name in scenario_names
        )
        contexts = tuple(
            SimpleNamespace(name=name, study=study, pobbt=None)
            for name in scenario_names
        )

        def make_pool(name, references):
            rows = ()
            for index, (reference_id, point) in enumerate(references):
                scenario_cut = ScenarioCut(
                    scenario=name,
                    coefficients=(0.0,) * layout.width,
                    constant=float(index),
                    leaf_count=1,
                    cglp_objective=float(index),
                    node_ids=(f"{name}_leaf_{index}",),
                )
                rows += (SimpleNamespace(
                    reference_id=reference_id,
                    y_reference=point,
                    status="PASS",
                    cglp=MatpowerCGLPResult(
                        scenario_cut=scenario_cut,
                        certificates=(MatpowerCGLPCertificate(
                            node_id=f"{name}_leaf_{index}",
                            sigma_multipliers=(),
                            gamma_multipliers=(),
                            max_residual=0.0,
                        ),),
                        max_certificate_residual=0.0,
                    ),
                    leaf_baseline_cuts=(object(),),
                ),)
            return SimpleNamespace(
                status="PASS",
                rows=rows,
                attempted_leaf_solve_count=len(references),
                wall_seconds=1.0,
            )

        class FakeParallelExecutor:
            workers = 2

            def __init__(self):
                self.calls = []

            def solve_fractional_reanchor_batch(
                self,
                batch_contexts,
                batch_oracles,
                references,
                **kwargs,
            ):
                self.calls.append((
                    tuple(context.name for context in batch_contexts),
                    tuple(oracle.scenario_name for oracle in batch_oracles),
                    tuple(references),
                    kwargs,
                ))
                return SimpleNamespace(
                    pools=tuple(
                        make_pool(name, references) for name in scenario_names
                    ),
                    effective_workers=2,
                )

        executor = FakeParallelExecutor()
        result = matpower_luo._build_partition_fractional_preconditioner(
            contexts=contexts,
            oracles=oracles,
            nominal=(0.5, 0.5),
            total_variation_radius=0.0,
            artificial_penalty=1e6,
            deadline=None,
            scenario_executor=executor,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(len(result.cuts), 7)
        self.assertEqual(result.leaf_solve_count, 14)
        self.assertEqual(result.scenario_workers_effective, 2)
        self.assertEqual(len(executor.calls), 1)
        self.assertEqual(executor.calls[0][0], scenario_names)
        self.assertEqual(executor.calls[0][1], scenario_names)
        self.assertEqual(len(executor.calls[0][2]), 7)

        task = matpower_luo._ScenarioFractionalReanchorTask(
            context=contexts[0],
            oracle=oracles[0],
            references=tuple(executor.calls[0][2]),
            artificial_penalty=1e6,
            wall_deadline=None,
        )
        restored = pickle.loads(pickle.dumps(task))
        self.assertEqual(restored.context.name, scenario_names[0])
        self.assertEqual(restored.oracle.scenario_name, scenario_names[0])
        self.assertEqual(restored.references, task.references)

    def test_fractional_reanchor_executor_gives_each_parallel_scenario_wave_budget(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        leaf_bundle = make_complete_mock_leaf_bundle(layout.width)
        names = ("scenario_a", "scenario_b")
        contexts = tuple(
            SimpleNamespace(name=name, study=study, pobbt=None)
            for name in names
        )
        oracles = tuple(
            replace(
                make_mock_zero_gap_oracle(10.0),
                scenario_name=name,
                leaf_parametric_bundle=leaf_bundle,
            )
            for name in names
        )

        class ImmediateFuture:
            def __init__(self, value):
                self.value = value

            def result(self):
                return self.value

        class ImmediatePool:
            def __init__(self):
                self.tasks = []

            def submit(self, function, task):
                self.tasks.append(task)
                return ImmediateFuture(function(task))

        process_pool = ImmediatePool()
        executor = matpower_luo._ScenarioOracleExecutor(
            workers=2,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
        )
        with (
            patch.object(
                executor,
                "_process_pool",
                return_value=process_pool,
            ),
            patch.object(
                matpower_luo,
                "_execute_scenario_fractional_reanchor_task",
                side_effect=lambda task: SimpleNamespace(
                    status="PASS",
                    wall_seconds=1.0,
                    scenario=task.context.name,
                ),
            ),
        ):
            batch = executor.solve_fractional_reanchor_batch(
                contexts,
                oracles,
                (("core", (0.5,) * layout.width),),
                artificial_penalty=1e6,
                max_wall_seconds=10.0,
            )

        self.assertEqual(batch.effective_workers, 2)
        self.assertEqual(batch.work_seconds, 2.0)
        self.assertEqual(tuple(pool.scenario for pool in batch.pools), names)
        self.assertEqual(len(process_pool.tasks), 2)
        deadlines = tuple(task.wall_deadline for task in process_pool.tasks)
        self.assertIsNotNone(deadlines[0])
        self.assertAlmostEqual(deadlines[0], deadlines[1])

    def test_partition_reference_round_limit_requires_pure_m_leaf_path(self):
        study = build_case5_study(taps=(-1, 0, 1))
        with self.assertRaisesRegex(ValueError, "nonnegative integer"):
            solve_matpower_luo_decomposition(
                study,
                method="M",
                partition_reference_max_rounds=True,
            )
        with self.assertRaisesRegex(ValueError, "require method M"):
            solve_matpower_luo_decomposition(
                study,
                method="B5",
                partition_reference_max_rounds=1,
            )
        with self.assertRaisesRegex(ValueError, "require leaf-parametric"):
            solve_matpower_luo_decomposition(
                study,
                method="M",
                partition_reference_max_rounds=1,
            )
        with self.assertRaisesRegex(ValueError, "partition transfer mode"):
            solve_matpower_luo_decomposition(
                study,
                partition_transfer_mode="hybrid",
            )
        with self.assertRaisesRegex(ValueError, "requires partition reference"):
            solve_matpower_luo_decomposition(
                study,
                partition_transfer_mode="pareto",
            )

    def test_partition_reference_round_retains_baseline_and_dual_core(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        leaf_bundle = make_complete_mock_leaf_bundle(layout.width)
        oracle = replace(
            make_mock_zero_gap_oracle(10.0),
            method="M",
            leaf_parametric_bundle=leaf_bundle,
            leaf_parametric_status="PASS",
        )
        context = SimpleNamespace(
            name=oracle.scenario_name,
            study=study,
            pobbt=SimpleNamespace(cuts=("pobbt",)),
        )
        certificate = MatpowerCGLPCertificate(
            node_id="load_0_1_leaf_0",
            sigma_multipliers=(),
            gamma_multipliers=(),
            max_residual=0.0,
        )

        def cglp(coefficients, constant):
            scenario_cut = ScenarioCut(
                scenario="load_0_1",
                coefficients=coefficients,
                constant=constant,
                leaf_count=1,
                cglp_objective=constant,
                node_ids=(certificate.node_id,),
            )
            return MatpowerCGLPResult(
                scenario_cut=scenario_cut,
                certificates=(certificate,),
                max_certificate_residual=0.0,
            )

        row = SimpleNamespace(
            status="PASS",
            cglp=cglp((0.0, 5.0, 0.0), 10.0),
            leaf_baseline_cuts=(object(), object()),
        )
        reanchored_pool = SimpleNamespace(
            status="PASS",
            rows=(row,),
            attempted_leaf_solve_count=2,
            selection_failure_count=0,
        )
        source_pool = SimpleNamespace(
            status="PASS",
            rows=(
                SimpleNamespace(
                    reference_id="current_master",
                    status="PASS",
                    cglp=cglp((1.0, 6.0, 2.0), 20.0),
                    selected_row_count=2,
                ),
                SimpleNamespace(
                    reference_id="product_simplex_core",
                    status="PASS",
                    cglp=cglp((2.0, 7.0, 3.0), 30.0),
                    selected_row_count=2,
                ),
            ),
            source_anchor_leaf_solve_count=2,
            selection_failure_count=0,
            selection_fallback_count=0,
        )

        with (
            patch.object(
                matpower_luo,
                "solve_matpower_leaf_partition_reference_pool",
                return_value=reanchored_pool,
            ) as solve_pool,
            patch.object(
                matpower_luo,
                "solve_matpower_leaf_source_reference_pool",
                return_value=source_pool,
            ) as solve_source_pool,
            patch.object(
                MatpowerPSTCase,
                "tap_vectors",
                side_effect=AssertionError("partition separator enumerated taps"),
            ),
        ):
            result = matpower_luo._build_partition_reference_round(
                contexts=(context,),
                oracles=(oracle,),
                reference_tap=(0,),
                nominal=(1.0,),
                total_variation_radius=0.0,
                artificial_penalty=1e6,
                deadline=None,
            )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.leaf_solve_count, 4)
        self.assertEqual(result.selection_fallback_count, 0)
        self.assertEqual(len(result.cuts), 3)
        self.assertEqual(
            tuple(cut.source for cut in result.cuts),
            (
                "luo_bnu_cglp_m_partition_reference_baseline",
                "luo_bnu_cglp_m_partition_dual_feasible_current_reference",
                "luo_bnu_cglp_m_partition_dual_feasible_core_reference",
            ),
        )
        y_reference = layout.encode((0,))
        self.assertAlmostEqual(result.cuts[0].value(y_reference), 15.0)
        self.assertAlmostEqual(result.cuts[1].value(y_reference), 26.0)
        self.assertAlmostEqual(result.cuts[2].value(y_reference), 37.0)
        self.assertAlmostEqual(
            result.cuts[2].value((1.0 / 3.0,) * 3),
            34.0,
        )
        self.assertEqual(result.cuts[0].raw_dual_row_count, 2)
        self.assertEqual(result.cuts[1].raw_dual_row_count, 2)
        self.assertEqual(result.cuts[2].raw_dual_row_count, 2)
        self.assertEqual(
            solve_pool.call_args.kwargs["parametric_obbt_cuts"],
            ("pobbt",),
        )
        self.assertFalse(
            solve_pool.call_args.kwargs["select_optimal_face"]
        )
        self.assertEqual(len(solve_pool.call_args.args[2]), 1)
        self.assertEqual(
            solve_source_pool.call_args.args[1],
            oracle.tap_vector,
        )
        self.assertEqual(
            solve_source_pool.call_args.args[3],
            (
                ("current_master", y_reference),
                ("product_simplex_core", (1.0 / 3.0,) * 3),
            ),
        )
        self.assertIsNone(
            solve_source_pool.call_args.kwargs["y_separation"]
        )
        self.assertEqual(
            solve_source_pool.call_args.kwargs["separation_references"],
            (
                ("current_master", y_reference),
                ("product_simplex_core", (1.0 / 3.0,) * 3),
            ),
        )

        with (
            patch.object(
                matpower_luo,
                "solve_matpower_leaf_partition_reference_pool",
                return_value=reanchored_pool,
            ),
            patch.object(
                matpower_luo,
                "solve_matpower_leaf_source_reference_pool",
                side_effect=AssertionError("baseline mode selected Pareto rows"),
            ),
        ):
            baseline_only = matpower_luo._build_partition_reference_round(
                contexts=(context,),
                oracles=(oracle,),
                reference_tap=(0,),
                nominal=(1.0,),
                total_variation_radius=0.0,
                artificial_penalty=1e6,
                deadline=None,
                include_source_reference=False,
            )

        self.assertEqual(baseline_only.status, "PASS")
        self.assertEqual(baseline_only.leaf_solve_count, 2)
        self.assertEqual(len(baseline_only.cuts), 1)
        self.assertEqual(
            baseline_only.cuts[0].source,
            "luo_bnu_cglp_m_partition_reference_baseline",
        )

    def test_partition_reference_cut_closes_master_before_second_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        leaf_bundle = make_complete_mock_leaf_bundle(layout.width)
        oracle_template = replace(
            make_mock_zero_gap_oracle(0.0),
            method="M",
            lower_bound=0.0,
            upper_bound=100.0,
            obbt_problem_count=1,
            cycle_cut_count=1,
            edge_minor_cut_count=1,
            angle_envelope_count=1,
            parametric_obbt_cut_count=1,
            leaf_parametric_bundle=leaf_bundle,
            leaf_parametric_status="PASS",
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=SimpleNamespace(
                cuts=(),
                solver_failure_count=0,
                time_limit_reached=False,
                model_build_count=4,
                reoptimization_count=10,
                solver_recovery_attempt_count=3,
                solver_recovered_cut_count=3,
                solver_recovery_failure_count=0,
            ),
        )
        leaf_id = "load_0_1_leaf_0"
        scenario_cglp = MatpowerCGLPResult(
            scenario_cut=ScenarioCut(
                scenario="load_0_1",
                coefficients=(0.0,) * layout.width,
                constant=0.0,
                leaf_count=1,
                cglp_objective=0.0,
                node_ids=(leaf_id,),
            ),
            certificates=(MatpowerCGLPCertificate(
                node_id=leaf_id,
                sigma_multipliers=(),
                gamma_multipliers=(),
                max_residual=0.0,
            ),),
            max_certificate_residual=0.0,
        )
        transfer_cut = MatpowerMasterCut(
            coefficients=(0.0,) * layout.width,
            constant=100.0,
            source="luo_bnu_cglp_m_partition_reference_baseline",
            selected_tap_vector=(0,),
            scenario_names=("load_0_1",),
            probabilities=(1.0,),
            cglp_certificate_count=1,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=1,
            missing_dual_row_count=0,
        )
        selected_taps = []
        transfer_events = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            selected_taps.append(tuple(tap_vector))
            return replace(oracle_template, tap_vector=tuple(tap_vector))

        def build_fractional_round(**_kwargs):
            transfer_events.append("fractional_preconditioner")
            return matpower_luo._PartitionReferenceRound(
                status="PASS",
                cuts=(),
                leaf_solve_count=0,
                selection_failure_count=0,
                wall_seconds=0.0,
                reanchor_model_build_count=2,
                reanchor_reoptimization_count=4,
                reanchor_solver_recovery_attempt_count=1,
                reanchor_solver_recovered_cut_count=1,
                reanchor_refinement_solve_count=2,
                reanchor_refined_cut_count=1,
            )

        def build_reference_round(**_kwargs):
            transfer_events.append("pure_reference")
            return matpower_luo._PartitionReferenceRound(
                status="PARTIAL",
                cuts=(transfer_cut,),
                leaf_solve_count=1,
                selection_failure_count=0,
                wall_seconds=0.01,
                reanchor_model_build_count=3,
                reanchor_reoptimization_count=5,
                reanchor_solver_recovery_attempt_count=2,
                reanchor_solver_recovered_cut_count=1,
                reanchor_solver_recovery_failure_count=1,
                reanchor_refinement_solve_count=3,
                reanchor_refined_cut_count=2,
            )

        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=scenario_cglp,
            ),
            patch.object(
                matpower_luo,
                "_build_partition_reference_round",
                side_effect=build_reference_round,
            ) as build_round,
            patch.object(
                matpower_luo,
                "_build_partition_fractional_preconditioner",
                side_effect=build_fractional_round,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                relative_gap_tolerance=0.0,
                max_iterations=2,
                max_wall_seconds=None,
                require_branching_certificate=False,
                use_leaf_parametric_cuts=True,
                partition_reference_max_rounds=1,
            )

        self.assertEqual(selected_taps, [(0,)])
        self.assertEqual(
            transfer_events,
            ["fractional_preconditioner", "pure_reference"],
        )
        self.assertEqual(build_round.call_count, 1)
        self.assertEqual(result.evaluated_tap_vectors, ((0,),))
        self.assertEqual(result.partition_reference_tap_vectors, ((0,),))
        self.assertEqual(result.partition_reference_round_count, 1)
        self.assertEqual(result.partition_reference_distinct_tap_count, 1)
        self.assertEqual(
            result.full_oracle_and_reference_distinct_tap_count,
            1,
        )
        self.assertAlmostEqual(
            result.full_oracle_and_reference_tap_fraction,
            1.0 / 3.0,
        )
        self.assertEqual(result.partition_reference_master_cut_count, 1)
        self.assertEqual(result.partition_transfer_mode, "full")
        self.assertEqual(result.partition_baseline_master_cut_count, 1)
        self.assertEqual(result.partition_pareto_master_cut_count, 0)
        self.assertEqual(
            result.partition_fractional_reanchor_master_cut_count,
            0,
        )
        self.assertEqual(result.partition_reference_leaf_solve_count, 1)
        self.assertEqual(result.partition_reanchor_model_build_count, 5)
        self.assertEqual(result.partition_reanchor_reoptimization_count, 9)
        self.assertEqual(
            result.partition_reanchor_solver_recovery_attempt_count,
            3,
        )
        self.assertEqual(
            result.partition_reanchor_solver_recovered_cut_count,
            2,
        )
        self.assertEqual(
            result.partition_reanchor_solver_recovery_failure_count,
            1,
        )
        self.assertEqual(result.partition_reanchor_refinement_solve_count, 5)
        self.assertEqual(result.partition_reanchor_refined_cut_count, 3)
        self.assertEqual(result.perspective_obbt_model_build_count, 4)
        self.assertEqual(result.perspective_obbt_reoptimization_count, 10)
        self.assertEqual(
            result.perspective_obbt_solver_recovery_attempt_count,
            3,
        )
        self.assertEqual(
            result.perspective_obbt_solver_recovered_cut_count,
            3,
        )
        self.assertEqual(
            result.perspective_obbt_solver_recovery_failure_count,
            0,
        )
        self.assertEqual(result.partition_reference_failure_count, 1)
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.lower_bound, 100.0)
        self.assertEqual(result.upper_bound, 100.0)

    def test_luo_aggregates_optional_cycle_sdp_solver_diagnostics(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        oracle = replace(
            make_mock_zero_gap_oracle(objective),
            cycle_sdp_solver_error_count=2,
            cycle_sdp_skipped_cycle_count=1,
        )
        cglp = make_mock_zero_gap_cglp(study.selector_layout.width, objective)

        with (
            patch.object(matpower_luo, "_solve_oracle", return_value=oracle),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=cglp,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=0.0,
                max_iterations=1,
                max_wall_seconds=None,
                require_branching_certificate=False,
            )

        self.assertTrue(result.oracles)
        self.assertEqual(
            result.cycle_sdp_solver_error_count,
            sum(row.cycle_sdp_solver_error_count for row in result.oracles),
        )
        self.assertEqual(
            result.cycle_sdp_skipped_cycle_count,
            sum(row.cycle_sdp_skipped_cycle_count for row in result.oracles),
        )

    def test_attempted_leaf_bundle_failure_cannot_fall_back_to_raw_strict_status(self):
        oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_parametric_bundle=SimpleNamespace(
                complete=False,
                frontier_leaf_count=1,
                cuts=(),
            ),
            leaf_parametric_status="CERTIFICATE_FAILURE",
        )

        self.assertFalse(
            matpower_luo_support._oracle_has_complete_leaf_certificate(oracle)
        )
        root_view = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_parametric_status="NOT_APPLICABLE_ROOT_VIEW",
        )
        self.assertTrue(
            matpower_luo_support._oracle_has_complete_leaf_certificate(
                root_view
            )
        )

    def test_leaf_cglp_must_close_selected_oracle_bound(self):
        record = SimpleNamespace(leaf_id=0)
        bundle = SimpleNamespace(
            complete=True,
            frontier_leaf_count=1,
            cuts=(record,),
            max_dual_objective_gap=0.0,
            max_dual_relative_gap=0.0,
            dual_audit_pass=True,
            max_selected_closure_gap=0.0,
        )
        oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_parametric_bundle=bundle,
            leaf_parametric_status="PASS",
        )

        def cglp(value):
            leaf_id = "load_0_1_leaf_0"
            return MatpowerCGLPResult(
                scenario_cut=ScenarioCut(
                    scenario="load_0_1",
                    coefficients=(0.0,),
                    constant=value,
                    leaf_count=1,
                    cglp_objective=value,
                    node_ids=(leaf_id,),
                ),
                certificates=(MatpowerCGLPCertificate(
                    node_id=leaf_id,
                    sigma_multipliers=(),
                    gamma_multipliers=(),
                    max_residual=0.0,
                ),),
                max_certificate_residual=0.0,
            )

        self.assertFalse(
            matpower_luo._scenario_cglp_supports_master(
                cglp(99.0), oracle, (1,)
            )
        )
        self.assertTrue(
            matpower_luo._scenario_cglp_supports_master(
                cglp(99.9999), oracle, (1,)
            )
        )

    def test_unclosed_leaf_cglp_falls_back_to_complete_raw_frontier(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        record = SimpleNamespace(leaf_id=0)
        leaf_bundle = SimpleNamespace(
            complete=True,
            frontier_leaf_count=1,
            cuts=(record,),
            max_dual_objective_gap=0.0,
            max_dual_relative_gap=0.0,
            dual_audit_pass=True,
            max_selected_closure_gap=0.0,
            softened_dual_row_count=999,
        )
        oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_parametric_bundle=leaf_bundle,
            leaf_parametric_status="PASS",
        )

        def cglp(value, *, raw):
            leaf_id = "load_0_1_leaf_0"
            node_ids = (
                (leaf_id, "load_0_1_unvisited_tap_floor")
                if raw else (leaf_id,)
            )
            return MatpowerCGLPResult(
                scenario_cut=ScenarioCut(
                    scenario="load_0_1",
                    coefficients=(0.0,) * layout.width,
                    constant=value,
                    leaf_count=len(node_ids),
                    cglp_objective=value,
                    node_ids=node_ids,
                ),
                certificates=tuple(
                    MatpowerCGLPCertificate(
                        node_id=node_id,
                        sigma_multipliers=(),
                        gamma_multipliers=(),
                        max_residual=0.0,
                    )
                    for node_id in node_ids
                ),
                max_certificate_residual=0.0,
            )

        def build_cglp(oracle_view, *_args):
            raw = oracle_view.leaf_parametric_bundle is None
            return cglp(100.0 if raw else 50.0, raw=raw)

        with patch(
            "pst_decomp.matpower_luo._build_scenario_cglp_cut",
            side_effect=build_cglp,
        ):
            aggregate = matpower_luo._build_aggregated_luo_cut(
                oracles=(oracle,),
                contexts=(SimpleNamespace(floor=0.0),),
                layout=layout,
                selected_tap=(0,),
                nominal=(1.0,),
                total_variation_radius=0.0,
                source="luo_bnu_cglp_m_leaf_parametric_refinement",
            )

        self.assertIsNotNone(aggregate)
        self.assertEqual(
            aggregate.cut.source,
            "luo_bnu_cglp_m_leaf_parametric_raw_fallback_refinement",
        )
        self.assertAlmostEqual(
            aggregate.cut.value(layout.encode((0,))),
            100.0,
        )
        self.assertEqual(aggregate.cut.raw_dual_row_count, 1)
        self.assertEqual(aggregate.probabilities, (1.0,))
        self.assertEqual(len(aggregate.backing_oracles), 1)
        raw_backing = aggregate.backing_oracles[0]
        self.assertIsNone(raw_backing.leaf_parametric_bundle)
        self.assertEqual(
            raw_backing.leaf_parametric_status,
            "NOT_APPLICABLE_RAW_CGLP_FALLBACK",
        )
        self.assertIs(oracle.leaf_parametric_bundle, leaf_bundle)

    def test_incomplete_optional_leaf_bundle_records_raw_backing_provenance(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        incomplete_bundle = SimpleNamespace(
            complete=False,
            frontier_leaf_count=1,
            cuts=(),
            max_dual_objective_gap=math.inf,
            max_dual_relative_gap=math.inf,
            dual_audit_pass=False,
            max_selected_closure_gap=math.inf,
        )
        oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_parametric_bundle=incomplete_bundle,
            leaf_parametric_status="TIME_LIMIT",
        )
        leaf_id = "load_0_1_leaf_0"
        node_ids = (leaf_id, "load_0_1_unvisited_tap_floor")
        raw_cglp = MatpowerCGLPResult(
            scenario_cut=ScenarioCut(
                scenario="load_0_1",
                coefficients=(0.0,) * layout.width,
                constant=100.0,
                leaf_count=len(node_ids),
                cglp_objective=100.0,
                node_ids=node_ids,
            ),
            certificates=tuple(
                MatpowerCGLPCertificate(
                    node_id=node_id,
                    sigma_multipliers=(),
                    gamma_multipliers=(),
                    max_residual=0.0,
                )
                for node_id in node_ids
            ),
            max_certificate_residual=0.0,
        )

        with patch(
            "pst_decomp.matpower_luo._build_scenario_cglp_cut",
            return_value=raw_cglp,
        ):
            aggregate = matpower_luo._build_aggregated_luo_cut(
                oracles=(oracle,),
                contexts=(SimpleNamespace(floor=0.0),),
                layout=layout,
                selected_tap=(0,),
                nominal=(1.0,),
                total_variation_radius=0.0,
                source="luo_bnu_cglp_m_spatial_refinement",
            )

        self.assertIsNotNone(aggregate)
        self.assertEqual(
            aggregate.cut.source,
            "luo_bnu_cglp_m_spatial_refinement_raw_fallback",
        )
        self.assertAlmostEqual(
            aggregate.cut.value(layout.encode((0,))),
            100.0,
        )
        raw_backing = aggregate.backing_oracles[0]
        self.assertIsNone(raw_backing.leaf_parametric_bundle)
        self.assertEqual(
            raw_backing.leaf_parametric_status,
            "NOT_APPLICABLE_RAW_CGLP_FALLBACK",
        )
        self.assertTrue(
            matpower_luo_support._oracle_has_complete_leaf_certificate(
                raw_backing
            )
        )
        self.assertIs(oracle.leaf_parametric_bundle, incomplete_bundle)

    def test_unclosed_leaf_cglp_rejects_incomplete_raw_frontier(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        leaf_bundle = SimpleNamespace(
            complete=True,
            frontier_leaf_count=1,
            cuts=(SimpleNamespace(leaf_id=0),),
            max_dual_objective_gap=0.0,
            max_dual_relative_gap=0.0,
            dual_audit_pass=True,
            max_selected_closure_gap=0.0,
        )
        oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_parametric_bundle=leaf_bundle,
            leaf_parametric_status="PASS",
            missing_dual_leaf_count=1,
        )
        leaf_id = "load_0_1_leaf_0"
        weak_leaf_cglp = MatpowerCGLPResult(
            scenario_cut=ScenarioCut(
                scenario="load_0_1",
                coefficients=(0.0,) * layout.width,
                constant=50.0,
                leaf_count=1,
                cglp_objective=50.0,
                node_ids=(leaf_id,),
            ),
            certificates=(
                MatpowerCGLPCertificate(
                    node_id=leaf_id,
                    sigma_multipliers=(),
                    gamma_multipliers=(),
                    max_residual=0.0,
                ),
            ),
            max_certificate_residual=0.0,
        )

        with patch(
            "pst_decomp.matpower_luo._build_scenario_cglp_cut",
            return_value=weak_leaf_cglp,
        ) as build_cglp:
            aggregate = matpower_luo._build_aggregated_luo_cut(
                oracles=(oracle,),
                contexts=(SimpleNamespace(floor=0.0),),
                layout=layout,
                selected_tap=(0,),
                nominal=(1.0,),
                total_variation_radius=0.0,
                source="luo_bnu_cglp_m_leaf_parametric_refinement",
            )

            self.assertIsNone(aggregate)
            self.assertEqual(build_cglp.call_count, 1)

    def test_complete_parametric_bundle_covers_raw_dual_leaf_gap(self):
        bundle = SimpleNamespace(
            complete=True,
            frontier_leaf_count=2,
            cuts=(SimpleNamespace(leaf_id=0), SimpleNamespace(leaf_id=1)),
            max_dual_objective_gap=0.0,
            max_dual_relative_gap=0.0,
            dual_audit_pass=True,
            max_selected_closure_gap=0.0,
        )
        covered = replace(
            make_mock_zero_gap_oracle(100.0),
            frontier_leaf_count=2,
            missing_dual_leaf_count=1,
            leaf_parametric_bundle=bundle,
            leaf_parametric_status="PASS",
        )
        uncovered = replace(
            covered,
            leaf_parametric_bundle=None,
            leaf_parametric_status="NOT_APPLICABLE_RAW_CGLP_FALLBACK",
        )

        self.assertEqual(
            matpower_luo._uncovered_missing_dual_leaf_count(covered),
            0,
        )
        self.assertEqual(
            matpower_luo._uncovered_missing_dual_leaf_count(uncovered),
            1,
        )

    def test_factorized_master_uses_product_blocks_and_additive_tie_break(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        unique_cut = make_master_cut((0.0, 4.0, 7.0, 6.0, 3.0, 0.0), 10.0)
        support_cut = make_master_cut((1.0, 0.0, 0.0, 0.0, 0.0, 1.0), 8.0)

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("factorized master materialized tap vectors"),
        ):
            solution = solve_factorized_master(
                study,
                (unique_cut, support_cut),
                global_floor=-100.0,
            )
            tie_solution = solve_factorized_master(
                study,
                (make_master_cut((0.0,) * layout.width, 4.0),),
                global_floor=-100.0,
            )
            excluded_tie_solution = solve_factorized_master(
                study,
                (make_master_cut((0.0,) * layout.width, 4.0),),
                global_floor=-100.0,
                excluded_tap_vectors=((0, 0),),
            )

        self.assertEqual(layout.width, 6)
        self.assertEqual(solution.selected_tap_vector, (-1, 1))
        self.assertEqual(solution.y, layout.encode((-1, 1)))
        self.assertTrue(
            all(sum(solution.y[layout.block_slice(index)]) == 1 for index in range(2))
        )
        self.assertTrue(
            all(
                solution.eta >= cut.value(solution.y)
                for cut in (unique_cut, support_cut)
            )
        )
        self.assertEqual(tie_solution.selected_tap_vector, (0, 0))
        self.assertNotEqual(excluded_tie_solution.selected_tap_vector, (0, 0))

    def test_persistent_master_matches_stateless_after_incremental_rows(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        cuts = [make_master_cut((0.0,) * layout.width, 4.0)]
        excluded = []
        workspace = FactorizedMasterWorkspace(study, -100.0)

        def compare():
            reference = solve_factorized_master(
                study,
                tuple(cuts),
                -100.0,
                excluded_tap_vectors=tuple(excluded),
            )
            persistent = solve_factorized_master(
                study,
                cuts,
                -100.0,
                excluded_tap_vectors=excluded,
                workspace=workspace,
            )
            self.assertEqual(persistent.status, reference.status)
            self.assertEqual(
                persistent.selected_tap_vector,
                reference.selected_tap_vector,
            )
            self.assertEqual(persistent.y, reference.y)
            self.assertAlmostEqual(persistent.lower_bound, reference.lower_bound)
            return persistent

        first = compare()
        cuts.append(make_master_cut((0.0, 4.0, 7.0, 6.0, 3.0, 0.0), 10.0))
        second = compare()
        cuts.append(make_master_cut((1.0, 0.0, 0.0, 0.0, 0.0, 1.0), 8.0))
        third = compare()
        excluded.append(third.selected_tap_vector)
        fourth = compare()

        self.assertNotEqual(first.selected_tap_vector, second.selected_tap_vector)
        self.assertNotEqual(third.selected_tap_vector, fourth.selected_tap_vector)
        self.assertEqual(workspace.model_build_count, 1)
        self.assertEqual(workspace.logical_solve_count, 4)
        self.assertEqual(workspace.reoptimization_count, 8)
        self.assertEqual(workspace.cut_count, 3)
        self.assertEqual(workspace.excluded_tap_count, 1)

    def test_factorized_master_installs_selector_feasibility_cuts(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        zero_first_device = make_master_feasibility_cut(
            (0.0, 1.0, 0.0, 0.0, 0.0, 0.0),
            0.0,
            tap=(0, 0),
        )
        workspace = FactorizedMasterWorkspace(study, -100.0)

        stateless = solve_factorized_master(
            study,
            (make_master_cut((0.0,) * layout.width, 4.0),),
            -100.0,
            feasibility_cuts=(zero_first_device,),
        )
        persistent = solve_factorized_master(
            study,
            (make_master_cut((0.0,) * layout.width, 4.0),),
            -100.0,
            feasibility_cuts=(zero_first_device,),
            workspace=workspace,
        )

        self.assertEqual(stateless.selected_tap_vector, persistent.selected_tap_vector)
        self.assertNotEqual(stateless.selected_tap_vector[0], 0)
        self.assertLessEqual(zero_first_device.value(stateless.y), 0.0)
        self.assertEqual(workspace.feasibility_cut_count, 1)

    def test_persistent_master_rejects_nonappend_mutation(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        workspace = FactorizedMasterWorkspace(study, -100.0)
        cuts = [make_master_cut((0.0,) * layout.width, 4.0)]
        workspace.solve(cuts)
        cuts[0] = make_master_cut((0.0,) * layout.width, 5.0)

        with self.assertRaisesRegex(ValueError, "append-only"):
            workspace.solve(cuts)

    def test_factorized_master_accepts_highs_scale_binary_roundoff(self):
        study = build_two_pst_case5_study()
        result = SimpleNamespace(
            success=True,
            fun=4.0,
            x=(-8e-7, 1.0 + 7e-7, 1e-7, 1.0 + 8e-7, -7e-7, -1e-7, 4.0),
        )

        with patch(
            "pst_decomp.matpower_luo_master.milp",
            side_effect=(result, result),
        ):
            solution = solve_factorized_master(
                study,
                (make_master_cut((0.0,) * 6, 4.0),),
                global_floor=-100.0,
            )

        self.assertEqual(solution.selected_tap_vector, (0, -1))
        self.assertEqual(solution.y, study.selector_layout.encode((0, -1)))

    def test_uncertified_scenario_cglp_never_enters_master(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        oracle = make_mock_zero_gap_oracle(objective)
        valid = make_mock_zero_gap_cglp(study.selector_layout.width, objective)
        variants = {
            "certificate_residual": replace(
                valid,
                max_certificate_residual=1e-4,
            ),
            "certificate_identity": replace(
                valid,
                certificates=(
                    replace(valid.certificates[0], node_id="wrong_leaf"),
                    valid.certificates[1],
                ),
            ),
            "nonfinite_multiplier": replace(
                valid,
                certificates=(
                    replace(
                        valid.certificates[0],
                        sigma_multipliers=(math.nan,),
                    ),
                    valid.certificates[1],
                ),
            ),
            "objective_mismatch": replace(
                valid,
                scenario_cut=replace(
                    valid.scenario_cut,
                    cglp_objective=objective + 1.0,
                ),
            ),
            "above_oracle_lower_bound": replace(
                valid,
                scenario_cut=replace(
                    valid.scenario_cut,
                    constant=objective + 1.0,
                ),
            ),
        }
        for name, cglp in variants.items():
            with self.subTest(name=name), patch.object(
                matpower_luo,
                "_solve_oracle",
                return_value=oracle,
            ), patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=cglp,
            ):
                result = solve_matpower_luo_decomposition(
                    study,
                    method="B3",
                    max_iterations=1,
                    max_wall_seconds=None,
                )

            self.assertEqual(result.status, "PARTIAL")
            self.assertEqual(result.termination_reason, "oracle_incomplete")
            self.assertEqual(result.cglp_cut_count, 0)

    def test_valid_lower_cut_enters_master_without_ac_incumbent(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        oracle = replace(
            make_mock_zero_gap_oracle(objective),
            upper_bound=math.inf,
            ac_status="TIME_LIMIT",
            ac_balance_residual=math.inf,
            ac_limit_violation=math.inf,
        )
        with (
            patch.object(matpower_luo, "_solve_oracle", return_value=oracle),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    objective,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.termination_reason, "iteration_limit")
        self.assertEqual(result.cglp_cut_count, 1)
        self.assertEqual(result.main_loop_cglp_cut_count, 1)
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertIsNone(result.best_tap_vector)
        self.assertTrue(math.isinf(result.upper_bound))
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_bnu_cglp_b3",
        )

    def test_selected_perspective_cut_advances_master_when_cglp_is_incomplete(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        anchor = tuple(float(value) for value in layout.encode((0,)))
        perspective = MatpowerPerspectiveRecourseCut(
            coefficients=(0.0, 100.0, 0.0),
            constant=19_899.0,
            anchor=anchor,
            primal_objective=20_000.0,
            dual_objective=20_000.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
        )
        oracle = replace(
            make_mock_zero_gap_oracle(20_000.0),
            upper_bound=math.inf,
            coverage_status="PARTIAL",
            raw_dual_row_count=0,
            ac_status="TIME_LIMIT",
            selected_perspective_cut=perspective,
            selected_perspective_cut_status="PASS",
        )
        with patch.object(matpower_luo, "_solve_oracle", return_value=oracle):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                initial_tap_vector=(0,),
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(result.termination_reason, "iteration_limit")
        self.assertEqual(result.cglp_cut_count, 0)
        self.assertEqual(result.selected_perspective_master_cut_count, 1)
        self.assertEqual(result.selected_perspective_oracle_cut_count, 1)
        self.assertIn(
            "luo_selected_perspective_dual_cut",
            tuple(cut.source for cut in result.cuts),
        )
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_selected_perspective_dual_cut",
        )

    def test_selected_perspective_cut_recovers_with_balanced_profile(self):
        study = build_case5_study()
        context = SimpleNamespace(study=study)
        failed = SimpleNamespace(
            solver_status="optimal",
            primal_objective=100.0,
            dual_objective_gap=1.0,
            numerical_profile="default",
            value=lambda _y: 99.0,
        )
        recovered = SimpleNamespace(
            solver_status="optimal",
            primal_objective=100.0,
            dual_objective_gap=1e-6,
            numerical_profile="balanced_equilibration",
            value=lambda _y: 99.0,
        )
        with patch.object(
            matpower_luo,
            "solve_matpower_perspective_recourse_cut",
            side_effect=(failed, recovered),
        ) as solve_cut:
            cut, status, _wall = matpower_luo._solve_selected_perspective_cut(
                context,
                (0,),
                (),
                remaining_wall_seconds=10.0,
            )

        self.assertIs(cut, recovered)
        self.assertEqual(status, "PASS")
        self.assertEqual(solve_cut.call_count, 2)
        self.assertEqual(
            solve_cut.call_args_list[0].kwargs["numerical_profile"],
            "default",
        )
        self.assertEqual(
            solve_cut.call_args_list[1].kwargs["numerical_profile"],
            "balanced_equilibration",
        )

    def test_selected_perspective_cut_lifts_cglp_complement_region(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        anchor = tuple(float(value) for value in layout.encode((0,)))
        perspective = MatpowerPerspectiveRecourseCut(
            coefficients=(0.0, 0.0, 0.0),
            constant=20.0,
            anchor=anchor,
            primal_objective=20.0,
            dual_objective=20.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
        )
        oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            leaf_nodes=(
                SimpleNamespace(
                    dual_objective_value=100.0,
                    dual_objective_gap=0.0,
                ),
            ),
            selected_perspective_cut=perspective,
            selected_perspective_cut_status="PASS",
        )

        cglp = matpower_luo._build_scenario_cglp_cut(
            oracle,
            layout,
            (0,),
            0.0,
        )

        self.assertTrue(
            cglp.scenario_cut.node_ids[-1].endswith(
                "_unvisited_tap_perspective"
            )
        )
        self.assertTrue(
            matpower_luo._scenario_cglp_supports_master(
                cglp,
                oracle,
                layout.encode((0,)),
            )
        )
        self.assertGreater(cglp.scenario_cut.value(layout.encode((-1,))), 19.99)
        self.assertGreater(cglp.scenario_cut.value(layout.encode((1,))), 19.99)
        self.assertGreater(cglp.scenario_cut.value(layout.encode((0,))), 99.99)

    def test_perspective_prepass_moves_master_before_full_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        anchor = tuple(float(value) for value in layout.encode((0,)))
        perspective = MatpowerPerspectiveRecourseCut(
            coefficients=(0.0, 100.0, 0.0),
            constant=0.0,
            anchor=anchor,
            primal_objective=100.0,
            dual_objective=100.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
        )
        prepass_oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            method="B5",
            upper_bound=math.inf,
            coverage_status="PARTIAL",
            raw_dual_row_count=0,
            ac_status="NOT_ATTEMPTED",
            selected_perspective_cut=perspective,
            selected_perspective_cut_status="PASS",
        )
        full_oracle = replace(
            make_mock_zero_gap_oracle(50.0),
            method="B5",
            tap_vector=(-1,),
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=SimpleNamespace(
                local_copy_count=0,
                anchor_count=0,
            ),
            pobbt=None,
        )
        selected_taps = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            selected_taps.append(tuple(tap_vector))
            return replace(full_oracle, tap_vector=tuple(tap_vector))

        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(
                matpower_luo,
                "_solve_perspective_only_oracle",
                return_value=prepass_oracle,
            ),
            patch.object(
                matpower_luo,
                "_solve_oracle",
                side_effect=solve_oracle,
            ),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    layout.width,
                    50.0,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B5",
                max_iterations=1,
                max_wall_seconds=None,
                require_branching_certificate=False,
                perspective_prepass_max_rounds=1,
            )

        self.assertEqual(result.perspective_prepass_tap_vectors, ((0,),))
        self.assertEqual(result.perspective_prepass_round_count, 1)
        self.assertEqual(result.perspective_prepass_master_cut_count, 1)
        self.assertEqual(result.perspective_prepass_oracle_cut_count, 1)
        self.assertEqual(selected_taps, [(-1,)])

    def test_declared_initial_tap_is_evaluated_before_master_selection(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        template = make_mock_zero_gap_oracle(objective)
        selected_taps = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            selected_taps.append(tuple(tap_vector))
            return replace(template, tap_vector=tuple(tap_vector))

        with (
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    objective,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                initial_tap_vector=(-1,),
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(selected_taps, [(-1,)])
        self.assertEqual(result.initial_tap_vector, (-1,))
        self.assertEqual(
            result.oracle_policy,
            "initial_tap_then_master_selected",
        )
        self.assertEqual(result.cglp_cut_count, 1)
        self.assertEqual(result.termination_reason, "gap_tolerance")

    def test_initial_ac_incumbent_preserves_upper_bound_without_skipping_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        template = replace(
            make_mock_zero_gap_oracle(110.0),
            lower_bound=90.0,
            upper_bound=110.0,
        )
        selected_taps = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            selected_taps.append(tuple(tap_vector))
            return replace(template, tap_vector=tuple(tap_vector))

        network = study.network
        incumbent = MatpowerACOPFResult(
            status="TIME_LIMIT_WITH_SOLUTION",
            tap_vector=(0,),
            objective=100.0,
            lower_bound=98.0,
            relative_gap=0.02,
            runtime_seconds=12.0,
            pg_mw=tuple(0.0 for _ in network.generators),
            qg_mvar=tuple(0.0 for _ in network.generators),
            vm=tuple(1.0 for _ in network.buses),
            va_deg=tuple(0.0 for _ in network.buses),
            branch_from_mva=tuple(0.0 for _ in network.branches),
            branch_to_mva=tuple(0.0 for _ in network.branches),
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
            solver_status_code=0,
        )
        with (
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    90.0,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                initial_tap_vector=(0,),
                initial_ac_incumbent=incumbent,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(selected_taps, [(0,)])
        self.assertEqual(result.evaluated_tap_vectors, ((0,),))
        self.assertEqual(result.best_tap_vector, (0,))
        self.assertEqual(result.upper_bound, 100.0)
        self.assertTrue(result.initial_ac_incumbent_used)
        self.assertEqual(result.initial_ac_incumbent_upper_bound, 100.0)

    def test_proven_ac_infeasibility_adds_no_good_and_continues(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        template = make_mock_zero_gap_oracle(objective)
        selected_taps = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            selected_taps.append(tuple(tap_vector))
            if len(selected_taps) == 1:
                return replace(
                    template,
                    tap_vector=tuple(tap_vector),
                    upper_bound=math.inf,
                    ac_status="INFEASIBLE",
                    ac_balance_residual=math.inf,
                    ac_limit_violation=math.inf,
                )
            return replace(template, tap_vector=tuple(tap_vector))

        with (
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                side_effect=solve_oracle,
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    objective,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=0.0,
                max_iterations=3,
                max_wall_seconds=None,
            )

        self.assertEqual(selected_taps[0], (0,))
        self.assertNotEqual(selected_taps[1], (0,))
        self.assertEqual(result.feasibility_no_good_cut_count, 1)
        self.assertEqual(result.master_iteration_count, 2)
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_ac_infeasibility_no_good",
        )
        self.assertEqual(result.cglp_cut_count, 1)
        self.assertEqual(result.status, "PASS")

    def test_root_feasibility_cut_replaces_no_good_when_certified(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        template = replace(make_mock_zero_gap_oracle(100.0), method="M")
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=SimpleNamespace(local_copy_count=0, anchor_count=0),
            pobbt=None,
        )
        selected_taps = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            tap = tuple(tap_vector)
            selected_taps.append(tap)
            if tap == (0,):
                return replace(
                    template,
                    tap_vector=tap,
                    upper_bound=math.inf,
                    ac_status="INFEASIBLE",
                    root_node=SimpleNamespace(solver_status="infeasible"),
                )
            return replace(template, tap_vector=tap)

        feasibility_cut = make_master_feasibility_cut(
            (0.0, 1.0, 0.0),
            0.0,
            tap=(0,),
            scenario="load_0_1",
        )
        attempt = matpower_luo.MatpowerRootFeasibilityCutAttempt(
            scenario_name="load_0_1",
            tap_vector=(0,),
            root_solver_status="infeasible",
            status="PASS",
            failure_reason=None,
            wall_seconds=0.01,
            numerical_profile="default",
            primal_slack=1.0,
            dual_objective=1.0,
            dual_objective_gap=0.0,
            dual_relative_gap=0.0,
            anchor_value=1.0,
            cut=feasibility_cut,
        )
        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "_solve_root_perspective_feasibility_cut",
                return_value=attempt,
            ) as solve_root_feasibility_cut,
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(layout.width, 100.0),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                use_root_perspective_feasibility_cuts=True,
                root_feasibility_cut_max_wall_seconds=17.0,
                require_branching_certificate=False,
                relative_gap_tolerance=0.0,
                max_iterations=3,
                max_wall_seconds=None,
            )

        self.assertEqual(selected_taps[0], (0,))
        self.assertNotEqual(selected_taps[1], (0,))
        self.assertEqual(result.root_feasibility_cut_count, 1)
        self.assertEqual(result.root_feasibility_cut_max_wall_seconds, 17.0)
        self.assertEqual(
            solve_root_feasibility_cut.call_args.kwargs["max_wall_seconds"],
            17.0,
        )
        self.assertEqual(result.feasibility_no_good_cut_count, 0)
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_root_perspective_feasibility_cut",
        )

    def test_root_feasibility_certificate_failure_falls_back_to_no_good(self):
        study = build_case5_study(taps=(-1, 0, 1))
        template = replace(make_mock_zero_gap_oracle(100.0), method="M")
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=SimpleNamespace(local_copy_count=0, anchor_count=0),
            pobbt=None,
        )

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            tap = tuple(tap_vector)
            return replace(
                template,
                tap_vector=tap,
                upper_bound=math.inf,
                ac_status="INFEASIBLE",
                root_node=SimpleNamespace(solver_status="infeasible"),
            )

        failed_attempt = matpower_luo.MatpowerRootFeasibilityCutAttempt(
            scenario_name="load_0_1",
            tap_vector=(0,),
            root_solver_status="infeasible",
            status="CERTIFICATE_FAILURE",
            failure_reason="anchor_not_excluded",
            wall_seconds=0.01,
        )
        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "_solve_root_perspective_feasibility_cut",
                return_value=failed_attempt,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                use_root_perspective_feasibility_cuts=True,
                require_branching_certificate=False,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(result.root_feasibility_cut_count, 0)
        self.assertEqual(result.root_feasibility_cut_certificate_failure_count, 1)
        self.assertEqual(result.root_feasibility_cut_fallback_no_good_count, 1)
        self.assertEqual(result.feasibility_no_good_cut_count, 1)
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_ac_infeasibility_no_good",
        )

    def test_root_conflict_cut_replaces_no_good_when_subset_is_certified(self):
        study = build_case5_study(taps=(-1, 0, 1))
        layout = study.selector_layout
        template = replace(make_mock_zero_gap_oracle(100.0), method="M")
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=SimpleNamespace(local_copy_count=0, anchor_count=0),
            pobbt=None,
        )
        selected_taps = []

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            tap = tuple(tap_vector)
            selected_taps.append(tap)
            if tap == (0,):
                return replace(
                    template,
                    tap_vector=tap,
                    upper_bound=math.inf,
                    ac_status="INFEASIBLE",
                    root_node=SimpleNamespace(solver_status="infeasible"),
                )
            return replace(template, tap_vector=tap)

        conflict_cut = replace(
            make_master_feasibility_cut(
                (1.0, 1.0, 0.0),
                0.0,
                tap=(0,),
                scenario="load_0_1",
            ),
            source="luo_hamming_one_root_conflict_cut",
            certificate_kind="enumerated_discrete_root_infeasibility",
            certified_completion_count=2,
            excluded_pure_selector_count=2,
            support_literal_count=2,
        )
        conflict_attempt = matpower_luo.MatpowerHammingOneRootConflictAttempt(
            status="PASS",
            failure_reason=None,
            scenario_name="load_0_1",
            anchor_tap_vector=(0,),
            dropped_device_index=0,
            fixed_device_indices=(),
            required_completion_count=3,
            attempted_completion_count=3,
            certified_infeasible_completion_count=2,
            wall_seconds=0.02,
            completion_certificates=(),
            cut=conflict_cut,
        )
        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "solve_matpower_hamming_one_root_conflict_cut",
                return_value=conflict_attempt,
            ) as solve_conflict,
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(layout.width, 100.0),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                use_root_conflict_cuts=True,
                root_conflict_completion_max_wall_seconds=4.0,
                root_conflict_total_max_wall_seconds=17.0,
                root_conflict_dropped_device_indices=(0,),
                root_conflict_min_certified_completions=2,
                require_branching_certificate=False,
                relative_gap_tolerance=0.0,
                max_iterations=3,
                max_wall_seconds=None,
            )

        self.assertEqual(selected_taps[0], (0,))
        self.assertEqual(result.root_conflict_cut_count, 1)
        self.assertEqual(result.root_conflict_cut_attempted_count, 1)
        self.assertEqual(result.root_conflict_excluded_pure_selector_count, 2)
        self.assertEqual(result.feasibility_no_good_cut_count, 0)
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_hamming_one_root_conflict_cut",
        )
        self.assertEqual(
            solve_conflict.call_args.kwargs["completion_wall_seconds"],
            4.0,
        )
        self.assertEqual(
            solve_conflict.call_args.kwargs[
                "minimum_certified_completion_count"
            ],
            2,
        )

    def test_root_conflict_failure_preserves_exact_no_good_fallback(self):
        study = build_case5_study(taps=(-1, 0, 1))
        template = replace(make_mock_zero_gap_oracle(100.0), method="M")
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=SimpleNamespace(local_copy_count=0, anchor_count=0),
            pobbt=None,
        )
        failed = matpower_luo.MatpowerHammingOneRootConflictAttempt(
            status="REJECTED",
            failure_reason="anchor_not_certified_infeasible",
            scenario_name="load_0_1",
            anchor_tap_vector=(0,),
            dropped_device_index=0,
            fixed_device_indices=(),
            required_completion_count=3,
            attempted_completion_count=3,
            certified_infeasible_completion_count=2,
            wall_seconds=0.02,
            completion_certificates=(),
            cut=None,
        )

        def solve_oracle(_context, tap_vector, *_args, **_kwargs):
            return replace(
                template,
                tap_vector=tuple(tap_vector),
                upper_bound=math.inf,
                ac_status="INFEASIBLE",
                root_node=SimpleNamespace(solver_status="infeasible"),
            )

        with (
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "_initial_master_cuts",
                return_value=(0.0, ()),
            ),
            patch.object(matpower_luo, "_solve_oracle", side_effect=solve_oracle),
            patch.object(
                matpower_luo,
                "solve_matpower_hamming_one_root_conflict_cut",
                return_value=failed,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                use_root_conflict_cuts=True,
                require_branching_certificate=False,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(result.root_conflict_cut_count, 0)
        self.assertEqual(result.root_conflict_cut_fallback_no_good_count, 1)
        self.assertEqual(result.feasibility_no_good_cut_count, 1)
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_ac_infeasibility_no_good",
        )

    def test_root_feasibility_certificate_audit_requires_anchor_exclusion(self):
        study = build_case5_study(taps=(-1, 0, 1))
        anchor = tuple(float(value) for value in study.selector_layout.encode((0,)))
        accepted = MatpowerPerspectiveFeasibilityCut(
            coefficients=(0.0, 1.0, 0.0),
            constant=0.0,
            anchor=anchor,
            primal_slack=1.0,
            dual_objective=1.0,
            dual_objective_gap=0.0,
            solver_status="optimal",
            softened_constraint_count=1,
        )
        rejected = replace(accepted, coefficients=(0.0, 0.0, 0.0))

        self.assertIsNone(
            matpower_luo._root_feasibility_cut_failure_reason(
                study,
                "infeasible",
                accepted,
                anchor,
            )
        )
        self.assertEqual(
            matpower_luo._root_feasibility_cut_failure_reason(
                study,
                "infeasible",
                rejected,
                anchor,
            ),
            "anchor_not_excluded",
        )

    def test_zero_nominal_scenario_is_inactive_when_tv_radius_is_zero(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        template = make_mock_zero_gap_oracle(objective)
        solved_multipliers = []

        def solve_oracle(context, tap_vector, *_args, **_kwargs):
            solved_multipliers.append(context.load_multiplier)
            if context.load_multiplier > 1.0:
                return replace(
                    template,
                    scenario_name=context.name,
                    load_multiplier=context.load_multiplier,
                    tap_vector=tuple(tap_vector),
                    upper_bound=math.inf,
                    ac_status="INFEASIBLE",
                    ac_balance_residual=math.inf,
                    ac_limit_violation=math.inf,
                )
            return replace(
                template,
                scenario_name=context.name,
                load_multiplier=context.load_multiplier,
                tap_vector=tuple(tap_vector),
            )

        with (
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                side_effect=solve_oracle,
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    objective,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                scenario_load_multipliers=(1.0, 1.1),
                nominal_probabilities=(1.0, 0.0),
                total_variation_radius=0.0,
                relative_gap_tolerance=0.0,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(solved_multipliers, [1.0])
        self.assertEqual(result.scenario_count, 1)
        self.assertEqual(result.feasibility_no_good_cut_count, 0)
        self.assertEqual(result.best_tap_vector, (0,))
        self.assertEqual(result.status, "PASS")

    def test_bus_profile_manifest_reaches_luo_recourse_context(self):
        study = build_case5_study(taps=(-1, 0, 1))
        factors = tuple(
            0.96 if index % 2 == 0 else 1.04
            for index in range(len(study.network.buses))
        )
        scenario_set = build_load_scenario_set_from_bus_factors(
            study,
            role="INTEGRATION",
            scenario_names=("spatial_profile",),
            bus_load_multiplier_rows=(factors,),
            nominal_probabilities=(1.0,),
            generator_name="unit_test_profile_v1",
        )
        objective = 100.0
        template = make_mock_zero_gap_oracle(objective)
        observed_contexts = []

        def solve_oracle(context, tap_vector, *_args, **_kwargs):
            observed_contexts.append(context)
            return replace(
                template,
                scenario_name=context.name,
                load_multiplier=context.load_multiplier,
                tap_vector=tuple(tap_vector),
            )

        def build_cglp(oracle, layout, *_args):
            return make_mock_zero_gap_cglp(
                layout.width,
                objective,
                scenario=oracle.scenario_name,
            )

        with (
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                side_effect=solve_oracle,
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                side_effect=build_cglp,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                load_scenario_set=scenario_set,
                relative_gap_tolerance=0.0,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(len(observed_contexts), 1)
        self.assertEqual(observed_contexts[0].name, "spatial_profile")
        self.assertEqual(observed_contexts[0].study, scenario_set.studies[0])
        self.assertEqual(result.scenario_definition_kind, "bus_profile")
        self.assertEqual(
            result.scenario_set_fingerprint,
            scenario_set.fingerprint,
        )
        self.assertEqual(result.status, "PASS")

    def test_positive_tv_radius_keeps_zero_nominal_scenario_in_support(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 100.0
        template = make_mock_zero_gap_oracle(objective)
        solved_multipliers = []

        def solve_oracle(context, tap_vector, *_args, **_kwargs):
            solved_multipliers.append(context.load_multiplier)
            return replace(
                template,
                scenario_name=context.name,
                load_multiplier=context.load_multiplier,
                tap_vector=tuple(tap_vector),
                upper_bound=(
                    math.inf if context.load_multiplier > 1.0 else objective
                ),
                ac_status=(
                    "INFEASIBLE" if context.load_multiplier > 1.0 else "OPTIMAL"
                ),
                ac_balance_residual=(
                    math.inf if context.load_multiplier > 1.0 else 0.0
                ),
                ac_limit_violation=(
                    math.inf if context.load_multiplier > 1.0 else 0.0
                ),
            )

        with patch(
            "pst_decomp.matpower_luo._solve_oracle",
            side_effect=solve_oracle,
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                scenario_load_multipliers=(1.0, 1.1),
                nominal_probabilities=(1.0, 0.0),
                total_variation_radius=0.2,
                relative_gap_tolerance=0.0,
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(solved_multipliers, [1.0, 1.1])
        self.assertEqual(result.scenario_count, 2)
        self.assertEqual(result.feasibility_no_good_cut_count, 1)
        self.assertEqual(
            result.iterations[0].generated_cut_source,
            "luo_ac_infeasibility_no_good",
        )

    def test_two_pst_b3_loop_never_materializes_cartesian_taps(self):
        study = build_two_pst_case5_study()
        layout = study.selector_layout
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("Luo active path materialized tap vectors"),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=1e-3,
                max_iterations=2,
            )

        self.assertEqual(result.selector_encoding, "factorized_per_pst_one_hot")
        self.assertEqual(result.selector_binary_count, 6)
        self.assertEqual(result.cartesian_tap_vector_count, 9)
        self.assertFalse(result.active_path_materialized_tap_vectors)
        self.assertFalse(result.active_path_uses_exhaustive_truth)
        self.assertTrue(all(len(cut.coefficients) == 6 for cut in result.cuts))
        self.assertTrue(
            all(
                sum(result.final_master.y[layout.block_slice(index)]) == 1
                for index in range(len(layout.block_sizes))
            )
        )
        self.assertTrue(
            all(
                study.validate_tap_vector(tap) == tap
                for tap in result.evaluated_tap_vectors
            )
        )
        self.assertIn(
            result.termination_reason,
            {
                "gap_tolerance",
                "iteration_limit",
                "wall_time_limit",
                "repeated_master_point_no_progress",
            },
        )

    def test_two_pst_b5_routes_factorized_perspective_and_pobbt_into_master(self):
        study = build_two_pst_case5_study()
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("factorized B5 path materialized tap vectors"),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B5",
                max_iterations=1,
                max_spatial_nodes=1,
                parametric_obbt_variable_names=("cij_5",),
            )

        self.assertEqual(result.selector_binary_count, 6)
        self.assertEqual(result.perspective_local_copy_count, 24)
        self.assertEqual(result.perspective_anchor_count, 7)
        self.assertEqual(result.perspective_master_cut_count, 7)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertTrue(result.oracles)
        self.assertTrue(
            all(oracle.parametric_obbt_cut_count > 0 for oracle in result.oracles)
        )
        self.assertTrue(all(len(cut.coefficients) == 6 for cut in result.cuts))

    def test_two_pst_m_routes_factorized_perspective_and_pobbt_without_certificate(self):
        study = build_two_pst_case5_study()
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("factorized M path materialized tap vectors"),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                max_iterations=1,
                max_spatial_nodes=1,
                parametric_obbt_variable_names=("cij_5",),
                require_branching_certificate=False,
            )

        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.termination_reason, "iteration_limit")
        self.assertEqual(result.selector_binary_count, 6)
        self.assertEqual(result.cartesian_tap_vector_count, 9)
        self.assertEqual(result.perspective_local_copy_count, 24)
        self.assertEqual(result.perspective_anchor_count, 7)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertTrue(result.oracles)
        self.assertTrue(
            all(oracle.parametric_obbt_cut_count > 0 for oracle in result.oracles)
        )
        self.assertTrue(all(len(cut.coefficients) == 6 for cut in result.cuts))
        self.assertEqual(result.branching_certificate_status, "NOT_APPLICABLE")

    def test_gap_termination_survives_clock_expiry_during_bookkeeping(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 1_000_000.0
        oracle = make_mock_zero_gap_oracle(objective)
        cglp = make_mock_zero_gap_cglp(study.selector_layout.width, objective)
        with (
            patch("pst_decomp.matpower_luo.time") as mocked_time,
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                return_value=oracle,
            ) as solve_oracle,
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=cglp,
            ),
        ):
            mocked_time.perf_counter.side_effect = (
                0.0, 0.5, 0.5, 0.5, 0.5, 1.1, 1.2, 1.2
            )
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=0.0,
                max_wall_seconds=1.0,
            )

        self.assertEqual(result.relative_gap, 0.0)
        self.assertGreaterEqual(result.wall_seconds, 1.0)
        self.assertEqual(result.termination_reason, "gap_tolerance")
        self.assertEqual(result.status, "PASS")
        self.assertAlmostEqual(
            solve_oracle.call_args.kwargs["max_wall_seconds"],
            0.5,
        )

    def test_expired_certificate_budget_preserves_gap_reason_but_is_partial(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 1_000_000.0
        oracle = make_mock_zero_gap_oracle(objective)
        cglp = make_mock_zero_gap_cglp(study.selector_layout.width, objective)
        with (
            patch("pst_decomp.matpower_luo.time") as mocked_time,
            patch("pst_decomp.matpower_luo._solve_oracle", return_value=oracle),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=cglp,
            ),
        ):
            mocked_time.perf_counter.side_effect = (
                0.0, 0.5, 0.5, 0.5, 0.5, 1.1, 1.2, 1.2
            )
            result = solve_matpower_luo_decomposition(
                study,
                method="B4",
                relative_gap_tolerance=0.0,
                max_wall_seconds=1.0,
            )

        self.assertEqual(result.relative_gap, 0.0)
        self.assertEqual(result.termination_reason, "gap_tolerance")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.branching_certificate_status, "PARTIAL")
        self.assertEqual(result.integrated_kocuk_luo_status, "PARTIAL")
        self.assertEqual(result.status, "PARTIAL")

    def test_certificate_reserve_caps_main_phase_and_reaches_certificate(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 1_000_000.0
        main_oracle = replace(
            make_mock_zero_gap_oracle(objective),
            method="B4",
            obbt_problem_count=1,
            cycle_cut_count=1,
            edge_minor_cut_count=1,
            angle_envelope_count=1,
        )
        certificate_oracle = replace(
            main_oracle,
            spatial_status="PASS",
            spatial_nodes=3,
            spatial_branch_count=1,
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )
        clock = [0.0]

        class RecordingExecutor:
            workers = 1
            backend = "sequential"
            ac_solver_threads_per_worker = 1

            def __init__(self):
                self.calls = []
                self.closed = False

            def solve_batch(self, *_args, **kwargs):
                self.calls.append(kwargs)
                is_certificate = kwargs.get("branching_certificate", False)
                clock[0] = 80.0 if is_certificate else 75.0
                return matpower_luo._ScenarioOracleBatch(
                    oracles=(
                        certificate_oracle if is_certificate else main_oracle,
                    ),
                    wall_seconds=5.0 if is_certificate else 75.0,
                    work_seconds=5.0 if is_certificate else 75.0,
                    effective_workers=1,
                    worker_failure_count=0,
                )

            def close(self):
                self.closed = True

        executor = RecordingExecutor()
        cglp = make_mock_zero_gap_cglp(
            study.selector_layout.width,
            objective,
        )
        with (
            patch(
                "pst_decomp.matpower_luo._ScenarioOracleExecutor",
                return_value=executor,
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_contexts",
                return_value=(context,),
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=cglp,
            ),
            patch(
                "pst_decomp.matpower_luo.time.perf_counter",
                side_effect=lambda: clock[0],
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B4",
                relative_gap_tolerance=0.0,
                max_wall_seconds=100.0,
                branching_certificate_wall_fraction=0.25,
                initial_tap_vector=(0,),
            )

        self.assertEqual(len(executor.calls), 2)
        self.assertAlmostEqual(executor.calls[0]["max_wall_seconds"], 75.0)
        self.assertFalse(executor.calls[0].get("branching_certificate", False))
        self.assertAlmostEqual(executor.calls[1]["max_wall_seconds"], 25.0)
        self.assertTrue(executor.calls[1]["branching_certificate"])
        self.assertTrue(executor.closed)
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.branching_certificate_solved_nodes, 3)
        self.assertAlmostEqual(result.branching_certificate_wall_fraction, 0.25)
        self.assertAlmostEqual(result.wall_seconds, 80.0)

    def test_final_master_ac_recovery_updates_incumbent_before_certificate(self):
        study = build_case5_study(taps=(-1, 0, 1))
        first_oracle = replace(
            make_mock_zero_gap_oracle(100.0),
            method="B4",
            tap_vector=(0,),
        )
        terminal_oracle = replace(
            first_oracle,
            tap_vector=(1,),
            lower_bound=99.9,
            upper_bound=math.inf,
            ac_status="WALL_TIME_LIMIT_NO_SOLUTION",
            ac_balance_residual=math.inf,
            ac_limit_violation=math.inf,
        )
        certificate_oracle = replace(
            terminal_oracle,
            upper_bound=99.95,
            ac_status="OPTIMAL",
            ac_balance_residual=0.0,
            ac_limit_violation=0.0,
            spatial_status="PASS",
            spatial_nodes=3,
            spatial_branch_count=1,
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )

        def master(tap, lower_bound, active_cut_count):
            return MatpowerMasterSolution(
                status="optimal",
                selected_tap_vector=tap,
                y=study.selector_layout.encode(tap),
                eta=lower_bound,
                lower_bound=lower_bound,
                active_cut_count=active_cut_count,
                max_cut_violation=0.0,
            )

        masters = (
            master((0,), 0.0, 0),
            master((1,), 50.0, 1),
            master((1,), 99.9, 2),
            master((1,), 99.9, 3),
        )
        recovered_ac = SimpleNamespace(
            status="OPTIMAL",
            objective=99.95,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
            pg_mw=(1.0,),
            qg_mvar=(0.0,),
            vm=(1.0,),
            va_deg=(0.0,),
        )
        clock = [0.0]

        class RecordingExecutor:
            workers = 1
            backend = "sequential"
            ac_solver_threads_per_worker = 1

            def __init__(self):
                self.main_calls = 0
                self.certificate_taps = []
                self.recovery_taps = []
                self.recovery_wall_seconds = []
                self.closed = False

            def solve_batch(self, _contexts, tap, *_args, **kwargs):
                if kwargs.get("branching_certificate", False):
                    self.certificate_taps.append(tap)
                    clock[0] = 60.0
                    oracle = certificate_oracle
                    wall = 5.0
                else:
                    oracle = (first_oracle, terminal_oracle)[self.main_calls]
                    self.main_calls += 1
                    clock[0] = (10.0, 50.0)[self.main_calls - 1]
                    wall = (10.0, 40.0)[self.main_calls - 1]
                return matpower_luo._ScenarioOracleBatch(
                    oracles=(oracle,),
                    wall_seconds=wall,
                    work_seconds=wall,
                    effective_workers=1,
                    worker_failure_count=0,
                )

            def solve_ac_recovery_batch(
                self,
                _contexts,
                tap,
                _ac_limit,
                *,
                max_wall_seconds,
                warm_starts,
                improve_upper_bounds,
            ):
                self.recovery_taps.append(tap)
                self.recovery_wall_seconds.append(max_wall_seconds)
                self.assert_warm_starts = tuple(warm_starts)
                self.assert_improve_upper_bounds = tuple(improve_upper_bounds)
                clock[0] = 55.0
                return matpower_luo._ScenarioACRecoveryBatch(
                    results=(
                        matpower_luo._ScenarioACRecoveryResult(
                            scenario_name="load_0_1",
                            ac_result=recovered_ac,
                            wall_seconds=5.0,
                        ),
                    ),
                    wall_seconds=5.0,
                    work_seconds=5.0,
                    effective_workers=1,
                )

            def close(self):
                self.closed = True

        executor = RecordingExecutor()

        def scenario_cglp(oracle, _layout, _tap, _floor):
            return make_mock_zero_gap_cglp(
                study.selector_layout.width,
                oracle.lower_bound,
                scenario=oracle.scenario_name,
            )

        with (
            patch.object(
                matpower_luo,
                "_ScenarioOracleExecutor",
                return_value=executor,
            ),
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=(context,),
            ),
            patch.object(
                matpower_luo,
                "solve_factorized_master",
                side_effect=masters,
            ),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                side_effect=scenario_cglp,
            ),
            patch.object(matpower_luo, "_strict_luo_status", return_value="PASS"),
            patch.object(matpower_luo, "_integrated_status", return_value="PASS"),
            patch.object(
                matpower_luo.time,
                "perf_counter",
                side_effect=lambda: clock[0],
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B4",
                relative_gap_tolerance=0.01,
                max_wall_seconds=100.0,
                branching_certificate_wall_fraction=0.5,
                initial_tap_vector=(0,),
            )

        self.assertEqual(executor.main_calls, 2)
        self.assertEqual(executor.recovery_taps, [(1,)])
        self.assertEqual(executor.certificate_taps, [(1,)])
        self.assertEqual(executor.assert_improve_upper_bounds, (False,))
        self.assertAlmostEqual(executor.recovery_wall_seconds[0], 12.5)
        self.assertTrue(executor.closed)
        self.assertEqual(result.best_tap_vector, (1,))
        self.assertAlmostEqual(result.upper_bound, 99.95)
        self.assertEqual(result.final_master_ac_recovery_status, "PASS")
        self.assertEqual(
            result.final_master_ac_recovery_reason,
            "MISSING_UPPER_BOUND",
        )
        self.assertEqual(result.final_master_ac_recovery_tap_vector, (1,))
        self.assertEqual(
            result.final_master_ac_recovery_requested_scenario_indices,
            (0,),
        )
        self.assertEqual(
            result.final_master_ac_recovery_improved_scenario_indices,
            (0,),
        )
        self.assertEqual(
            result.final_master_ac_recovery_scenario_upper_bounds,
            (99.95,),
        )
        recovered_main_oracle = next(
            oracle
            for oracle in result.oracles
            if oracle.tap_vector == (1,) and oracle.spatial_nodes == 1
        )
        self.assertAlmostEqual(recovered_main_oracle.lower_bound, 99.9)
        self.assertAlmostEqual(recovered_main_oracle.upper_bound, 99.95)
        self.assertEqual(recovered_main_oracle.ac_status, "OPTIMAL")
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertEqual(result.status, "PASS")

    def test_finite_bad_terminal_ac_upper_is_improved_before_certificate(self):
        study = build_case5_study(taps=(-1, 0, 1))
        initial_oracles = tuple(
            replace(
                make_mock_zero_gap_oracle(100.0),
                method="B4",
                scenario_name=f"load_{index}_1",
                load_multiplier=multiplier,
                tap_vector=(0,),
            )
            for index, multiplier in enumerate((1.0, 1.1))
        )
        terminal_oracles = (
            replace(
                initial_oracles[0],
                tap_vector=(1,),
                lower_bound=99.991,
                upper_bound=99.992,
            ),
            replace(
                initial_oracles[1],
                tap_vector=(1,),
                lower_bound=99.991,
                upper_bound=110.0,
            ),
        )
        certificate_oracles = tuple(
            replace(
                oracle,
                upper_bound=99.992 + 0.001 * index,
                ac_status="OPTIMAL",
                ac_balance_residual=0.0,
                ac_limit_violation=0.0,
                spatial_status="PASS",
                spatial_nodes=3,
                spatial_branch_count=1,
            )
            for index, oracle in enumerate(terminal_oracles)
        )
        contexts = tuple(
            SimpleNamespace(
                name=f"load_{index}_1",
                load_multiplier=multiplier,
                study=study,
                floor=0.0,
                perspective=None,
                pobbt=None,
            )
            for index, multiplier in enumerate((1.0, 1.1))
        )

        def master(tap, lower_bound, active_cut_count):
            return MatpowerMasterSolution(
                status="optimal",
                selected_tap_vector=tap,
                y=study.selector_layout.encode(tap),
                eta=lower_bound,
                lower_bound=lower_bound,
                active_cut_count=active_cut_count,
                max_cut_violation=0.0,
            )

        masters = (
            master((0,), 0.0, 0),
            master((1,), 50.0, 1),
            master((1,), 99.991, 2),
            master((1,), 99.991, 3),
        )
        recovered_ac = SimpleNamespace(
            status="TIME_LIMIT_WITH_SOLUTION",
            objective=99.993,
            max_power_balance_residual_mva=0.0,
            max_limit_violation=0.0,
            pg_mw=(1.0,),
            qg_mvar=(0.0,),
            vm=(1.0,),
            va_deg=(0.0,),
        )
        clock = [0.0]

        class RecordingExecutor:
            workers = 2
            backend = "sequential"
            ac_solver_threads_per_worker = 1

            def __init__(self):
                self.main_calls = 0
                self.certificate_taps = []
                self.certificate_ac_ceilings = []
                self.certificate_ac_warm_starts = []
                self.recovery_context_names = []
                self.recovery_improve_flags = []
                self.closed = False

            def solve_batch(self, _contexts, tap, *_args, **kwargs):
                if kwargs.get("branching_certificate", False):
                    self.certificate_taps.append(tap)
                    self.certificate_ac_ceilings.append(
                        tuple(
                            kwargs[
                                "branching_certificate_ac_objective_ceilings"
                            ]
                        )
                    )
                    self.certificate_ac_warm_starts.append(
                        tuple(
                            kwargs[
                                "branching_certificate_ac_warm_starts"
                            ]
                        )
                    )
                    clock[0] = 60.0
                    batch_oracles = certificate_oracles
                    wall = 5.0
                else:
                    batch_oracles = (initial_oracles, terminal_oracles)[
                        self.main_calls
                    ]
                    self.main_calls += 1
                    clock[0] = (10.0, 50.0)[self.main_calls - 1]
                    wall = (10.0, 40.0)[self.main_calls - 1]
                return matpower_luo._ScenarioOracleBatch(
                    oracles=batch_oracles,
                    wall_seconds=wall,
                    work_seconds=2.0 * wall,
                    effective_workers=2,
                    worker_failure_count=0,
                )

            def solve_ac_recovery_batch(
                self,
                recovery_contexts,
                _tap,
                _ac_limit,
                *,
                max_wall_seconds,
                warm_starts,
                improve_upper_bounds,
            ):
                self.recovery_context_names.append(
                    tuple(context.name for context in recovery_contexts)
                )
                self.recovery_improve_flags.append(
                    tuple(improve_upper_bounds)
                )
                self.assert_recovery_wall_seconds = max_wall_seconds
                self.assert_warm_starts = tuple(warm_starts)
                clock[0] = 55.0
                return matpower_luo._ScenarioACRecoveryBatch(
                    results=(
                        matpower_luo._ScenarioACRecoveryResult(
                            scenario_name="load_1_1",
                            ac_result=recovered_ac,
                            wall_seconds=5.0,
                        ),
                    ),
                    wall_seconds=5.0,
                    work_seconds=5.0,
                    effective_workers=1,
                )

            def close(self):
                self.closed = True

        executor = RecordingExecutor()

        def scenario_cglp(oracle, _layout, _tap, _floor):
            return make_mock_zero_gap_cglp(
                study.selector_layout.width,
                oracle.lower_bound,
                scenario=oracle.scenario_name,
            )

        with (
            patch.object(
                matpower_luo,
                "_ScenarioOracleExecutor",
                return_value=executor,
            ),
            patch.object(
                matpower_luo,
                "_build_scenario_contexts",
                return_value=contexts,
            ),
            patch.object(
                matpower_luo,
                "solve_factorized_master",
                side_effect=masters,
            ),
            patch.object(
                matpower_luo,
                "_build_scenario_cglp_cut",
                side_effect=scenario_cglp,
            ),
            patch.object(matpower_luo, "_strict_luo_status", return_value="PASS"),
            patch.object(matpower_luo, "_integrated_status", return_value="PASS"),
            patch.object(
                matpower_luo.time,
                "perf_counter",
                side_effect=lambda: clock[0],
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B4",
                scenario_load_multipliers=(1.0, 1.1),
                relative_gap_tolerance=1e-4,
                max_wall_seconds=100.0,
                branching_certificate_wall_fraction=0.5,
                initial_tap_vector=(0,),
            )

        self.assertEqual(executor.main_calls, 2)
        self.assertEqual(executor.recovery_context_names, [("load_1_1",)])
        self.assertEqual(executor.recovery_improve_flags, [(True,)])
        self.assertEqual(executor.certificate_taps, [(1,)])
        self.assertEqual(len(executor.certificate_ac_ceilings), 1)
        self.assertIsNone(executor.certificate_ac_ceilings[0][0])
        quality_ceiling = executor.certificate_ac_ceilings[0][1]
        self.assertGreater(quality_ceiling, 99.993)
        self.assertLessEqual(quality_ceiling - 99.993, 1.01e-6)
        self.assertEqual(len(executor.certificate_ac_warm_starts), 1)
        self.assertIsNone(executor.certificate_ac_warm_starts[0][0])
        self.assertIsInstance(
            executor.certificate_ac_warm_starts[0][1],
            matpower_luo.MatpowerACOPFWarmStart,
        )
        self.assertAlmostEqual(executor.assert_recovery_wall_seconds, 12.5)
        self.assertTrue(executor.closed)
        self.assertEqual(result.best_tap_vector, (1,))
        self.assertAlmostEqual(result.upper_bound, 99.9925)
        self.assertEqual(result.final_master_ac_recovery_status, "PASS")
        self.assertEqual(
            result.final_master_ac_recovery_reason,
            "LOW_QUALITY_FINITE_UPPER_BOUND",
        )
        self.assertEqual(
            result.final_master_ac_recovery_requested_scenario_indices,
            (1,),
        )
        self.assertEqual(
            result.final_master_ac_recovery_improved_scenario_indices,
            (1,),
        )
        self.assertEqual(
            result.final_master_ac_recovery_scenario_upper_bounds,
            (99.992, 99.993),
        )
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertEqual(
            result.branching_certificate_ac_objective_ceiling_count,
            1,
        )
        self.assertEqual(result.branching_certificate_ac_warm_start_count, 1)
        self.assertEqual(result.cut_backing_missing_dual_leaf_count, 0)
        self.assertEqual(result.status, "PASS")

    def test_final_certificate_closes_iteration_limited_run_to_pass(self):
        study = build_case5_study(taps=(-1, 0, 1))
        upper_objective = 1_000_000.0
        lower_objective = 500_000.0
        main_oracle = replace(
            make_mock_zero_gap_oracle(upper_objective),
            method="B4",
            lower_bound=lower_objective,
            obbt_problem_count=1,
            cycle_cut_count=1,
            edge_minor_cut_count=1,
            angle_envelope_count=1,
        )
        certificate_oracle = replace(
            main_oracle,
            lower_bound=upper_objective,
            spatial_status="PASS",
            spatial_nodes=3,
            spatial_branch_count=1,
        )
        with (
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                return_value=main_oracle,
            ),
            patch(
                "pst_decomp.matpower_luo._solve_branching_certificate_oracle",
                return_value=certificate_oracle,
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                side_effect=(
                    make_mock_zero_gap_cglp(
                        study.selector_layout.width,
                        lower_objective,
                    ),
                    make_mock_zero_gap_cglp(
                        study.selector_layout.width,
                        upper_objective,
                    ),
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B4",
                max_iterations=1,
                max_wall_seconds=None,
            )

        self.assertEqual(result.termination_reason, "iteration_limit")
        self.assertEqual(result.relative_gap, 0.0)
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.status, "PASS")

    def test_wall_limit_before_any_gap_is_partial(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(taps=(-1, 0, 1)),
            method="B3",
            max_wall_seconds=1e-12,
        )

        self.assertEqual(result.termination_reason, "wall_time_limit")
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(result.master_iteration_count, 0)
        self.assertFalse(result.oracles)
        self.assertTrue(math.isinf(result.relative_gap))

    def test_initial_infeasible_master_stops_before_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        infeasible = MatpowerMasterSolution(
            status="infeasible",
            selected_tap_vector=(0,),
            y=study.selector_layout.encode((0,)),
            eta=math.inf,
            lower_bound=math.inf,
            active_cut_count=0,
            max_cut_violation=math.inf,
        )
        with (
            patch(
                "pst_decomp.matpower_luo.solve_factorized_master",
                return_value=infeasible,
            ),
            patch("pst_decomp.matpower_luo._solve_oracle") as oracle_solver,
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                max_wall_seconds=None,
            )

        oracle_solver.assert_not_called()
        self.assertEqual(result.termination_reason, "master_infeasible")
        self.assertEqual(result.status, "PARTIAL")
        self.assertFalse(result.oracles)
        self.assertFalse(result.evaluated_tap_vectors)
        self.assertEqual(result.final_worst_case_probabilities, ())
        self.assertTrue(math.isinf(result.absolute_gap))

    def test_final_infeasible_master_invalidates_closed_gap(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 1_000_000.0
        initial = MatpowerMasterSolution(
            status="optimal",
            selected_tap_vector=(0,),
            y=study.selector_layout.encode((0,)),
            eta=0.0,
            lower_bound=0.0,
            active_cut_count=0,
            max_cut_violation=0.0,
        )
        updated = replace(initial, eta=objective, lower_bound=objective)
        infeasible = replace(
            initial,
            status="infeasible",
            eta=math.inf,
            lower_bound=math.inf,
            max_cut_violation=math.inf,
        )
        with (
            patch(
                "pst_decomp.matpower_luo.solve_factorized_master",
                side_effect=(initial, updated, infeasible),
            ),
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                return_value=make_mock_zero_gap_oracle(objective),
            ),
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    objective,
                ),
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                max_wall_seconds=None,
            )

        self.assertEqual(result.final_master.status, "infeasible")
        self.assertEqual(result.termination_reason, "master_infeasible")
        self.assertEqual(result.status, "PARTIAL")
        self.assertTrue(math.isinf(result.absolute_gap))
        self.assertTrue(math.isinf(result.relative_gap))
        self.assertEqual(len(result.oracles), 1)
        self.assertEqual(len(result.evaluated_tap_vectors), 1)

    def test_updated_infeasible_master_stops_before_certificate_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        objective = 1_000_000.0
        initial = MatpowerMasterSolution(
            status="optimal",
            selected_tap_vector=(0,),
            y=study.selector_layout.encode((0,)),
            eta=0.0,
            lower_bound=0.0,
            active_cut_count=0,
            max_cut_violation=0.0,
        )
        infeasible = replace(
            initial,
            status="infeasible",
            eta=math.inf,
            lower_bound=math.inf,
            max_cut_violation=math.inf,
        )
        with (
            patch(
                "pst_decomp.matpower_luo.solve_factorized_master",
                side_effect=(initial, infeasible, infeasible),
            ),
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                return_value=make_mock_zero_gap_oracle(objective),
            ) as oracle_solver,
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                return_value=make_mock_zero_gap_cglp(
                    study.selector_layout.width,
                    objective,
                ),
            ),
            patch(
                "pst_decomp.matpower_luo._solve_branching_certificate_oracle"
            ) as certificate_solver,
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="B4",
                max_wall_seconds=None,
            )

        self.assertEqual(oracle_solver.call_count, 1)
        certificate_solver.assert_not_called()
        self.assertEqual(result.termination_reason, "master_infeasible")
        self.assertEqual(result.status, "PARTIAL")
        self.assertEqual(len(result.oracles), 1)
        self.assertEqual(len(result.evaluated_tap_vectors), 1)

    def test_default_wall_budget_is_named_and_none_remains_exact_opt_in(self):
        parameter = inspect.signature(
            solve_matpower_luo_decomposition
        ).parameters["max_wall_seconds"]

        self.assertEqual(matpower_luo.DEFAULT_MAX_WALL_SECONDS, 1800.0)
        self.assertEqual(parameter.default, matpower_luo.DEFAULT_MAX_WALL_SECONDS)
        self.assertIsNone(matpower_luo._normalise_wall_limit(None))

    def test_iteration_and_wall_limits_require_positive_finite_values(self):
        study = build_case5_study()
        for invalid in (0, -1, 1.5, True):
            with self.subTest(max_iterations=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(study, max_iterations=invalid)
        for invalid in (0.0, -1.0, math.inf, math.nan, True):
            with self.subTest(max_wall_seconds=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(study, max_wall_seconds=invalid)
        for invalid in (None, 0.0, -1.0, math.inf, math.nan, True):
            with self.subTest(root_feasibility_cut_max_wall_seconds=invalid):
                with self.assertRaisesRegex(
                    ValueError,
                    "root feasibility cut wall limit",
                ):
                    solve_matpower_luo_decomposition(
                        study,
                        root_feasibility_cut_max_wall_seconds=invalid,
                    )
        for invalid in (-1.0, math.inf, math.nan, True):
            with self.subTest(total_variation_radius=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(
                        study,
                        total_variation_radius=invalid,
                    )
        for invalid in (0.0, -1.0, 1.01, math.inf, math.nan, True):
            with self.subTest(spatial_continuation_wall_fraction=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(
                        study,
                        spatial_continuation_wall_fraction=invalid,
                    )
        for invalid in (-0.01, 1.0, 1.01, math.inf, math.nan, True, None):
            with self.subTest(branching_certificate_wall_fraction=invalid):
                with self.assertRaises(ValueError):
                    solve_matpower_luo_decomposition(
                        study,
                        branching_certificate_wall_fraction=invalid,
                    )
        with self.assertRaises(ValueError):
            solve_matpower_luo_decomposition(
                study,
                scenario_load_multipliers=(0.9, 1.1),
                nominal_probabilities=(math.nan, math.nan),
            )

    def test_repeated_master_point_without_lb_progress_stalls_before_second_oracle(self):
        study = build_case5_study(taps=(-1, 0, 1))
        fixed_master = MatpowerMasterSolution(
            status="optimal",
            selected_tap_vector=(0,),
            y=study.selector_layout.encode((0,)),
            eta=0.0,
            lower_bound=0.0,
            active_cut_count=0,
            max_cut_violation=0.0,
        )
        with patch(
            "pst_decomp.matpower_luo.solve_factorized_master",
            return_value=fixed_master,
        ) as master_solver:
            result = solve_matpower_luo_decomposition(
                study,
                method="B3",
                relative_gap_tolerance=0.0,
            )

        self.assertEqual(result.termination_reason, "repeated_master_point_no_progress")
        self.assertEqual(result.repeated_master_point_count, 1)
        self.assertEqual(result.master_iteration_count, 1)
        self.assertEqual(len(result.oracles), 1)
        self.assertEqual(result.status, "PARTIAL")
        self.assertGreaterEqual(master_solver.call_count, 2)

    def test_b3_master_plain_socp_recourse_and_tv_aggregation_form_closed_loop(self):
        study = build_case5_study()
        scenario_multipliers = (0.98, 1.02)
        result = solve_matpower_luo_decomposition(
            study,
            method="B3",
            scenario_load_multipliers=scenario_multipliers,
            nominal_probabilities=(0.5, 0.5),
            total_variation_radius=0.2,
            relative_gap_tolerance=1e-3,
            max_iterations=6,
        )
        truth = min(
            (
                max(
                    solve_fixed_tap_acopf(
                        scaled_study(study, multiplier),
                        tap,
                        time_limit_seconds=60.0,
                    ).objective
                    for multiplier in scenario_multipliers
                ),
                tap,
            )
            for tap in study.tap_vectors()
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.best_tap_vector, truth[1])
        self.assertEqual(result.oracle_policy, "master_selected_tap_only")
        self.assertFalse(result.active_path_uses_exhaustive_truth)
        self.assertGreater(result.master_iteration_count, 0)
        self.assertEqual(result.master_model_build_count, 1)
        self.assertGreaterEqual(
            result.master_logical_solve_count,
            result.master_iteration_count + 1,
        )
        self.assertEqual(
            result.master_reoptimization_count,
            2 * result.master_logical_solve_count,
        )
        self.assertGreater(result.cglp_cut_count, 0)
        self.assertGreater(result.raw_dual_row_count, 0)
        self.assertEqual(result.missing_dual_row_count, 0)
        self.assertGreater(result.frontier_leaf_count, 0)
        self.assertEqual(
            result.frontier_leaf_count,
            result.dual_backed_leaf_count
            + result.certified_infeasible_leaf_count
            + result.missing_dual_leaf_count,
        )
        self.assertEqual(result.missing_dual_leaf_count, 0)
        self.assertLessEqual(result.max_cglp_certificate_residual, 1e-7)
        self.assertEqual(result.scenario_count, 2)
        self.assertAlmostEqual(sum(result.final_worst_case_probabilities), 1.0)
        self.assertTrue(all(oracle.spatial_nodes == 1 for oracle in result.oracles))

    def test_b4_integrates_kocuk_spatial_branch_and_cut_without_pobbt(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="B4",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=31,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.best_tap_vector, (-2,))
        self.assertEqual(result.parametric_obbt_cut_count, 0)
        self.assertGreater(result.spatial_node_count, 0)
        self.assertGreater(result.cycle_cut_count, 0)
        self.assertGreater(result.obbt_problem_count, 0)
        self.assertTrue(all(oracle.coverage_status == "PASS" for oracle in result.oracles))
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertGreaterEqual(result.branching_certificate_solved_nodes, 3)
        self.assertTrue(
            any(
                oracle.spatial_status == "PASS" and oracle.spatial_nodes >= 3
                for oracle in result.oracles
            )
        )

    def test_full_method_routes_perspective_pobbt_rows_through_kocuk_and_master(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="M",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=31,
            perspective_core_weight=0.9,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.strict_luo_status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertEqual(result.best_tap_vector, (-2,))
        self.assertGreater(result.perspective_master_cut_count, 0)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertTrue(
            all(
                oracle.parametric_obbt_cut_count > 0
                for oracle in result.oracles
            )
        )
        self.assertEqual(result.branching_certificate_status, "PASS")
        self.assertGreaterEqual(result.branching_certificate_solved_nodes, 3)
        self.assertLessEqual(result.relative_gap, 1e-6)

    def test_b5_keeps_pobbt_but_forbids_spatial_children(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="B5",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=7,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.integrated_kocuk_luo_status, "PASS")
        self.assertGreater(result.perspective_master_cut_count, 0)
        self.assertGreater(result.parametric_obbt_cut_count, 0)
        self.assertEqual(result.branching_certificate_status, "NOT_APPLICABLE")
        self.assertEqual(result.branching_oracle_count, 0)
        self.assertGreater(result.root_only_oracle_count, 0)
        self.assertTrue(all(oracle.spatial_nodes == 1 for oracle in result.oracles))
        self.assertTrue(all(oracle.spatial_branch_count == 0 for oracle in result.oracles))

    def test_m_main_loop_is_not_overridden_to_root_only_on_first_visit(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(),
            method="M",
            relative_gap_tolerance=1e-6,
            max_iterations=5,
            max_spatial_nodes=7,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
            require_branching_certificate=False,
        )

        self.assertEqual(result.branching_certificate_status, "NOT_APPLICABLE")
        self.assertEqual(result.certificate_spatial_nodes, 0)
        self.assertEqual(result.certificate_cglp_cut_count, 0)
        self.assertGreaterEqual(
            result.main_loop_spatial_nodes,
            result.master_iteration_count,
        )
        self.assertEqual(
            result.root_only_oracle_count + result.branching_oracle_count,
            len(result.oracles),
        )
        self.assertGreater(result.branching_oracle_count, 0)
        self.assertGreater(result.root_first_cglp_cut_count, 0)
        self.assertGreater(result.spatial_refinement_cglp_cut_count, 0)
        self.assertEqual(
            result.root_snapshot_oracle_count,
            len(result.oracles),
        )

    def test_spawn_context_preparation_round_trip_preserves_order(self):
        executor = matpower_luo._ScenarioOracleExecutor(
            workers=2,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
        )
        try:
            contexts = matpower_luo._build_scenario_contexts(
                build_case5_study(),
                "B4",
                (0.9, 1.1),
                0.9,
                None,
                deadline=None,
                perspective_obbt_wall_fraction=0.25,
                scenario_executor=executor,
            )
            recovery = executor.solve_ac_recovery_batch(
                contexts,
                (0,),
                10.0,
                max_wall_seconds=20.0,
                warm_starts=(None, None),
            )
        finally:
            executor.close()

        self.assertEqual(
            tuple(context.name for context in contexts),
            ("load_0_0.9", "load_1_1.1"),
        )
        self.assertEqual(
            tuple(context.load_multiplier for context in contexts),
            (0.9, 1.1),
        )
        self.assertEqual(
            tuple(result.scenario_name for result in recovery.results),
            ("load_0_0.9", "load_1_1.1"),
        )
        self.assertTrue(
            all(
                result.ac_result.tap_vector == (0,)
                for result in recovery.results
            )
        )

    def test_single_scenario_recycled_worker_solves_real_m_oracle(self):
        result = solve_matpower_luo_decomposition(
            build_case5_study(taps=(-1, 0, 1)),
            method="M",
            relative_gap_tolerance=0.05,
            max_iterations=2,
            max_wall_seconds=120.0,
            max_spatial_nodes=3,
            scenario_parallel_workers=1,
            scenario_parallel_backend="auto",
            scenario_worker_max_tasks_per_child=1,
            ac_solver_threads_per_worker=1,
            parametric_obbt_variable_names=("cij_5", "sij_5"),
            perspective_obbt_wall_fraction=0.1,
            require_branching_certificate=False,
        )

        self.assertEqual(result.scenario_parallel_backend, "spawn_process")
        self.assertEqual(result.scenario_parallel_workers_effective, 1)
        self.assertEqual(result.scenario_parallel_worker_failure_count, 0)
        self.assertGreater(len(result.oracles), 0)
        self.assertTrue(math.isfinite(result.lower_bound))
        self.assertTrue(math.isfinite(result.upper_bound))

    def test_recycled_worker_survives_parent_cvxpy_id_above_cpp_range(self):
        from cvxpy.lin_ops import lin_utils

        executor = matpower_luo._ScenarioOracleExecutor(
            workers=1,
            backend="spawn_process",
            ac_solver_threads_per_worker=1,
            max_tasks_per_child=1,
        )
        contexts = matpower_luo._build_scenario_contexts(
            build_case5_study(taps=(-1, 0, 1)),
            "B4",
            (1.0,),
            0.9,
            None,
            deadline=None,
            perspective_obbt_wall_fraction=0.1,
            scenario_executor=executor,
        )
        executor.close()
        original_counter = lin_utils.ID_COUNTER.count
        try:
            lin_utils.ID_COUNTER.count = 2**31 + 1
            batch = executor.solve_batch(
                contexts,
                (0,),
                "B4",
                3,
                30.0,
                max_wall_seconds=60.0,
            )
        finally:
            lin_utils.ID_COUNTER.count = original_counter
            executor.close()

        self.assertEqual(len(batch.oracles), 1)
        self.assertIsNone(batch.oracles[0].worker_error)
        self.assertGreaterEqual(batch.oracles[0].spatial_nodes, 1)

    def test_m_keeps_b5_equivalent_root_cut_before_spatial_refinement_cut(self):
        study = build_case5_study(taps=(-1, 0, 1))

        def dual_node(lower_bound):
            return SimpleNamespace(
                lower_bound=lower_bound,
                solver_status="optimal",
                dual_available=True,
                constraint_inventory_count=1,
                missing_dual_constraint_count=0,
                dual_objective_value=lower_bound,
                dual_objective_gap=0.0,
                edge_minor_cut_count=1,
                angle_envelope_count=1,
                parametric_obbt_cut_count=1,
            )

        root_node = dual_node(100.0)
        refined_node = dual_node(110.0)
        oracle = replace(
            make_mock_zero_gap_oracle(120.0),
            method="M",
            lower_bound=110.0,
            upper_bound=120.0,
            spatial_status="CONTINUATION_BUDGET",
            spatial_nodes=3,
            spatial_branch_count=1,
            obbt_problem_count=2,
            cycle_cut_count=2,
            edge_minor_cut_count=2,
            angle_envelope_count=2,
            parametric_obbt_cut_count=1,
            leaf_nodes=(refined_node,),
            root_node=root_node,
            root_obbt_problem_count=1,
            root_cycle_cut_count=1,
            root_obbt_solver_failure_count=0,
            root_phase_wall_seconds=4.0,
            branch_phase_wall_seconds=1.0,
            continuation_wall_fraction=0.25,
            continuation_budget_reached=True,
            wall_seconds=5.0,
        )
        context = SimpleNamespace(
            name="load_0_1",
            load_multiplier=1.0,
            study=study,
            floor=0.0,
            perspective=None,
            pobbt=None,
        )

        def cglp_for(oracle_view, layout, *_args):
            return make_mock_zero_gap_cglp(
                layout.width,
                oracle_view.lower_bound,
                scenario=oracle_view.scenario_name,
            )

        with (
            patch(
                "pst_decomp.matpower_luo._build_scenario_contexts",
                return_value=(context,),
            ),
            patch(
                "pst_decomp.matpower_luo._solve_oracle",
                return_value=oracle,
            ) as solve_oracle,
            patch(
                "pst_decomp.matpower_luo._build_scenario_cglp_cut",
                side_effect=cglp_for,
            ),
        ):
            result = solve_matpower_luo_decomposition(
                study,
                method="M",
                max_iterations=1,
                max_wall_seconds=None,
                require_branching_certificate=False,
                spatial_continuation_wall_fraction=0.25,
            )

        self.assertEqual(solve_oracle.call_count, 1)
        self.assertEqual(result.root_first_cglp_cut_count, 1)
        self.assertEqual(result.spatial_refinement_cglp_cut_count, 1)
        self.assertEqual(result.main_loop_cglp_cut_count, 2)
        self.assertEqual(
            tuple(
                cut.source
                for cut in result.cuts
                if cut.source.startswith("luo_bnu_cglp")
            ),
            (
                "luo_bnu_cglp_m_root_first",
                "luo_bnu_cglp_m_spatial_refinement",
            ),
        )
        self.assertEqual(result.lower_bound, 110.0)
        self.assertEqual(result.upper_bound, 120.0)
        self.assertEqual(result.root_snapshot_oracle_count, 1)
        self.assertEqual(result.continuation_budget_oracle_count, 1)
        self.assertEqual(result.root_phase_work_seconds, 4.0)
        self.assertEqual(result.branch_phase_work_seconds, 1.0)
        self.assertEqual(result.spatial_continuation_wall_fraction, 0.25)


if __name__ == "__main__":
    unittest.main()
