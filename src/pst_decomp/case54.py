from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Case54Node:
    node_id: int
    load_kva: float
    x: float
    y: float
    load_level: str
    flexible: bool
    load_type: str
    is_source: bool


@dataclass(frozen=True)
class Case54Branch:
    from_node: int
    to_node: int
    length_km: float


@dataclass(frozen=True)
class Case54Data:
    nodes: dict[int, Case54Node]
    branches: tuple[Case54Branch, ...]
    params: dict[str, Any]

    @property
    def source_nodes(self) -> tuple[int, ...]:
        return tuple(
            node_id
            for node_id, node in sorted(self.nodes.items())
            if node.is_source
        )


def _as_float(value: str) -> float:
    value = value.strip()
    return float(value) if value else 0.0


def _as_bool(value: str) -> bool:
    return value.strip().lower() == "true"


def _read_csv_rows(path: Path) -> list[list[str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.reader(handle))


def load_nodes(path: Path) -> dict[int, Case54Node]:
    rows = _read_csv_rows(path)
    data_rows: list[list[str]] = []
    in_table = False
    for row in rows:
        if row and row[0].strip() == "Node":
            in_table = True
            continue
        if in_table and row and row[0].strip().isdigit():
            data_rows.append(row)

    nodes: dict[int, Case54Node] = {}
    for row in data_rows:
        node_id = int(row[0])
        nodes[node_id] = Case54Node(
            node_id=node_id,
            load_kva=_as_float(row[1]),
            x=_as_float(row[6]),
            y=_as_float(row[7]),
            load_level=row[11].strip(),
            flexible=_as_bool(row[12]),
            load_type=row[13].strip(),
            is_source=_as_bool(row[14]),
        )
    return nodes


def load_branches(path: Path) -> tuple[Case54Branch, ...]:
    rows = _read_csv_rows(path)
    data_rows: list[list[str]] = []
    in_table = False
    for row in rows:
        if row and row[0].strip() == "From (node i)":
            in_table = True
            continue
        if in_table and row and row[0].strip().isdigit():
            data_rows.append(row)

    return tuple(
        Case54Branch(
            from_node=int(row[0]),
            to_node=int(row[1]),
            length_km=_as_float(row[2]),
        )
        for row in data_rows
    )


def _parse_scalar(raw: str) -> Any:
    value = raw.strip()
    if value.lower() in {"true", "false"}:
        return value.lower() == "true"
    try:
        number = float(value)
    except ValueError:
        return value
    return int(number) if number.is_integer() else number


def load_top_level_params(path: Path) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or line.startswith(" "):
            continue
        if ":" not in line:
            continue
        key, raw_value = line.split(":", 1)
        if raw_value.strip() == "":
            continue
        params[key.strip()] = _parse_scalar(raw_value)
    return params


def load_case54(data_dir: str | Path) -> Case54Data:
    root = Path(data_dir)
    nodes = load_nodes(root / "54 node System Data nodal data.csv")
    branches = load_branches(root / "54 node System Data branch data.csv")
    params = load_top_level_params(root / "params.yaml")
    return Case54Data(nodes=nodes, branches=branches, params=params)
