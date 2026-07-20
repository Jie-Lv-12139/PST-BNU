from unittest.mock import patch

from pst_decomp.matpower_network import MatpowerPSTCase
from pst_decomp.pst_13tap_physical import build_preregistered_physical_bundle


def test_preregistered_bundle_has_exact_physical_pst_mapping():
    bundle = build_preregistered_physical_bundle()
    assert tuple(device.tap_values for device in bundle.study.pst_devices) == (
        tuple(range(-6, 7)),
        tuple(range(-6, 7)),
    )
    assert tuple(device.step_deg for device in bundle.study.pst_devices) == (2.5, 2.5)
    assert bundle.study.tap_cost((6, -6)) == 0.0
    assert bundle.study.branch_shift_deg(0, (6, -6)) == 15.0
    assert bundle.study.branch_shift_deg(17, (6, -6)) == -15.0


def test_preregistered_scenarios_preserve_devices_and_frozen_factors():
    bundle = build_preregistered_physical_bundle()
    expected_hashes = tuple(bundle.registration["scenarios"]["factor_sha256"])
    assert tuple(
        scenario.factor_sha256 for scenario in bundle.scenarios.scenarios
    ) == expected_hashes
    assert all(
        scenario.study.pst_devices == bundle.study.pst_devices
        for scenario in bundle.scenarios.scenarios
    )
    assert all(
        scenario.study.branch_shift_deg(0, (4, -4)) == 10.0
        and scenario.study.branch_shift_deg(17, (4, -4)) == -10.0
        for scenario in bundle.scenarios.scenarios
    )


def test_physical_bundle_construction_does_not_materialize_cartesian_taps():
    with patch.object(
        MatpowerPSTCase,
        "tap_vectors",
        side_effect=AssertionError("Cartesian tap materialization is forbidden"),
    ):
        bundle = build_preregistered_physical_bundle()
    assert bundle.study.selector_layout.width == 26
    assert bundle.study.selector_layout.cartesian_point_count == 169
