import hashlib
import json

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_source_loop_pressure_screen import (
    _profiles,
)
from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_dispatch_threshold_dc_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_pst3_13tap_dispatch_threshold_dc_screen.py"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _registration():
    return json.loads(REGISTRATION.read_text(encoding="utf-8"))


def test_scale_grid_is_strictly_above_cheap_generator_capacity_threshold():
    registration = _registration()
    physical = registration["physical_scope"]
    study = build_bridge_study(tuple(physical["pst_branch_indices"]))
    demand = sum(bus.pd_mw for bus in study.network.buses)
    cheap = next(
        generator
        for generator in study.network.generators
        if generator.bus_id == physical["cheap_generator_bus"]
    )
    threshold = cheap.pmax_mw / demand
    assert demand == physical["base_active_demand_mw"] == 259.0
    assert cheap.pmax_mw == physical["cheap_generator_maximum_mw"] == 340.0
    assert threshold == physical["cheap_generator_capacity_scale"]
    assert all(
        scale > threshold
        for family in registration["pressure_families"]
        for scale in family["load_scales"]
    )


def test_threshold_extension_has_exact_bounded_profile_and_dc_counts():
    registration = _registration()
    study = build_bridge_study((1, 8, 12))
    profiles = _profiles(registration, study.network)
    dc = registration["dc_stage"]
    assert len(profiles) == dc["profile_count"] == 50
    assert len({row["factor_sha256"] for row in profiles}) == 50
    assert dc["source_coordinate_values_per_profile"] == 13
    assert dc["maximum_dc_solve_count"] == 700
    assert dc["retained_candidate_limit"] == 3
    assert not dc["cartesian_tap_domain_may_be_expanded"]


def test_dc_gate_is_unchanged_and_no_downstream_solver_is_authorized():
    registration = _registration()
    dc = registration["dc_stage"]
    firewall = registration["information_firewall"]
    assert dc["minimum_zero_feasible_relative_improvement"] == 0.03
    assert dc["minimum_fixed_loading_ratio"] == 0.75
    assert dc["far_tap_minimum_index"] == 4
    assert not registration["decision_gate"][
        "thresholds_may_be_relaxed_after_execution"
    ]
    assert not firewall["strict_root_called"]
    assert not firewall["original_ac_called"]
    assert not firewall["formal_scenario_generated"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]


def test_sources_and_runner_are_hash_frozen():
    registration = _registration()
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_runner_is_dc_only_without_root_ac_or_master_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "_dc_screen" in text
    assert "_retained_dc_rows" in text
    assert "_root_record" not in text
    assert "_parallel" not in text
    assert "solve_fixed_tap_acopf" not in text
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
