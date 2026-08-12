"""Power system data model classes for the extended conic quadratic OPF."""

from dataclasses import dataclass, field


@dataclass
class Bus:
    """Network bus (node).

    Attributes:
        idx: 0-based internal index.
        bus_id: Original MATPOWER bus number.
        bus_type: 1=PQ, 2=PV, 3=Slack.
        Pd: Real power demand (MW).
        Qd: Reactive power demand (MVar).
        Gs: Shunt conductance (MW demanded at V=1.0 p.u.).
        Bs: Shunt susceptance (MVar injected at V=1.0 p.u.).
        Vm: Voltage magnitude initial value (p.u.).
        Va: Voltage angle initial value (degrees).
        Vmax: Maximum voltage magnitude (p.u.).
        Vmin: Minimum voltage magnitude (p.u.).
        base_kv: Base voltage (kV).
    """
    idx: int
    bus_id: int
    bus_type: int
    Pd: float
    Qd: float
    Gs: float
    Bs: float
    Vm: float
    Va: float
    Vmax: float
    Vmin: float
    base_kv: float = 0.0


@dataclass
class Branch:
    """Network branch (line / transformer).

    Attributes:
        idx: 0-based internal index.
        from_bus: Internal index of the *from* bus.
        to_bus: Internal index of the *to* bus.
        r: Series resistance (p.u.).
        x: Series reactance (p.u.).
        b_charge: Total line charging susceptance (p.u.).
        rate_a: Long-term rating (MVA), 0 = unlimited.
        tap: Transformer off-nominal tap ratio (0 → treat as 1).
        shift: Transformer phase-shift angle (degrees).
        status: 1 = in-service, 0 = out-of-service.
    """
    idx: int
    from_bus: int
    to_bus: int
    r: float
    x: float
    b_charge: float
    rate_a: float
    tap: float
    shift: float
    status: int = 1


@dataclass
class Generator:
    """Conventional dispatchable generator.

    Attributes:
        idx: 0-based internal index.
        bus_idx: Internal bus index where the generator is connected.
        Pg: Real power output initial value (MW).
        Qg: Reactive power output initial value (MVar).
        Pmax: Maximum real power (MW).
        Pmin: Minimum real power (MW) — paper forces 0.2*Pmax.
        Qmax: Maximum reactive power (MVar).
        Qmin: Minimum reactive power (MVar).
        Vg: Voltage setpoint (p.u.).
        status: 1 = in-service.
        c0: Cost coefficient — constant ($/h).
        c1: Cost coefficient — linear ($/MWh).
        c2: Cost coefficient — quadratic ($/MW²h).
        is_switchable: Whether the generator can be switched off.
    """
    idx: int
    bus_idx: int
    Pg: float
    Qg: float
    Pmax: float
    Pmin: float
    Qmax: float
    Qmin: float
    Vg: float
    status: int
    c0: float = 0.0
    c1: float = 0.0
    c2: float = 0.0
    is_switchable: bool = True


@dataclass
class CapacitorBank:
    """Switched-type capacitor bank (Q_C > 0).

    Attributes:
        idx: 0-based internal index.
        bus_idx: Internal bus index.
        levels: Reactive power at nominal voltage for each level (MVar).
                levels[0] = 0 (off state), levels are ascending.
        num_levels: Number of levels m (including off).
    """
    idx: int
    bus_idx: int
    levels: list[float] = field(default_factory=list)
    num_levels: int = 0


@dataclass
class InductorBank:
    """Switched-type inductor bank (Q_L < 0).

    Attributes:
        idx: 0-based internal index.
        bus_idx: Internal bus index.
        levels: Reactive power at nominal voltage for each level (MVar).
                levels[-1] = 0 (off state), levels are ascending (negative values).
        num_levels: Number of levels n (including off).
    """
    idx: int
    bus_idx: int
    levels: list[float] = field(default_factory=list)
    num_levels: int = 0


@dataclass
class PowerSystemCase:
    """Complete power system test case.

    Attributes:
        name: Case identifier (e.g. 'case14_ieee').
        base_mva: System MVA base.
        buses: All buses.
        branches: All in-service branches.
        generators: All generators (with cost data).
        capacitors: Switched capacitor banks.
        inductors: Switched inductor banks.
    """
    name: str
    base_mva: float
    buses: list[Bus] = field(default_factory=list)
    branches: list[Branch] = field(default_factory=list)
    generators: list[Generator] = field(default_factory=list)
    capacitors: list[CapacitorBank] = field(default_factory=list)
    inductors: list[InductorBank] = field(default_factory=list)
