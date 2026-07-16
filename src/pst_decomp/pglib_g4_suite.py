from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping, Sequence

from .pglib_g4_protocol import (
    G4ArtifactObservation,
    G4ProtocolConfig,
    G4ProtocolRegistration,
    build_g4_protocol_plan,
    observe_g4_artifact,
    validate_g4_registration,
)


G4_SUITE_DECISION_RULE = "strict_complete_majority_with_case30_anchor"
_IDENTIFIER = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_CASE_VARYING_CONFIG_KEYS = frozenset({
    "artifact_suffix",
    "case_name",
    "placement_reference_artifact",
    "protocol_id",
    "pst_count",
    "tap_values",
})


@dataclass(frozen=True)
class G4SuiteProtocol:
    protocol_id: str
    registration_path: str
    plan_fingerprint: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.protocol_id, str)
            or _IDENTIFIER.fullmatch(self.protocol_id) is None
        ):
            raise ValueError("G4 suite protocol id is invalid")
        if not isinstance(self.registration_path, str) or not self.registration_path:
            raise ValueError("G4 suite registration path must be nonempty")
        if (
            not isinstance(self.plan_fingerprint, str)
            or _SHA256.fullmatch(self.plan_fingerprint) is None
        ):
            raise ValueError("G4 suite plan fingerprint must be SHA-256")

    @classmethod
    def from_record(cls, record: Mapping[str, object]) -> G4SuiteProtocol:
        if not isinstance(record, Mapping) or set(record) != {
            "protocol_id",
            "registration_path",
            "plan_fingerprint",
        }:
            raise ValueError("G4 suite protocol entry has an invalid schema")
        try:
            return cls(
                protocol_id=record["protocol_id"],
                registration_path=record["registration_path"],
                plan_fingerprint=record["plan_fingerprint"],
            )
        except TypeError as exc:
            raise ValueError("G4 suite protocol field types are invalid") from exc


@dataclass(frozen=True)
class G4SuiteConfig:
    suite_id: str
    decision_rule: str
    minimum_protocol_count: int
    required_pass_count: int
    anchor_protocol_id: str
    protocols: tuple[G4SuiteProtocol, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.suite_id, str)
            or _IDENTIFIER.fullmatch(self.suite_id) is None
        ):
            raise ValueError("G4 suite id is invalid")
        if self.decision_rule != G4_SUITE_DECISION_RULE:
            raise ValueError("formal G4 suite decision rule is immutable")
        for value, label in (
            (self.minimum_protocol_count, "minimum protocol count"),
            (self.required_pass_count, "required pass count"),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"G4 suite {label} must be a positive integer")
        if self.minimum_protocol_count < 3:
            raise ValueError("formal G4 suite requires at least three protocols")
        if len(self.protocols) != self.minimum_protocol_count:
            raise ValueError("G4 suite protocol count does not match its declaration")
        ids = tuple(entry.protocol_id for entry in self.protocols)
        if len(frozenset(ids)) != len(ids):
            raise ValueError("G4 suite protocol ids must be unique")
        if self.anchor_protocol_id not in ids:
            raise ValueError("G4 suite anchor protocol is not registered")
        if self.required_pass_count <= len(self.protocols) // 2:
            raise ValueError("formal G4 suite requires a strict pass majority")
        if self.required_pass_count > len(self.protocols):
            raise ValueError("G4 suite required pass count exceeds protocol count")

    def to_record(self) -> dict[str, object]:
        return {
            "suite_id": self.suite_id,
            "decision_rule": self.decision_rule,
            "minimum_protocol_count": self.minimum_protocol_count,
            "required_pass_count": self.required_pass_count,
            "anchor_protocol_id": self.anchor_protocol_id,
            "protocols": [asdict(entry) for entry in self.protocols],
        }

    @classmethod
    def from_record(cls, record: Mapping[str, object]) -> G4SuiteConfig:
        if not isinstance(record, Mapping) or set(record) != {
            "suite_id",
            "decision_rule",
            "minimum_protocol_count",
            "required_pass_count",
            "anchor_protocol_id",
            "protocols",
        }:
            raise ValueError("G4 suite configuration has an invalid schema")
        raw_protocols = record["protocols"]
        if not isinstance(raw_protocols, list):
            raise ValueError("G4 suite protocols must be an array")
        try:
            return cls(
                suite_id=record["suite_id"],
                decision_rule=record["decision_rule"],
                minimum_protocol_count=record["minimum_protocol_count"],
                required_pass_count=record["required_pass_count"],
                anchor_protocol_id=record["anchor_protocol_id"],
                protocols=tuple(
                    G4SuiteProtocol.from_record(item) for item in raw_protocols
                ),
            )
        except TypeError as exc:
            raise ValueError("G4 suite configuration field types are invalid") from exc


@dataclass(frozen=True)
class G4SuitePlanEntry:
    protocol_id: str
    registration_path: str
    plan_fingerprint: str
    case_name: str
    dataset_case_name: str
    pst_branch_indices: tuple[int, ...]
    tap_domains: tuple[tuple[int, ...], ...]
    placement_reference_sha256: str
    expected_raw_artifact_path: str
    expected_scenario_manifest_path: str
    unique_factor_count: int
    maximum_oos_ac_request_count: int
    declared_hard_wall_upper_bound_seconds: float
    paired_test_design_effect_dz: float
    paired_test_design_power: float
    minimum_paired_test_design_power: float

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "pst_branch_indices": list(self.pst_branch_indices),
            "tap_domains": [list(domain) for domain in self.tap_domains],
        }


@dataclass(frozen=True)
class G4SuitePlan:
    config: G4SuiteConfig
    protocols: tuple[G4SuitePlanEntry, ...]
    total_unique_factor_count: int
    maximum_oos_ac_request_count: int
    declared_serial_hard_wall_upper_bound_seconds: float
    fingerprint: str

    def to_record(self) -> dict[str, object]:
        return {
            "config": self.config.to_record(),
            "protocols": [entry.to_record() for entry in self.protocols],
            "total_unique_factor_count": self.total_unique_factor_count,
            "maximum_oos_ac_request_count": self.maximum_oos_ac_request_count,
            "declared_serial_hard_wall_upper_bound_seconds": (
                self.declared_serial_hard_wall_upper_bound_seconds
            ),
            "fingerprint": self.fingerprint,
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n"


def build_g4_suite_plan(
    config: G4SuiteConfig,
    *,
    project_root: str | Path = ".",
) -> G4SuitePlan:
    root = Path(project_root).resolve()
    entries: list[G4SuitePlanEntry] = []
    common_signature = None
    cases: list[str] = []
    for declared in config.protocols:
        registration_path = _resolve_project_path(
            declared.registration_path,
            root,
        )
        registration = _load_registration(registration_path)
        if registration.protocol_id != declared.protocol_id:
            raise ValueError("G4 suite registration protocol id mismatch")
        if registration.plan_fingerprint != declared.plan_fingerprint:
            raise ValueError("G4 suite registration fingerprint mismatch")
        spec_path = _resolve_project_path(registration.spec_path, root)
        protocol_config = _load_protocol_config(spec_path)
        protocol_plan = build_g4_protocol_plan(
            protocol_config,
            project_root=root,
        )
        validate_g4_registration(registration, protocol_plan)
        if protocol_plan.fingerprint != declared.plan_fingerprint:
            raise ValueError("G4 suite declared plan fingerprint mismatch")
        signature = _common_protocol_signature(protocol_config)
        if common_signature is None:
            common_signature = signature
        elif signature != common_signature:
            raise ValueError("G4 suite protocols do not share one statistical contract")
        cases.append(protocol_config.case_name)
        entries.append(G4SuitePlanEntry(
            protocol_id=declared.protocol_id,
            registration_path=declared.registration_path,
            plan_fingerprint=protocol_plan.fingerprint,
            case_name=protocol_config.case_name,
            dataset_case_name=protocol_plan.dataset_case_name,
            pst_branch_indices=protocol_plan.pst_branch_indices,
            tap_domains=protocol_plan.tap_domains,
            placement_reference_sha256=(
                protocol_plan.placement_reference_sha256
            ),
            expected_raw_artifact_path=(
                protocol_plan.expected_raw_artifact_path
            ),
            expected_scenario_manifest_path=(
                protocol_plan.expected_scenario_manifest_path
            ),
            unique_factor_count=protocol_plan.unique_factor_count,
            maximum_oos_ac_request_count=(
                protocol_plan.maximum_oos_ac_request_count
            ),
            declared_hard_wall_upper_bound_seconds=(
                protocol_plan.declared_hard_wall_upper_bound_seconds
            ),
            paired_test_design_effect_dz=(
                protocol_plan.paired_test_design_effect_dz
            ),
            paired_test_design_power=(
                protocol_plan.paired_test_design_power
            ),
            minimum_paired_test_design_power=(
                protocol_plan.minimum_paired_test_design_power
            ),
        ))
    if len(frozenset(cases)) != len(cases):
        raise ValueError("G4 suite cases must be unique")
    anchor = next(
        entry for entry in entries
        if entry.protocol_id == config.anchor_protocol_id
    )
    if anchor.case_name != "case30":
        raise ValueError("formal G4 suite anchor must be case30")
    body = {
        "config": config.to_record(),
        "protocols": [entry.to_record() for entry in entries],
        "total_unique_factor_count": sum(
            entry.unique_factor_count for entry in entries
        ),
        "maximum_oos_ac_request_count": sum(
            entry.maximum_oos_ac_request_count for entry in entries
        ),
        "declared_serial_hard_wall_upper_bound_seconds": sum(
            entry.declared_hard_wall_upper_bound_seconds for entry in entries
        ),
    }
    return G4SuitePlan(
        config=config,
        protocols=tuple(entries),
        total_unique_factor_count=body["total_unique_factor_count"],
        maximum_oos_ac_request_count=body["maximum_oos_ac_request_count"],
        declared_serial_hard_wall_upper_bound_seconds=body[
            "declared_serial_hard_wall_upper_bound_seconds"
        ],
        fingerprint=_fingerprint(body),
    )


@dataclass(frozen=True)
class G4SuiteAssessment:
    suite_id: str
    suite_fingerprint: str
    status: str
    decision_rule: str
    required_pass_count: int
    anchor_protocol_id: str
    anchor_pass: bool
    pass_protocol_ids: tuple[str, ...]
    no_benefit_protocol_ids: tuple[str, ...]
    partial_protocol_ids: tuple[str, ...]
    missing_protocol_ids: tuple[str, ...]
    ineligible_protocol_ids: tuple[str, ...]
    observations: tuple[G4ArtifactObservation, ...]
    conclusion: str

    def to_record(self) -> dict[str, object]:
        return {
            "suite_id": self.suite_id,
            "suite_fingerprint": self.suite_fingerprint,
            "status": self.status,
            "decision_rule": self.decision_rule,
            "required_pass_count": self.required_pass_count,
            "anchor_protocol_id": self.anchor_protocol_id,
            "anchor_pass": self.anchor_pass,
            "pass_protocol_ids": list(self.pass_protocol_ids),
            "no_benefit_protocol_ids": list(self.no_benefit_protocol_ids),
            "partial_protocol_ids": list(self.partial_protocol_ids),
            "missing_protocol_ids": list(self.missing_protocol_ids),
            "ineligible_protocol_ids": list(self.ineligible_protocol_ids),
            "observations": [item.to_record() for item in self.observations],
            "conclusion": self.conclusion,
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n"


def analyze_g4_suite(
    plan: G4SuitePlan,
    observations: Sequence[G4ArtifactObservation],
) -> G4SuiteAssessment:
    observed = tuple(observations)
    expected_ids = tuple(entry.protocol_id for entry in plan.protocols)
    observed_ids = tuple(item.protocol_id for item in observed)
    if len(frozenset(observed_ids)) != len(observed_ids):
        raise ValueError("G4 suite observations contain duplicate protocols")
    unknown = set(observed_ids) - set(expected_ids)
    if unknown:
        raise ValueError(f"G4 suite observations contain unknown protocols: {unknown}")
    by_id = {item.protocol_id: item for item in observed}
    plan_by_id = {item.protocol_id: item for item in plan.protocols}
    missing = tuple(value for value in expected_ids if value not in by_id)
    ineligible = tuple(
        value for value in expected_ids
        if value in by_id
        and (
            not by_id[value].eligible
            or by_id[value].plan_fingerprint
            != plan_by_id[value].plan_fingerprint
        )
    )
    trusted_ids = frozenset(expected_ids) - frozenset((*missing, *ineligible))
    partial = tuple(
        value for value in expected_ids
        if value in trusted_ids
        and by_id[value].artifact_status == "PARTIAL"
    )
    passed = tuple(
        value for value in expected_ids
        if value in trusted_ids
        and by_id[value].artifact_status == "PASS"
    )
    no_benefit = tuple(
        value for value in expected_ids
        if value in trusted_ids
        and by_id[value].artifact_status == "NO_DRO_BENEFIT"
    )
    unclassified = tuple(
        value for value in expected_ids
        if value in trusted_ids
        and by_id[value].artifact_status
        not in {"PASS", "NO_DRO_BENEFIT", "PARTIAL"}
    )
    partial = tuple(dict.fromkeys((*partial, *unclassified)))
    complete = not missing and not ineligible and not partial
    anchor_pass = plan.config.anchor_protocol_id in passed
    if not complete:
        status = "PARTIAL"
        conclusion = "incomplete_or_ineligible_protocol_evidence"
    elif anchor_pass and len(passed) >= plan.config.required_pass_count:
        status = "PASS"
        conclusion = "strict_majority_and_case30_anchor_pass"
    else:
        status = "NO_DRO_BENEFIT"
        conclusion = "cross_instance_dro_benefit_not_established"
    return G4SuiteAssessment(
        suite_id=plan.config.suite_id,
        suite_fingerprint=plan.fingerprint,
        status=status,
        decision_rule=plan.config.decision_rule,
        required_pass_count=plan.config.required_pass_count,
        anchor_protocol_id=plan.config.anchor_protocol_id,
        anchor_pass=anchor_pass,
        pass_protocol_ids=passed,
        no_benefit_protocol_ids=no_benefit,
        partial_protocol_ids=partial,
        missing_protocol_ids=missing,
        ineligible_protocol_ids=ineligible,
        observations=tuple(
            by_id[value] for value in expected_ids if value in by_id
        ),
        conclusion=conclusion,
    )


def assess_g4_suite_artifacts(
    plan: G4SuitePlan,
    *,
    project_root: str | Path = ".",
) -> G4SuiteAssessment:
    root = Path(project_root).resolve()
    observations = tuple(
        observe_g4_artifact(
            _rebuild_protocol_plan(entry, root),
            _resolve_project_path(entry.expected_raw_artifact_path, root),
            scenario_manifest_path=_resolve_project_path(
                entry.expected_scenario_manifest_path,
                root,
            ),
        )
        for entry in plan.protocols
    )
    return analyze_g4_suite(plan, observations)


def render_g4_suite_report(result: G4SuiteAssessment) -> str:
    lines = [
        "# PGLib G4 Cross-Instance Assessment",
        "",
        f"- status: `{result.status}`",
        f"- suite: `{result.suite_id}`",
        f"- suite fingerprint: `{result.suite_fingerprint}`",
        f"- decision rule: `{result.decision_rule}`",
        f"- required pass count: `{result.required_pass_count}`",
        f"- anchor: `{result.anchor_protocol_id}`",
        f"- anchor pass: `{result.anchor_pass}`",
        f"- conclusion: `{result.conclusion}`",
        "",
        "| protocol | eligible | status | radius | tap | errors |",
        "| --- | --- | --- | ---: | --- | --- |",
    ]
    for observation in result.observations:
        lines.append(
            "| {protocol} | {eligible} | {status} | {radius} | `{tap}` | {errors} |".format(
                protocol=observation.protocol_id,
                eligible=observation.eligible,
                status=observation.artifact_status,
                radius=(
                    observation.selected_total_variation_radius
                    if observation.selected_total_variation_radius is not None
                    else "N/A"
                ),
                tap=observation.selected_tap_vector,
                errors=(
                    ", ".join(observation.audit_errors)
                    if observation.audit_errors else "none"
                ),
            )
        )
    if result.missing_protocol_ids:
        lines.extend((
            "",
            "- missing protocols: " + ", ".join(result.missing_protocol_ids),
        ))
    return "\n".join(lines) + "\n"


def load_g4_suite_config(path: str | Path) -> G4SuiteConfig:
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G4 suite spec must be readable JSON") from exc
    if not isinstance(record, dict):
        raise ValueError("G4 suite spec must be a JSON object")
    return G4SuiteConfig.from_record(record)


def _rebuild_protocol_plan(
    entry: G4SuitePlanEntry,
    root: Path,
):
    registration = _load_registration(
        _resolve_project_path(entry.registration_path, root)
    )
    config = _load_protocol_config(
        _resolve_project_path(registration.spec_path, root)
    )
    plan = build_g4_protocol_plan(config, project_root=root)
    validate_g4_registration(registration, plan)
    if plan.fingerprint != entry.plan_fingerprint:
        raise ValueError("G4 suite protocol changed after suite planning")
    return plan


def _load_registration(path: Path) -> G4ProtocolRegistration:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G4 suite registration must be readable JSON") from exc
    return G4ProtocolRegistration.from_record(record)


def _load_protocol_config(path: Path) -> G4ProtocolConfig:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G4 suite protocol spec must be readable JSON") from exc
    return G4ProtocolConfig.from_record(record)


def _common_protocol_signature(config: G4ProtocolConfig) -> str:
    return _fingerprint({
        key: value for key, value in config.to_record().items()
        if key not in _CASE_VARYING_CONFIG_KEYS
    })


def _resolve_project_path(value: str | Path, root: Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def _fingerprint(record: Mapping[str, object]) -> str:
    payload = json.dumps(
        record,
        allow_nan=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
