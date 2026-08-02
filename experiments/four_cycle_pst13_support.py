from __future__ import annotations

from pst_decomp.matpower_case import (
    MatpowerBranch,
    MatpowerBus,
    MatpowerCase,
    MatpowerGenerator,
    MatpowerGeneratorCost,
)
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


TAPS = tuple(range(-6, 7))
STEP_DEGREES = 2.5
PST_BRANCH_INDICES = (0, 3, 6, 9)


def _bus(bus_id, bus_type, pd_mw=0.0, qd_mvar=0.0):
    return MatpowerBus(
        bus_id,
        bus_type,
        float(pd_mw),
        float(qd_mvar),
        0.0,
        0.0,
        1,
        1.0,
        0.0,
        230.0,
        1,
        1.1,
        0.9,
    )


def _generator(bus_id, pg_mw, qg_mvar, pmax_mw):
    return MatpowerGenerator(
        bus_id,
        float(pg_mw),
        float(qg_mvar),
        1000.0,
        -1000.0,
        1.0,
        100.0,
        1,
        float(pmax_mw),
        0.0,
    )


def _branch(from_bus, to_bus, rate_a_mva):
    return MatpowerBranch(
        from_bus,
        to_bus,
        0.001,
        0.05,
        0.0,
        float(rate_a_mva),
        float(rate_a_mva),
        float(rate_a_mva),
        0.0,
        0.0,
        1,
        -60.0,
        60.0,
    )


def build_four_cycle_network(*, load_mw_per_loop: float = 450.0):
    load = float(load_mw_per_loop)
    if not 425.0 <= load <= 475.0:
        raise ValueError("four-cycle load must lie in [425, 475] MW")
    buses = [_bus(1, 3)]
    generators = [_generator(1, 600.0, 0.0, 1600.0)]
    costs = [MatpowerGeneratorCost(2, 0.0, 0.0, (0.0, 10.0, 0.0))]
    branches = []
    for loop in range(4):
        intermediate = 2 + 2 * loop
        load_bus = intermediate + 1
        buses.extend((
            _bus(intermediate, 1),
            _bus(load_bus, 2, load, 0.1 * load),
        ))
        generators.append(
            _generator(load_bus, load - 150.0, 0.1 * load, load + 200.0)
        )
        costs.append(MatpowerGeneratorCost(2, 0.0, 0.0, (0.0, 50.0, 0.0)))
        branches.extend((
            _branch(1, load_bus, 110.0),
            _branch(1, intermediate, 280.0),
            _branch(intermediate, load_bus, 280.0),
        ))
    return MatpowerCase(
        name=f"four_cycle_pst13_load_{load:.1f}",
        matpower_version="2",
        base_mva=100.0,
        buses=tuple(buses),
        generators=tuple(generators),
        generator_costs=tuple(costs),
        branches=tuple(branches),
        dataset_version="ANALYTIC_FOUR_CYCLE_V1",
        source_repository="local reproducible benchmark",
        source_license="CC-BY-4.0 project benchmark",
        source_path="experiments/four_cycle_pst13_support.py",
    )


def build_four_cycle_study(*, load_mw_per_loop: float = 450.0):
    network = build_four_cycle_network(load_mw_per_loop=load_mw_per_loop)
    study = MatpowerPSTCase(
        network,
        tuple(
            PSTDevice(branch_index, TAPS, STEP_DEGREES)
            for branch_index in PST_BRANCH_INDICES
        ),
    )
    if network.cycle_rank != 4:
        raise ValueError("four-cycle benchmark cycle rank drifted")
    if study.tap_vector_count != 28561:
        raise ValueError("four-cycle benchmark tap-domain size drifted")
    if study.tap_cost((0, 0, 0, 0)) != 0.0:
        raise ValueError("four-cycle benchmark requires zero direct tap cost")
    return study
