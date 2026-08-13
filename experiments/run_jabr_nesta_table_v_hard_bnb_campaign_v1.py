#!/usr/bin/env python3
"""Execute/resume the frozen long-wall Jabr hard B&B campaign."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREREGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_hard_bnb_campaign_v1_preregistration.json"
)
GROUP_RUNNER = ROOT / "experiments/run_jabr_nesta_table_v_hard_bnb_group_v1.py"
RESULTS = ROOT / "results/experiments"
OUTPUT = RESULTS / "jabr_nesta_table_v_hard_bnb_campaign_v1.json"
MARKDOWN = OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _group_output(group_id: str) -> Path:
    return RESULTS / f"jabr_nesta_table_v_hard_bnb_campaign_v1_{group_id}.json"


def _prior_evidence(registration: dict) -> tuple[list[dict], float]:
    records = []
    total = 0.0
    for row in registration["prior_wall_evidence"]:
        path = ROOT / row["path"]
        digest = _sha256(path)
        if digest != row["sha256"]:
            raise ValueError(f"prior evidence drifted: {row['path']}")
        payload = json.loads(path.read_text(encoding="utf-8"))
        actual = float(payload[row["wall_field"]])
        if abs(actual - float(row["expected_wall_seconds"])) > 1e-6:
            raise ValueError(f"prior wall time drifted: {row['path']}")
        records.append({**row, "verified_sha256": digest, "verified_wall_seconds": actual})
        total += actual
    return records, total


def _should_stop(total_seconds: float, target_seconds: float) -> bool:
    return total_seconds >= target_seconds


def _validate_group(record: dict, group: dict, registration_digest: str) -> None:
    if record["group_id"] != group["group_id"]:
        raise ValueError("group output identity mismatch")
    if record["case_key"] != group["case_key"] or record["method"] != group["method"]:
        raise ValueError("group output treatment mismatch")
    if record["input_hashes"]["preregistration"] != registration_digest:
        raise ValueError("group output preregistration mismatch")
    if sorted(row["core_budget"] for row in record["treatments"]) != [1, 4, 8]:
        raise ValueError("group output lacks the complete 1/4/8-core product")


def _render(record: dict, digest: str) -> str:
    lines = [
        "# Jabr Table-V long-wall hard B&B campaign v1",
        "",
        f"Status: **{record['status']}**",
        f"Cumulative evidenced experiment wall: {record['total_evidenced_experiment_wall_seconds']:.6g} s ({record['total_evidenced_experiment_wall_hours']:.6g} h)",
        f"New long-campaign group wall: {record['new_campaign_group_wall_seconds']:.6g} s",
        "",
        "The prior 4-PST case14 probe appears only in the non-overlapping runtime ledger; it is not pooled into the Jabr method comparison.",
        "",
        "| Group | Case | Method | Group wall (s) | 1-core LB | 4-core LB | 8-core LB | 1/4/8 certified AC gap (%) | Status |",
        "|---|---|---|---:|---:|---:|---:|---|---|",
    ]
    for group in record["completed_groups"]:
        rows = {row["core_budget"]: row for row in group["summary_rows"]}
        gaps = "/".join(
            "--" if rows[core]["certified_gap_to_independent_ac"] is None
            else f"{100.0 * rows[core]['certified_gap_to_independent_ac']:.5g}"
            for core in (1, 4, 8)
        )
        lines.append(
            "| {group} | {case} | {method} | {wall:.6g} | {lb1} | {lb4} | {lb8} | {gaps} | {status} |".format(
                group=group["group_id"],
                case=group["case_key"].removeprefix("nesta_"),
                method=("Method M MISOCP" if group["method"].startswith("METHOD_M") else "Exact AC-MIQCP"),
                wall=group["total_group_wall_seconds"],
                lb1=rows[1]["certified_lower_bound"],
                lb4=rows[4]["certified_lower_bound"],
                lb8=rows[8]["certified_lower_bound"],
                gaps=gaps,
                status=group["status"],
            )
        )
    lines.extend((
        "",
        "## Claim boundary",
        "",
        record["claim_boundary"],
        "",
        f"JSON SHA-256: {digest}",
        "",
    ))
    return "\n".join(lines)


def main() -> int:
    if OUTPUT.exists() or MARKDOWN.exists():
        raise FileExistsError("refusing to overwrite formal hard B&B campaign evidence")
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration.get("status") != "FROZEN_BEFORE_FORMAL_EXECUTION":
        raise ValueError("campaign preregistration is not frozen")
    for relative, expected in registration["source_hashes"].items():
        if _sha256(ROOT / relative) != expected:
            raise ValueError(f"frozen source drifted: {relative}")
    registration_digest = _sha256(PREREGISTRATION)
    prior, prior_total = _prior_evidence(registration)
    target = float(registration["stop_rule"]["minimum_total_evidenced_wall_seconds"])
    cumulative = prior_total
    completed = []
    for index, group in enumerate(registration["group_order"], start=1):
        if _should_stop(cumulative, target):
            break
        output = _group_output(group["group_id"])
        if output.exists():
            source = "RESUMED_EXISTING_FORMAL_GROUP_OUTPUT"
        else:
            source = "FRESH_FORMAL_EXECUTION"
            command = (
                sys.executable,
                str(GROUP_RUNNER),
                "--group-id",
                group["group_id"],
                "--output",
                str(output),
            )
            print(json.dumps({
                "event": "group_started",
                "index": index,
                "group_count": len(registration["group_order"]),
                "group_id": group["group_id"],
                "cumulative_wall_seconds_before_group": cumulative,
                "target_wall_seconds": target,
                "command": command,
            }, sort_keys=True), flush=True)
            completed_process = subprocess.run(
                command, cwd=ROOT, env=os.environ.copy(), check=False
            )
            if not output.exists():
                raise RuntimeError(
                    f"group runner returned {completed_process.returncode} without output"
                )
        record = json.loads(output.read_text(encoding="utf-8"))
        _validate_group(record, group, registration_digest)
        wall = float(record["total_group_wall_seconds"])
        cumulative += wall
        completed.append({
            "group_id": group["group_id"],
            "case_key": group["case_key"],
            "method": group["method"],
            "status": record["status"],
            "source": source,
            "path": str(output.relative_to(ROOT)),
            "sha256": _sha256(output),
            "total_group_wall_seconds": wall,
            "summary_rows": record["comparisons"],
            "checks": record["checks"],
        })
        print(json.dumps({
            "event": "group_collected",
            "group_id": group["group_id"],
            "status": record["status"],
            "group_wall_seconds": wall,
            "cumulative_wall_seconds": cumulative,
            "target_reached": _should_stop(cumulative, target),
        }, sort_keys=True), flush=True)

    target_reached = _should_stop(cumulative, target)
    checks = {
        "minimum_ten_hours_evidenced": target_reached,
        "prior_evidence_hashes_verified": True,
        "complete_three_core_groups_only": all(
            sorted(row["core_budget"] for row in group["summary_rows"]) == [1, 4, 8]
            for group in completed
        ),
        "all_completed_group_checks_pass": all(
            all(group["checks"].values()) for group in completed
        ),
        "at_least_one_new_long_group": bool(completed),
    }
    record = {
        "schema_version": "jabr_nesta_table_v_hard_bnb_campaign_v1",
        "status": (
            "PASS_TEN_HOUR_EVIDENCE_CAMPAIGN"
            if all(checks.values())
            else "PARTIAL_TEN_HOUR_EVIDENCE_CAMPAIGN"
        ),
        "preregistration": {
            "path": str(PREREGISTRATION.relative_to(ROOT)),
            "sha256": registration_digest,
        },
        "prior_wall_evidence": prior,
        "prior_evidenced_wall_seconds": prior_total,
        "completed_groups": completed,
        "skipped_after_stop_groups": [
            group["group_id"]
            for group in registration["group_order"][len(completed):]
        ],
        "new_campaign_group_wall_seconds": sum(
            group["total_group_wall_seconds"] for group in completed
        ),
        "total_evidenced_experiment_wall_seconds": cumulative,
        "total_evidenced_experiment_wall_hours": cumulative / 3600.0,
        "checks": checks,
        "claim_boundary": (
            "The long campaign is a deterministic, one-host, one-replicate certificate/robustness probe. "
            "It supports factual statements about returned bounds, gaps, selectors, AC residuals and runtimes; "
            "it does not establish statistical parallel speedup or merge the no-PST Jabr scope with the 4-PST case14 scope."
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(OUTPUT)
    MARKDOWN.write_text(_render(record, digest), encoding="utf-8")
    print(json.dumps({
        "event": "campaign_finished",
        "status": record["status"],
        "completed_group_count": len(completed),
        "total_evidenced_experiment_wall_seconds": cumulative,
        "total_evidenced_experiment_wall_hours": cumulative / 3600.0,
        "output": str(OUTPUT),
        "sha256": digest,
    }, indent=2, sort_keys=True), flush=True)
    return 0 if record["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
