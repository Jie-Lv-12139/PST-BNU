import hashlib
import json

import numpy as np

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    ZERO,
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_root_aligned_ac_gate import (
    _factor_sha256,
    interpolate_factors,
)
from experiments.run_pst_cycle_identifiability_audit import _cycle_projection
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_root_aligned_ac_preregistration.json"
)


def _registration():
    return json.loads(PREREGISTRATION.read_text(encoding="utf-8"))


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_root_aligned_case_is_full_rank_zero_cost_and_factorized():
    registration = _registration()
    pst = registration["pst"]
    study = build_bridge_study(tuple(pst["branch_indices"]))
    projection = _cycle_projection(
        study.network,
        tuple(pst["branch_indices"]),
    )
    singular = np.linalg.svd(projection, compute_uv=False)
    positive = tuple(float(value) for value in singular if value > 1e-9)
    assert np.linalg.matrix_rank(projection, tol=1e-9) == 3
    assert abs(
        min(positive)
        - pst["cycle_projection_minimum_singular_value"]
    ) <= 1e-12
    assert study.tap_vector_count == 2197
    assert study.tap_cost(ZERO) == 0.0
    assert not pst["cartesian_domain_may_be_expanded"]


def test_registered_continuation_is_reproducible_and_common_pq():
    registration = _registration()
    source = json.loads(
        (ROOT / registration["pressure_source"]["path"]).read_text(
            encoding="utf-8"
        )
    )
    source_factors = source["selected_candidate"]["profile"][
        "bus_load_multipliers"
    ]
    profiles = registration["profile_continuation"]["profiles"]
    assert len(profiles) == 5
    assert [row["weight"] for row in profiles] == [
        0.85,
        0.925,
        0.975,
        1.0,
        1.005,
    ]
    for row in profiles:
        factors = interpolate_factors(source_factors, row["weight"])
        assert _factor_sha256(factors) == row["factor_sha256"]
        assert abs(min(factors) - row["minimum_bus_multiplier"]) <= 1e-12
        assert abs(max(factors) - row["maximum_bus_multiplier"]) <= 1e-12
    assert (
        registration["physical_scope"]["load_changes"]
        == "common multiplier applied to active and reactive demand at each bus"
    )


def test_protocol_caps_root_ac_and_forbids_cartesian_or_master_work():
    registration = _registration()
    root = registration["root_order_stage"]
    ac = registration["original_ac_stage"]
    firewall = registration["information_firewall"]
    assert root["anchor_interaction_order"] == 1
    assert root["maximum_root_count"] == 5
    assert root["maximum_root_anchor_solves"] == 200
    assert root["ranked_tap_count_per_strict_profile"] == 12
    assert ac["maximum_total_calls"] == 65
    assert ac["workers"] == 4
    assert registration["decision_gate"][
        "allow_exact_zero_infeasible_restoration"
    ]
    assert not firewall["formal_scenario_generated"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]


def test_all_frozen_sources_match_preregistration():
    registration = _registration()
    for source in registration["source_freeze"]:
        assert _sha256(ROOT / source["path"]) == source["sha256"]
