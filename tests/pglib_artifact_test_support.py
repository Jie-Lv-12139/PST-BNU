from pst_decomp.pglib_publication_benchmark import (
    PGLibPublicationBenchmarkResult,
    PGLibPublicationComparatorRow,
)
from pst_decomp.pglib_truth_audit import PGLibACTapAuditRow, PGLibACTruthAudit


TRUTH_AUDIT_DERIVED_FIELDS = frozenset({
    "coverage_status",
    "objective_gap_closed",
    "tap_identity_certified",
    "surviving_tap_vectors",
    "eliminated_tap_vectors",
    "winner_dominance_margin",
    "winner_self_gap",
})


def benchmark_result_from_record(raw):
    rows = tuple(
        PGLibPublicationComparatorRow(
            **{
                **row,
                "tap_vector": tuple(row["tap_vector"]),
                "cuts_by_family": tuple(row["cuts_by_family"].items()),
            }
        )
        for row in raw["rows"]
    )
    truth_tap_vector = raw["truth_tap_vector"]
    truth_audit_raw = raw.get("truth_tap_audit")
    truth_audit_constructor = (
        {
            key: value
            for key, value in truth_audit_raw.items()
            if key not in TRUTH_AUDIT_DERIVED_FIELDS
        }
        if truth_audit_raw is not None
        else None
    )
    truth_audit = (
        PGLibACTruthAudit(
            **{
                **truth_audit_constructor,
                "best_feasible_tap_vector": tuple(
                    truth_audit_raw["best_feasible_tap_vector"]
                ),
                "certified_truth_tap_vector": (
                    tuple(truth_audit_raw["certified_truth_tap_vector"])
                    if truth_audit_raw["certified_truth_tap_vector"] is not None
                    else None
                ),
                "tap_rows": tuple(
                    PGLibACTapAuditRow(
                        **{**row, "tap_vector": tuple(row["tap_vector"])}
                    )
                    for row in truth_audit_raw["tap_rows"]
                ),
            }
        )
        if truth_audit_raw is not None
        else None
    )
    if truth_audit is not None:
        regenerated_audit = truth_audit.to_record()
        for key in TRUTH_AUDIT_DERIVED_FIELDS & truth_audit_raw.keys():
            if truth_audit_raw[key] != regenerated_audit[key]:
                raise ValueError(f"truth audit derived field mismatch: {key}")
    return PGLibPublicationBenchmarkResult(
        status=raw["status"],
        case=raw["case"],
        dataset_version=raw["dataset_version"],
        source_sha256=raw["source_sha256"],
        source_repository=raw["source_repository"],
        source_license=raw["source_license"],
        pst_count=raw["pst_count"],
        pst_branch_indices=tuple(raw["pst_branch_indices"]),
        pst_endpoints=tuple(tuple(value) for value in raw["pst_endpoints"]),
        pst_on_cycle=raw["pst_on_cycle"],
        tap_domains=tuple(tuple(value) for value in raw["tap_domains"]),
        tap_steps_deg=tuple(raw["tap_steps_deg"]),
        direct_tap_cost=raw["direct_tap_cost"],
        placement_rule=raw["placement_rule"],
        placement_information_scope=raw["placement_information_scope"],
        placement_scores=tuple(
            (value["branch_index"], value["loading_ratio"])
            for value in raw["placement_scores"]
        ),
        truth_tap_vector=(
            tuple(truth_tap_vector) if truth_tap_vector is not None else None
        ),
        truth_objective=raw["truth_objective"],
        rows=rows,
        run_configuration=tuple(raw.get("run_configuration", {}).items()),
        truth_tap_audit=truth_audit,
    )
