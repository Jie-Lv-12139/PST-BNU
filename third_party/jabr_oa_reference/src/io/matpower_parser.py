"""MATPOWER .m file parser.

Reads bus, branch, gen, and gencost data from standard MATPOWER case files
and returns a PowerSystemCase instance.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import numpy as np

from src.power_system_model import (
    Branch,
    Bus,
    CapacitorBank,
    Generator,
    InductorBank,
    PowerSystemCase,
)


class MatpowerParser:
    """Parser for MATPOWER .m case files."""

    # ---------- public API ----------

    def parse(
        self,
        filepath: str,
        pmin_fraction: float = 0.2,
        supplement_path: Optional[str] = None,
        case_key: Optional[str] = None,
    ) -> PowerSystemCase:
        """Parse a MATPOWER .m file and return a :class:`PowerSystemCase`.

        Parameters
        ----------
        filepath : str
            Path to the .m file.
        pmin_fraction : float
            Fraction of Pmax to use as Pmin (paper default 0.2).
        supplement_path : str, optional
            Path to JSON with capacitor/inductor bank data.
        case_key : str, optional
            Case identifier inside a nested supplement file. Defaults to the
            MATPOWER file stem when omitted.

        Returns
        -------
        PowerSystemCase
        """
        text = Path(filepath).read_text(encoding="utf-8", errors="replace")

        base_mva = self._parse_scalar(text, "baseMVA")
        bus_raw = self._parse_matrix(text, "bus")
        gen_raw = self._parse_matrix(text, "gen")
        branch_raw = self._parse_matrix(text, "branch")
        gencost_raw = self._parse_matrix(text, "gencost")

        # Build bus id -> 0-based index map
        bus_id_list = [int(row[0]) for row in bus_raw]
        bus_id_to_idx: dict[int, int] = {bid: i for i, bid in enumerate(bus_id_list)}

        buses = self._build_buses(bus_raw)
        branches = self._build_branches(branch_raw, bus_id_to_idx)
        generators = self._build_generators(
            gen_raw, gencost_raw, bus_id_to_idx, pmin_fraction
        )

        # Capacitor / inductor banks from supplement (or empty)
        capacitors: list[CapacitorBank] = []
        inductors: list[InductorBank] = []
        name = Path(filepath).stem
        if supplement_path is not None:
            capacitors, inductors = self._load_supplements(
                supplement_path, bus_id_to_idx, case_key=case_key or name
            )

        return PowerSystemCase(
            name=name,
            base_mva=base_mva,
            buses=buses,
            branches=branches,
            generators=generators,
            capacitors=capacitors,
            inductors=inductors,
        )

    # ---------- internal helpers ----------

    @staticmethod
    def _parse_scalar(text: str, name: str) -> float:
        """Extract ``mpc.<name> = <value>;`` from file text."""
        pattern = rf"mpc\.{name}\s*=\s*([0-9.eE+\-]+)\s*;"
        m = re.search(pattern, text)
        if m is None:
            raise ValueError(f"Could not find mpc.{name} in file")
        return float(m.group(1))

    @staticmethod
    def _parse_matrix(text: str, name: str) -> list[list[float]]:
        """Extract ``mpc.<name> = [ ... ];`` matrix rows.

        Handles MATPOWER comment lines (``%``) and trailing comments.
        """
        # Find the block between "mpc.<name> = [" and "];"
        pattern = rf"mpc\.{name}\s*=\s*\[(.*?)\]\s*;"
        m = re.search(pattern, text, re.DOTALL)
        if m is None:
            raise ValueError(f"Could not find mpc.{name} matrix in file")

        block = m.group(1)
        rows: list[list[float]] = []
        for line in block.splitlines():
            # Strip comments
            line = line.split("%")[0].strip()
            if not line:
                continue
            # Remove trailing semicolons
            line = line.rstrip(";").strip()
            if not line:
                continue
            tokens = line.split()
            try:
                rows.append([float(t) for t in tokens])
            except ValueError:
                continue  # skip non-numeric lines
        return rows

    @staticmethod
    def _build_buses(raw: list[list[float]]) -> list[Bus]:
        """Convert raw bus matrix to Bus objects."""
        buses: list[Bus] = []
        for i, row in enumerate(raw):
            # MATPOWER columns: bus_i type Pd Qd Gs Bs area Vm Va baseKV zone Vmax Vmin
            buses.append(
                Bus(
                    idx=i,
                    bus_id=int(row[0]),
                    bus_type=int(row[1]),
                    Pd=row[2],
                    Qd=row[3],
                    Gs=row[4],
                    Bs=row[5],
                    Vm=row[7],
                    Va=row[8],
                    Vmax=row[11],
                    Vmin=row[12],
                    base_kv=row[9],
                )
            )
        return buses

    @staticmethod
    def _build_branches(
        raw: list[list[float]], bus_map: dict[int, int]
    ) -> list[Branch]:
        """Convert raw branch matrix to Branch objects (in-service only)."""
        branches: list[Branch] = []
        idx = 0
        for row in raw:
            # MATPOWER columns: fbus tbus r x b rateA rateB rateC ratio angle status ...
            status = int(row[10]) if len(row) > 10 else 1
            if status == 0:
                continue  # skip out-of-service branches
            fbus = int(row[0])
            tbus = int(row[1])
            tap = row[8] if len(row) > 8 else 0.0
            shift = row[9] if len(row) > 9 else 0.0
            branches.append(
                Branch(
                    idx=idx,
                    from_bus=MatpowerParser._lookup_bus_idx(
                        bus_map, fbus, component="branch", field="from_bus"
                    ),
                    to_bus=MatpowerParser._lookup_bus_idx(
                        bus_map, tbus, component="branch", field="to_bus"
                    ),
                    r=row[2],
                    x=row[3],
                    b_charge=row[4],
                    rate_a=row[5],
                    tap=tap,
                    shift=shift,
                    status=status,
                )
            )
            idx += 1
        return branches

    @staticmethod
    def _build_generators(
        gen_raw: list[list[float]],
        gencost_raw: list[list[float]],
        bus_map: dict[int, int],
        pmin_fraction: float,
    ) -> list[Generator]:
        """Convert raw gen + gencost matrices to in-service Generator objects.

        The paper forces Pmin = pmin_fraction * Pmax.
        """
        generators: list[Generator] = []
        active_idx = 0
        for i, row in enumerate(gen_raw):
            # MATPOWER gen columns: bus Pg Qg Qmax Qmin Vg mBase status Pmax Pmin ...
            status = int(row[7])
            if status == 0:
                continue

            bus_id = int(row[0])
            pmax = row[8]
            pmin = pmin_fraction * pmax  # paper override

            # Cost coefficients from gencost
            c0, c1, c2 = 0.0, 0.0, 0.0
            if i < len(gencost_raw):
                gc = gencost_raw[i]
                cost_type = int(gc[0])
                if cost_type == 2:
                    n = int(gc[3])
                    # Coefficients are stored highest-power-first: c_{n-1} ... c_0
                    coeffs = gc[4 : 4 + n]
                    if n >= 3:
                        c2 = coeffs[0]
                        c1 = coeffs[1]
                        c0 = coeffs[2]
                    elif n == 2:
                        c1 = coeffs[0]
                        c0 = coeffs[1]
                    elif n == 1:
                        c0 = coeffs[0]

            generators.append(
                Generator(
                    idx=active_idx,
                    bus_idx=MatpowerParser._lookup_bus_idx(
                        bus_map, bus_id, component="generator", field="bus"
                    ),
                    Pg=row[1],
                    Qg=row[2],
                    Pmax=pmax,
                    Pmin=pmin,
                    Qmax=row[3],
                    Qmin=row[4],
                    Vg=row[5],
                    status=status,
                    c0=c0,
                    c1=c1,
                    c2=c2,
                    is_switchable=True,
                )
            )
            active_idx += 1
        return generators

    @staticmethod
    def _load_supplements(
        path: str, bus_map: dict[int, int], case_key: Optional[str] = None
    ) -> tuple[list[CapacitorBank], list[InductorBank]]:
        """Load capacitor/inductor bank data from JSON supplement file."""
        import json

        supplement_file = Path(path)
        if not supplement_file.exists():
            raise FileNotFoundError(
                f"Supplement file not found: {path}. "
                "Use the official OAOPF data supplement; do not fabricate "
                "Table III shunt data."
            )

        data = json.loads(supplement_file.read_text())
        if not isinstance(data, dict):
            raise ValueError("Supplement file must contain a JSON object")

        # Backward-compatible flat shape:
        #   {"capacitors": [...], "inductors": [...]}
        # Preferred paper-reproduction shape:
        #   {"nesta_case14_ieee": {"capacitors": [...], "inductors": [...]}}
        if "capacitors" not in data and "inductors" not in data:
            if case_key is None:
                raise ValueError(
                    "Supplement file is case-keyed; provide case_key or use "
                    "a MATPOWER filename matching one of the supplement keys"
                )
            if case_key not in data:
                available = ", ".join(sorted(str(k) for k in data.keys()))
                raise ValueError(
                    f"Supplement data for case '{case_key}' not found. "
                    f"Available cases: {available}"
                )
            case_data = data[case_key]
            if not isinstance(case_data, dict):
                raise ValueError(
                    f"Supplement entry for case '{case_key}' must be an object"
                )
            data = case_data

        caps: list[CapacitorBank] = []
        inds: list[InductorBank] = []

        for i, entry in enumerate(data.get("capacitors", [])):
            bus_id = int(entry["bus"])
            levels = [0.0] + [float(v) for v in entry["levels"]]
            caps.append(
                CapacitorBank(
                    idx=i,
                    bus_idx=MatpowerParser._lookup_bus_idx(
                        bus_map, bus_id, component="capacitor", field="bus"
                    ),
                    levels=levels,
                    num_levels=len(levels),
                )
            )

        for i, entry in enumerate(data.get("inductors", [])):
            bus_id = int(entry["bus"])
            levels = [float(v) for v in entry["levels"]] + [0.0]
            inds.append(
                InductorBank(
                    idx=i,
                    bus_idx=MatpowerParser._lookup_bus_idx(
                        bus_map, bus_id, component="inductor", field="bus"
                    ),
                    levels=levels,
                    num_levels=len(levels),
                )
            )

        return caps, inds

    @staticmethod
    def _lookup_bus_idx(
        bus_map: dict[int, int], bus_id: int, component: str, field: str
    ) -> int:
        """Resolve an external bus id to an internal index with validation."""
        try:
            return bus_map[bus_id]
        except KeyError as exc:
            raise ValueError(
                f"Unknown bus id {bus_id} referenced by {component} {field}"
            ) from exc
