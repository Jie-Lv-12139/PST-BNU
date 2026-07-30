#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np

from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT / "experiments/pst_cycle_identifiability_audit_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT / "results/validation/pst_cycle_identifiability_audit.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _extract(payload, path):
    value = payload
    for key in path:
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def _cycle_projection(network, branches: tuple[int, ...]) -> np.ndarray:
    active = tuple(
        index
        for index, branch in enumerate(network.branches)
        if branch.status > 0
    )
    active_position = {branch: index for index, branch in enumerate(active)}
    if any(branch not in active_position for branch in branches):
        raise ValueError("identifiability audit selected an inactive branch")
    bus_ids = tuple(bus.bus_id for bus in network.buses)
    bus_position = {bus_id: index for index, bus_id in enumerate(bus_ids)}
    incidence = np.zeros((len(bus_ids), len(active)), dtype=float)
    for column, branch_index in enumerate(active):
        branch = network.branches[branch_index]
        incidence[bus_position[branch.from_bus], column] = 1.0
        incidence[bus_position[branch.to_bus], column] = -1.0
    projection = (
        np.eye(len(active))
        - incidence.T
        @ np.linalg.pinv(incidence @ incidence.T)
        @ incidence
    )
    return projection[
        :,
        tuple(active_position[branch] for branch in branches),
    ]


def _expanded_domains(
    value,
    count: int,
    mode: str,
) -> tuple[tuple[int, ...], ...]:
    if mode == "per_device":
        domains = tuple(tuple(int(tap) for tap in row) for row in value)
    elif mode == "repeat":
        block = tuple(int(tap) for tap in value)
        domains = tuple(block for _ in range(count))
    else:
        raise ValueError(f"unknown domain mode: {mode}")
    if len(domains) != count or any(not block for block in domains):
        raise ValueError("identifiability domain width drifted")
    return domains


def _expanded_steps(
    value,
    count: int,
    mode: str,
) -> tuple[float, ...]:
    if mode == "per_device":
        steps = tuple(float(step) for step in value)
    elif mode == "repeat":
        steps = tuple(float(value) for _ in range(count))
    else:
        raise ValueError(f"unknown step mode: {mode}")
    if (
        len(steps) != count
        or any(not math.isfinite(step) or step <= 0.0 for step in steps)
    ):
        raise ValueError("identifiability step width drifted")
    return steps


def _canonical_equivalent(
    projection: np.ndarray,
    raw_tap: tuple[int, ...],
    domains: tuple[tuple[int, ...], ...],
    steps: tuple[float, ...],
    tolerance: float,
) -> tuple[tuple[int, ...], int, float]:
    raw_degrees = np.asarray(raw_tap, dtype=float) * np.asarray(
        steps,
        dtype=float,
    )
    raw_effect = projection @ raw_degrees
    equivalent: list[tuple[int, ...]] = []
    maximum_residual = 0.0
    for candidate in itertools.product(*domains):
        candidate_degrees = np.asarray(candidate, dtype=float) * np.asarray(
            steps,
            dtype=float,
        )
        residual = float(
            np.max(np.abs(projection @ candidate_degrees - raw_effect))
        )
        if residual <= tolerance:
            equivalent.append(tuple(int(value) for value in candidate))
            maximum_residual = max(maximum_residual, residual)
    if not equivalent:
        raise ValueError("raw tap is not equivalent to itself")

    def key(tap: tuple[int, ...]):
        degrees = tuple(
            abs(float(value) * step)
            for value, step in zip(tap, steps)
        )
        return (
            max(degrees),
            sum(degrees),
            sum(int(value != 0) for value in tap),
            tap,
        )

    return min(equivalent, key=key), len(equivalent), maximum_residual


def _audit_row(
    specification: dict[str, object],
    tolerance: float,
    far_threshold_degrees: float,
) -> dict[str, object]:
    source_path = ROOT / specification["source"]["path"]
    source = json.loads(source_path.read_text(encoding="utf-8"))
    branches = tuple(
        int(value)
        for value in _extract(source, specification["branches_path"])
    )
    tap = tuple(
        int(value)
        for value in _extract(source, specification["tap_path"])
    )
    count = len(branches)
    domains = _expanded_domains(
        _extract(source, specification["domains_path"]),
        count,
        specification["domain_mode"],
    )
    steps = _expanded_steps(
        _extract(source, specification["steps_path"]),
        count,
        specification["step_mode"],
    )
    if len(tap) != count or any(
        value not in domain for value, domain in zip(tap, domains)
    ):
        raise ValueError(
            f"selected tap drifted for {specification['label']}"
        )
    network = load_pglib_case(ROOT / specification["network"]["path"])
    projection = _cycle_projection(network, branches)
    singular_values = np.linalg.svd(projection, compute_uv=False)
    positive = tuple(
        float(value) for value in singular_values if value > tolerance
    )
    rank = int(np.linalg.matrix_rank(projection, tol=tolerance))
    canonical, equivalent_count, max_equivalence_residual = (
        _canonical_equivalent(
            projection,
            tap,
            domains,
            steps,
            tolerance,
        )
    )
    raw_degrees = tuple(
        float(value) * step for value, step in zip(tap, steps)
    )
    canonical_degrees = tuple(
        float(value) * step
        for value, step in zip(canonical, steps)
    )
    raw_maximum = max(abs(value) for value in raw_degrees)
    canonical_maximum = max(abs(value) for value in canonical_degrees)
    return {
        "label": specification["label"],
        "claim_role": specification["claim_role"],
        "network_case": network.name,
        "source": specification["source"],
        "pst_branch_indices": list(branches),
        "pst_branch_endpoints": [
            [
                network.branches[branch].from_bus,
                network.branches[branch].to_bus,
            ]
            for branch in branches
        ],
        "selector_device_count": count,
        "cycle_projection_rank": rank,
        "rank_deficiency": count - rank,
        "cycle_projection_minimum_positive_singular_value": min(
            positive,
            default=0.0,
        ),
        "tap_domains": [list(domain) for domain in domains],
        "tap_steps_degrees": list(steps),
        "selected_raw_tap": list(tap),
        "selected_raw_degrees": list(raw_degrees),
        "selected_raw_maximum_absolute_degrees": raw_maximum,
        "equivalent_discrete_tap_count": equivalent_count,
        "canonical_tap": list(canonical),
        "canonical_degrees": list(canonical_degrees),
        "canonical_maximum_absolute_degrees": canonical_maximum,
        "canonical_active_device_count": sum(
            int(value != 0) for value in canonical
        ),
        "maximum_equivalence_residual_degrees": max_equivalence_residual,
        "raw_far_by_coordinate": (
            raw_maximum >= far_threshold_degrees
        ),
        "canonical_far_in_cycle_space": (
            canonical_maximum >= far_threshold_degrees
        ),
        "coordinate_far_is_gauge_artifact": (
            raw_maximum >= far_threshold_degrees
            and canonical_maximum < far_threshold_degrees
        ),
        "independent_pst_effects": rank == count,
        "posthoc_equivalence_candidates_checked": math.prod(
            len(domain) for domain in domains
        ),
    }


def _bridge_candidates(
    record: dict[str, object],
    tolerance: float,
) -> list[dict[str, object]]:
    network_path = ROOT / record["source_network_path"]
    network = load_pglib_case(network_path)
    branches = tuple(record["pst_branch_indices"])
    canonical = tuple(record["canonical_tap"])
    candidates = []
    for index, tap in enumerate(canonical):
        if tap != 0:
            continue
        reduced_branches = branches[:index] + branches[index + 1 :]
        reduced_tap = canonical[:index] + canonical[index + 1 :]
        projection = _cycle_projection(network, reduced_branches)
        rank = int(np.linalg.matrix_rank(projection, tol=tolerance))
        candidates.append({
            "removed_device_index": index,
            "removed_branch_index": branches[index],
            "pst_branch_indices": list(reduced_branches),
            "tap_vector": list(reduced_tap),
            "cycle_projection_rank": rank,
            "selector_device_count": len(reduced_branches),
            "full_rank": rank == len(reduced_branches),
        })
    return candidates


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "Post-hoc cycle-space identifiability audit for reported PST "
            "placements and selected taps."
        )
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(
            f"refusing to overwrite identifiability audit: {output}"
        )

    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_AUDIT":
        raise ValueError("identifiability audit is not frozen")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"identifiability source drifted: {source['path']}"
            )
    tolerance = float(registration["audit_rule"]["projection_tolerance"])
    far_threshold = float(
        registration["audit_rule"]["far_threshold_degrees"]
    )
    records = [
        _audit_row(specification, tolerance, far_threshold)
        for specification in registration["evidence_rows"]
    ]
    network_by_label = {
        specification["label"]: specification["network"]["path"]
        for specification in registration["evidence_rows"]
    }
    for record in records:
        record["source_network_path"] = network_by_label[record["label"]]

    restoration = next(
        record
        for record in records
        if record["label"] == "case14_restoration_m"
    )
    bridge_candidates = _bridge_candidates(restoration, tolerance)
    for record in records:
        record.pop("source_network_path")
    rank_deficient = [
        record["label"]
        for record in records
        if not record["independent_pst_effects"]
    ]
    gauge_far = [
        record["label"]
        for record in records
        if record["coordinate_far_is_gauge_artifact"]
    ]
    full_rank = [
        record["label"]
        for record in records
        if record["independent_pst_effects"]
    ]
    result = {
        "schema_version": "pst_cycle_identifiability_audit_v1",
        "status": "PASS_IDENTIFIABILITY_AUDIT",
        "claim_scope": registration["claim_scope"],
        "audit_rule": registration["audit_rule"],
        "records": records,
        "findings": {
            "rank_deficient_labels": rank_deficient,
            "full_rank_labels": full_rank,
            "coordinate_far_gauge_artifact_labels": gauge_far,
            "case14_restoration_full_rank_bridge_candidates": (
                bridge_candidates
            ),
            "master_or_oracle_called": False,
            "formal_domain_materialized": False,
        },
        "required_claim_corrections": {
            "device_count": (
                "Report selector-device count separately from independent "
                "cycle-space rank."
            ),
            "far_tap": (
                "A far-tap statement must use the canonical cycle-space "
                "representative, not only the largest raw coordinate."
            ),
            "nonenumeration": (
                "Retain raw selector access accounting, but disclose gauge "
                "redundancy when the Cartesian denominator contains "
                "physically equivalent tap vectors."
            ),
        },
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(output.relative_to(ROOT)),
        "rank_deficient_labels": rank_deficient,
        "coordinate_far_gauge_artifact_labels": gauge_far,
        "bridge_candidates": bridge_candidates,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
