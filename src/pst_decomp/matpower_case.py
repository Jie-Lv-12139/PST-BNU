from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence


class MatpowerParseError(ValueError):
    pass


@dataclass(frozen=True)
class MatpowerBus:
    bus_id: int
    bus_type: int
    pd_mw: float
    qd_mvar: float
    gs_mw_at_1pu: float
    bs_mvar_at_1pu: float
    area: int
    vm: float
    va_deg: float
    base_kv: float
    zone: int
    vmax: float
    vmin: float


@dataclass(frozen=True)
class MatpowerGenerator:
    bus_id: int
    pg_mw: float
    qg_mvar: float
    qmax_mvar: float
    qmin_mvar: float
    vg: float
    mbase_mva: float
    status: int
    pmax_mw: float
    pmin_mw: float
    pc1_mw: float = 0.0
    pc2_mw: float = 0.0
    qc1_min_mvar: float = 0.0
    qc1_max_mvar: float = 0.0
    qc2_min_mvar: float = 0.0
    qc2_max_mvar: float = 0.0
    ramp_agc_mw_per_min: float = 0.0
    ramp_10_mw: float = 0.0
    ramp_30_mw: float = 0.0
    ramp_q_mvar_per_min: float = 0.0
    area_participation_factor: float = 0.0


@dataclass(frozen=True)
class MatpowerGeneratorCost:
    model: int
    startup: float
    shutdown: float
    coefficients: tuple[float, ...]

    def evaluate(self, pg_mw: float) -> float:
        if self.model == 2:
            value = 0.0
            for coefficient in self.coefficients:
                value = value * float(pg_mw) + coefficient
            return float(value)
        if self.model != 1 or len(self.coefficients) < 4:
            raise ValueError("unsupported MATPOWER generator cost model")
        points = tuple(
            (self.coefficients[idx], self.coefficients[idx + 1])
            for idx in range(0, len(self.coefficients), 2)
        )
        for left, right in zip(points, points[1:]):
            if pg_mw <= right[0]:
                return _linear_interpolate(left, right, pg_mw)
        return _linear_interpolate(points[-2], points[-1], pg_mw)


@dataclass(frozen=True)
class MatpowerBranch:
    from_bus: int
    to_bus: int
    r_pu: float
    x_pu: float
    b_pu: float
    rate_a_mva: float
    rate_b_mva: float
    rate_c_mva: float
    ratio: float
    angle_deg: float
    status: int
    angle_min_deg: float
    angle_max_deg: float

    @property
    def effective_ratio(self) -> float:
        return 1.0 if abs(self.ratio) <= 1e-12 else self.ratio


@dataclass(frozen=True)
class MatpowerCase:
    name: str
    matpower_version: str
    base_mva: float
    buses: tuple[MatpowerBus, ...]
    generators: tuple[MatpowerGenerator, ...]
    generator_costs: tuple[MatpowerGeneratorCost, ...]
    branches: tuple[MatpowerBranch, ...]
    areas: tuple[tuple[float, ...], ...] = ()
    dataset_version: str = "UNVERSIONED"
    source_repository: str = ""
    source_license: str = ""
    source_path: str = ""
    source_sha256: str = ""

    def bus_by_id(self, bus_id: int) -> MatpowerBus:
        matches = tuple(bus for bus in self.buses if bus.bus_id == bus_id)
        if len(matches) != 1:
            raise KeyError(f"MATPOWER bus id not found: {bus_id}")
        return matches[0]

    @property
    def reference_bus_id(self) -> int:
        references = tuple(bus.bus_id for bus in self.buses if bus.bus_type == 3)
        if len(references) != 1:
            raise ValueError("MATPOWER case must contain exactly one reference bus")
        return references[0]

    @property
    def total_load_mw(self) -> float:
        return float(sum(bus.pd_mw for bus in self.buses))

    @property
    def total_pmax_mw(self) -> float:
        return float(sum(gen.pmax_mw for gen in self.generators if gen.status > 0))

    @property
    def cycle_rank(self) -> int:
        active = tuple(branch for branch in self.branches if branch.status > 0)
        components = _component_count(
            tuple(bus.bus_id for bus in self.buses),
            tuple((branch.from_bus, branch.to_bus) for branch in active),
        )
        return len(active) - len(self.buses) + components


@dataclass(frozen=True)
class _Token:
    kind: str
    value: str
    line: int
    column: int


_NUMBER = re.compile(r"[+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+))(?:[eEdD][+-]?\d+)?")
_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_PUNCTUATION = frozenset(".=[],;")
_ALLOWED_FIELDS = frozenset({"version", "baseMVA", "areas", "bus", "gen", "gencost", "branch"})


class _Parser:
    def __init__(self, tokens: Sequence[_Token]):
        self._tokens = tuple(tokens)
        self._index = 0

    def parse(self) -> tuple[str, dict[str, object]]:
        self._expect_identifier("function")
        output_name = self._expect("identifier").value
        if output_name != "mpc":
            self._error("MATPOWER function output must be mpc")
        self._expect_symbol("=")
        case_name = self._expect("identifier").value
        assignments: dict[str, object] = {}
        while not self._at_end():
            self._expect_identifier("mpc")
            self._expect_symbol(".")
            field = self._expect("identifier").value
            if field not in _ALLOWED_FIELDS:
                self._error(f"unsupported MATPOWER field: {field}")
            if field in assignments:
                self._error(f"duplicate MATPOWER field: {field}")
            self._expect_symbol("=")
            assignments = {**assignments, field: self._parse_value()}
            self._expect_symbol(";")
        return case_name, assignments

    def _parse_value(self) -> object:
        token = self._peek()
        if token.kind == "number":
            self._index += 1
            return _number_value(token)
        if token.kind == "string":
            self._index += 1
            return token.value
        if token.value == "[":
            return self._parse_matrix()
        self._error("MATPOWER values must be numeric, strings, or numeric matrices")

    def _parse_matrix(self) -> tuple[tuple[float, ...], ...]:
        self._expect_symbol("[")
        rows: tuple[tuple[float, ...], ...] = ()
        current: tuple[float, ...] = ()
        while self._peek().value != "]":
            token = self._peek()
            if token.kind == "number":
                self._index += 1
                current = current + (_number_value(token),)
            elif token.value == ",":
                self._index += 1
            elif token.value == ";":
                self._index += 1
                if current:
                    rows = rows + (current,)
                    current = ()
            else:
                self._error("MATPOWER matrices may contain only numeric literals")
        self._expect_symbol("]")
        if current:
            rows = rows + (current,)
        widths = frozenset(len(row) for row in rows)
        if len(widths) > 1:
            self._error("MATPOWER matrix rows must have equal width")
        return rows

    def _expect_identifier(self, value: str) -> _Token:
        token = self._expect("identifier")
        if token.value != value:
            self._error(f"expected {value}", token)
        return token

    def _expect_symbol(self, value: str) -> _Token:
        token = self._expect("symbol")
        if token.value != value:
            self._error(f"expected {value}", token)
        return token

    def _expect(self, kind: str) -> _Token:
        token = self._peek()
        if token.kind != kind:
            self._error(f"expected {kind}", token)
        self._index += 1
        return token

    def _peek(self) -> _Token:
        if self._at_end():
            return _Token("eof", "", -1, -1)
        return self._tokens[self._index]

    def _at_end(self) -> bool:
        return self._index >= len(self._tokens)

    def _error(self, message: str, token: _Token | None = None) -> None:
        current = token or self._peek()
        raise MatpowerParseError(
            f"{message} at line {current.line}, column {current.column}"
        )


def _linear_interpolate(
    left: tuple[float, float],
    right: tuple[float, float],
    x_value: float,
) -> float:
    if right[0] <= left[0]:
        raise ValueError("piecewise generator cost points must be increasing")
    weight = (float(x_value) - left[0]) / (right[0] - left[0])
    return float(left[1] + weight * (right[1] - left[1]))


def _number_value(token: _Token) -> float:
    value = float(token.value.replace("D", "E").replace("d", "e"))
    if not math.isfinite(value):
        raise MatpowerParseError(
            f"non-finite numeric literal at line {token.line}, column {token.column}"
        )
    return value


def _tokenize(source: str) -> tuple[_Token, ...]:
    tokens: tuple[_Token, ...] = ()
    index = 0
    line = 1
    column = 1
    while index < len(source):
        character = source[index]
        if character.isspace():
            line, column = _advance_position(character, line, column)
            index += 1
            continue
        if character == "%":
            end = source.find("\n", index)
            index = len(source) if end < 0 else end
            continue
        if character == "'":
            token, index, line, column = _read_string(source, index, line, column)
            tokens = tokens + (token,)
            continue
        number = _NUMBER.match(source, index)
        if number is not None:
            value = number.group(0)
            tokens = tokens + (_Token("number", value, line, column),)
            index += len(value)
            column += len(value)
            continue
        identifier = _IDENTIFIER.match(source, index)
        if identifier is not None:
            value = identifier.group(0)
            tokens = tokens + (_Token("identifier", value, line, column),)
            index += len(value)
            column += len(value)
            continue
        if character in _PUNCTUATION:
            tokens = tokens + (_Token("symbol", character, line, column),)
            index += 1
            column += 1
            continue
        raise MatpowerParseError(
            f"unsupported character {character!r} at line {line}, column {column}"
        )
    return tokens


def _advance_position(character: str, line: int, column: int) -> tuple[int, int]:
    return (line + 1, 1) if character == "\n" else (line, column + 1)


def _read_string(
    source: str,
    index: int,
    line: int,
    column: int,
) -> tuple[_Token, int, int, int]:
    start_line, start_column = line, column
    index += 1
    column += 1
    value = ""
    while index < len(source):
        character = source[index]
        if character == "'":
            if index + 1 < len(source) and source[index + 1] == "'":
                value += "'"
                index += 2
                column += 2
                continue
            return _Token("string", value, start_line, start_column), index + 1, line, column + 1
        value += character
        line, column = _advance_position(character, line, column)
        index += 1
    raise MatpowerParseError(
        f"unterminated string at line {start_line}, column {start_column}"
    )


def _integer(value: float, label: str) -> int:
    integer = int(round(value))
    if abs(value - integer) > 1e-9:
        raise MatpowerParseError(f"{label} must be an integer")
    return integer


def _require_width(row: Sequence[float], width: int, label: str) -> None:
    if len(row) < width:
        raise MatpowerParseError(f"{label} row requires at least {width} columns")


def _build_bus(row: Sequence[float]) -> MatpowerBus:
    _require_width(row, 13, "bus")
    return MatpowerBus(
        _integer(row[0], "bus id"),
        _integer(row[1], "bus type"),
        *tuple(float(value) for value in row[2:6]),
        _integer(row[6], "bus area"),
        float(row[7]),
        float(row[8]),
        float(row[9]),
        _integer(row[10], "bus zone"),
        float(row[11]),
        float(row[12]),
    )


def _build_generator(row: Sequence[float]) -> MatpowerGenerator:
    _require_width(row, 10, "generator")
    extended = tuple(float(value) for value in row[10:21])
    extended = extended + (0.0,) * (11 - len(extended))
    return MatpowerGenerator(
        _integer(row[0], "generator bus"),
        *tuple(float(value) for value in row[1:7]),
        _integer(row[7], "generator status"),
        float(row[8]),
        float(row[9]),
        *extended,
    )


def _build_generator_cost(row: Sequence[float]) -> MatpowerGeneratorCost:
    _require_width(row, 5, "generator cost")
    model = _integer(row[0], "generator cost model")
    count = _integer(row[3], "generator cost coefficient count")
    coefficients = tuple(float(value) for value in row[4:])
    expected = count if model == 2 else 2 * count
    if len(coefficients) != expected:
        raise MatpowerParseError("generator cost coefficient count mismatch")
    return MatpowerGeneratorCost(model, float(row[1]), float(row[2]), coefficients)


def _build_branch(row: Sequence[float]) -> MatpowerBranch:
    _require_width(row, 13, "branch")
    return MatpowerBranch(
        _integer(row[0], "from bus"),
        _integer(row[1], "to bus"),
        *tuple(float(value) for value in row[2:10]),
        _integer(row[10], "branch status"),
        float(row[11]),
        float(row[12]),
    )


def _matrix(assignments: dict[str, object], field: str) -> tuple[tuple[float, ...], ...]:
    value = assignments.get(field)
    if not isinstance(value, tuple):
        raise MatpowerParseError(f"MATPOWER field {field} must be a matrix")
    return value


def _validate_case(case: MatpowerCase) -> None:
    bus_ids = tuple(bus.bus_id for bus in case.buses)
    if not bus_ids or len(frozenset(bus_ids)) != len(bus_ids):
        raise MatpowerParseError("MATPOWER bus ids must be nonempty and unique")
    if case.base_mva <= 0.0:
        raise MatpowerParseError("MATPOWER baseMVA must be positive")
    if any(bus.vmin <= 0.0 or bus.vmin > bus.vmax for bus in case.buses):
        raise MatpowerParseError("invalid MATPOWER voltage bounds")
    if any(gen.bus_id not in bus_ids for gen in case.generators):
        raise MatpowerParseError("generator references an unknown bus")
    if any(branch.from_bus not in bus_ids or branch.to_bus not in bus_ids for branch in case.branches):
        raise MatpowerParseError("branch references an unknown bus")
    if any(branch.angle_min_deg > branch.angle_max_deg for branch in case.branches):
        raise MatpowerParseError("invalid MATPOWER branch angle bounds")
    if len(case.generator_costs) not in {len(case.generators), 2 * len(case.generators)}:
        raise MatpowerParseError("generator and generator-cost row counts do not match")
    _ = case.reference_bus_id


def parse_matpower_text(source: str) -> MatpowerCase:
    if not isinstance(source, str) or not source.strip():
        raise MatpowerParseError("MATPOWER source must be nonempty text")
    name, assignments = _Parser(_tokenize(source)).parse()
    required = frozenset({"version", "baseMVA", "bus", "gen", "gencost", "branch"})
    missing = required - assignments.keys()
    if missing:
        raise MatpowerParseError(f"missing MATPOWER fields: {sorted(missing)}")
    version = assignments["version"]
    base_mva = assignments["baseMVA"]
    if not isinstance(version, str) or not isinstance(base_mva, float):
        raise MatpowerParseError("invalid MATPOWER version or baseMVA")
    case = MatpowerCase(
        name=name,
        matpower_version=version,
        base_mva=base_mva,
        buses=tuple(_build_bus(row) for row in _matrix(assignments, "bus")),
        generators=tuple(_build_generator(row) for row in _matrix(assignments, "gen")),
        generator_costs=tuple(
            _build_generator_cost(row) for row in _matrix(assignments, "gencost")
        ),
        branches=tuple(_build_branch(row) for row in _matrix(assignments, "branch")),
        areas=_matrix(assignments, "areas") if "areas" in assignments else (),
        source_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest(),
    )
    _validate_case(case)
    return case


def load_pglib_case(path: str | Path) -> MatpowerCase:
    case_path = Path(path)
    if not case_path.is_file():
        raise FileNotFoundError(case_path)
    raw = case_path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    manifest_path = case_path.parent / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    try:
        expected_digest = str(manifest["files"][case_path.name]["sha256"])
        dataset_version = str(manifest["source_tag"])
        repository = str(manifest["source_repository"])
        source_license = str(manifest["license"])
    except (KeyError, TypeError) as exc:
        raise ValueError("invalid PGLib manifest") from exc
    if digest != expected_digest:
        raise ValueError(
            f"PGLib SHA-256 mismatch for {case_path.name}: {digest} != {expected_digest}"
        )
    case = parse_matpower_text(raw.decode("utf-8"))
    return replace(
        case,
        dataset_version=dataset_version,
        source_repository=repository,
        source_license=source_license,
        source_path=str(case_path),
        source_sha256=digest,
    )


def _component_count(
    bus_ids: tuple[int, ...],
    edges: tuple[tuple[int, int], ...],
) -> int:
    remaining = frozenset(bus_ids)
    components = 0
    while remaining:
        frontier = frozenset({min(remaining)})
        component = frozenset()
        while frontier:
            component = component | frontier
            neighbors = frozenset(
                neighbor
                for left, right in edges
                for node, neighbor in ((left, right), (right, left))
                if node in frontier
            )
            frontier = neighbors - component
        remaining = remaining - component
        components += 1
    return components
