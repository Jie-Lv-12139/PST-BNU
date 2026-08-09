import unittest
from pathlib import Path
from types import SimpleNamespace

from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_conflict_cuts import (
    solve_matpower_hamming_one_root_conflict_cut,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def build_study() -> MatpowerPSTCase:
    return MatpowerPSTCase(
        network=load_pglib_case(CASE_PATH),
        pst_devices=(
            PSTDevice(5, (-1, 0, 1), 1.0),
            PSTDevice(2, (-1, 0, 1), 1.0),
        ),
    )


def certificate(tap, status="CERTIFIED_INFEASIBLE"):
    return SimpleNamespace(
        tap_vector=tuple(tap),
        status=status,
    )


class MatpowerConflictCutTests(unittest.TestCase):
    def test_complete_root_certificate_family_builds_three_point_conflict(self):
        study = build_study()
        calls = []

        def solver(_study, tap, **kwargs):
            calls.append((tuple(tap), kwargs["max_wall_seconds"]))
            return certificate(tap)

        result = solve_matpower_hamming_one_root_conflict_cut(
            study,
            (0, 1),
            scenario_name="s0",
            dropped_device_index=0,
            completion_wall_seconds=4.0,
            certificate_solver=solver,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.certified_infeasible_completion_count, 3)
        self.assertEqual(
            tuple(tap for tap, _limit in calls),
            ((-1, 1), (0, 1), (1, 1)),
        )
        cut = result.cut
        self.assertIsNotNone(cut)
        self.assertEqual(cut.certificate_kind, "enumerated_discrete_root_infeasibility")
        self.assertEqual(cut.excluded_pure_selector_count, 3)
        self.assertEqual(cut.value(study.selector_layout.encode((0, 1))), 1.0)
        self.assertEqual(cut.value(study.selector_layout.encode((-1, 1))), 1.0)
        self.assertEqual(cut.value(study.selector_layout.encode((1, 1))), 1.0)
        self.assertEqual(cut.value(study.selector_layout.encode((0, 0))), 0.0)

    def test_one_unproven_completion_rejects_cut_and_stops(self):
        study = build_study()
        calls = []

        def solver(_study, tap, **_kwargs):
            calls.append(tuple(tap))
            return certificate(
                tap,
                "RELAXATION_FEASIBLE" if tap[0] == 0 else "CERTIFIED_INFEASIBLE",
            )

        result = solve_matpower_hamming_one_root_conflict_cut(
            study,
            (0, 1),
            scenario_name="s0",
            dropped_device_index=0,
            completion_wall_seconds=4.0,
            certificate_solver=solver,
        )

        self.assertEqual(result.status, "REJECTED")
        self.assertEqual(result.failure_reason, "completion_relaxation_feasible")
        self.assertEqual(result.attempted_completion_count, 2)
        self.assertEqual(result.certified_infeasible_completion_count, 1)
        self.assertIsNone(result.cut)

    def test_diagnostic_mode_records_all_completions_but_never_weakens_gate(self):
        study = build_study()

        def solver(_study, tap, **_kwargs):
            return certificate(
                tap,
                "TIME_LIMIT" if tap[0] == 0 else "CERTIFIED_INFEASIBLE",
            )

        result = solve_matpower_hamming_one_root_conflict_cut(
            study,
            (0, 1),
            scenario_name="s0",
            dropped_device_index=0,
            completion_wall_seconds=4.0,
            stop_on_first_noncertificate=False,
            certificate_solver=solver,
        )

        self.assertEqual(result.attempted_completion_count, 3)
        self.assertEqual(result.certified_infeasible_completion_count, 2)
        self.assertEqual(result.failure_reason, "completion_time_limit")
        self.assertIsNone(result.cut)

    def test_certified_subset_cut_excludes_only_proven_completions(self):
        study = build_study()

        def solver(_study, tap, **_kwargs):
            return certificate(
                tap,
                "RELAXATION_FEASIBLE" if tap[0] == 1 else "CERTIFIED_INFEASIBLE",
            )

        result = solve_matpower_hamming_one_root_conflict_cut(
            study,
            (0, 1),
            scenario_name="s0",
            dropped_device_index=0,
            completion_wall_seconds=4.0,
            stop_on_first_noncertificate=False,
            allow_certified_subset=True,
            minimum_certified_completion_count=2,
            certificate_solver=solver,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.certified_infeasible_completion_count, 2)
        cut = result.cut
        self.assertIsNotNone(cut)
        self.assertEqual(cut.excluded_pure_selector_count, 2)
        self.assertEqual(cut.value(study.selector_layout.encode((-1, 1))), 1.0)
        self.assertEqual(cut.value(study.selector_layout.encode((0, 1))), 1.0)
        self.assertEqual(cut.value(study.selector_layout.encode((1, 1))), 0.0)
        self.assertEqual(cut.value(study.selector_layout.encode((-1, 0))), 0.0)

    def test_certified_subset_requires_anchor_certificate(self):
        study = build_study()

        def solver(_study, tap, **_kwargs):
            return certificate(
                tap,
                "RELAXATION_FEASIBLE" if tap[0] == 0 else "CERTIFIED_INFEASIBLE",
            )

        result = solve_matpower_hamming_one_root_conflict_cut(
            study,
            (0, 1),
            scenario_name="s0",
            dropped_device_index=0,
            completion_wall_seconds=4.0,
            stop_on_first_noncertificate=False,
            allow_certified_subset=True,
            minimum_certified_completion_count=2,
            certificate_solver=solver,
        )

        self.assertEqual(result.status, "REJECTED")
        self.assertEqual(result.failure_reason, "anchor_not_certified_infeasible")
        self.assertIsNone(result.cut)

    def test_anchor_first_target_stops_after_registered_subset_width(self):
        study = build_study()
        calls = []

        def solver(_study, tap, **_kwargs):
            calls.append(tuple(tap))
            return certificate(tap)

        result = solve_matpower_hamming_one_root_conflict_cut(
            study,
            (0, 1),
            scenario_name="s0",
            dropped_device_index=0,
            completion_wall_seconds=4.0,
            allow_certified_subset=True,
            minimum_certified_completion_count=2,
            target_certified_completion_count=2,
            anchor_first=True,
            certificate_solver=solver,
        )

        self.assertEqual(result.status, "PASS")
        self.assertEqual(calls, [(0, 1), (-1, 1)])
        self.assertEqual(result.attempted_completion_count, 2)
        self.assertEqual(result.certified_infeasible_completion_count, 2)
        self.assertEqual(result.cut.excluded_pure_selector_count, 2)


if __name__ == "__main__":
    unittest.main()
