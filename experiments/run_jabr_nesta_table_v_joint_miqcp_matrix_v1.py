#!/usr/bin/env python3
"""Run the preregistered 13-case Jabr exact joint AC-MIQCP matrix."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT / "experiments/jabr_nesta_table_v_joint_miqcp_v1_preregistration.json"
)
CASE_RUNNER = ROOT / "experiments/run_jabr_nesta_table_v_joint_miqcp_case_v1.py"
RESULTS = ROOT / "results/experiments"
MATRIX_OUTPUT = RESULTS / "jabr_nesta_table_v_joint_miqcp_matrix_v1.json"
MATRIX_MARKDOWN = MATRIX_OUTPUT.with_suffix(".md")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _case_output(case_key: str) -> Path:
    label = case_key.removeprefix("nesta_")
    return RESULTS / f"jabr_nesta_table_v_{label}_joint_miqcp_v1.json"


def main() -> int:
    if MATRIX_OUTPUT.exists() or MATRIX_MARKDOWN.exists():
        raise FileExistsError("formal MIQCP matrix output already exists")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    records = []
    started = time.perf_counter()
    for index, case_key in enumerate(registration["case_order"], start=1):
        output = _case_output(case_key)
        if output.exists():
            record = json.loads(output.read_text(encoding="utf-8"))
            source = "RESUMED_EXISTING_FORMAL_CASE_OUTPUT"
            return_code = 0 if record["status"].startswith("PASS") else 2
        else:
            command = (
                sys.executable,
                str(CASE_RUNNER),
                "--case-key",
                case_key,
                "--output",
                str(output),
            )
            print(
                json.dumps({
                    "event": "case_started",
                    "index": index,
                    "count": len(registration["case_order"]),
                    "case": case_key,
                    "command": list(command),
                }, sort_keys=True),
                flush=True,
            )
            completed = subprocess.run(command, cwd=ROOT, check=False)
            return_code = completed.returncode
            if not output.exists():
                raise RuntimeError(
                    f"case runner returned {return_code} without output for {case_key}"
                )
            record = json.loads(output.read_text(encoding="utf-8"))
            source = "FRESH_FORMAL_EXECUTION"
        records.append({
            "case_key": case_key,
            "status": record["status"],
            "runner_return_code": return_code,
            "source": source,
            "path": str(output.relative_to(ROOT)),
            "sha256": _sha256(output),
            "miqcp_status": record["miqcp"]["status"],
            "objective": record["miqcp"]["objective"],
            "lower_bound": record["miqcp"]["lower_bound"],
            "gap_percent": (
                None
                if record["miqcp"]["relative_gap"] is None
                else 100.0 * record["miqcp"]["relative_gap"]
            ),
            "runtime_seconds": record["miqcp"]["runtime_seconds"],
            "node_count": record["miqcp"]["node_count"],
            "solution_count": record["miqcp"]["solution_count"],
            "independent_original_ac_verified": record["checks"][
                "independent_original_ac_verified"
            ],
        })
        print(
            json.dumps({
                "event": "case_finished",
                **records[-1],
            }, sort_keys=True),
            flush=True,
        )
    matrix = {
        "schema_version": "jabr_nesta_table_v_joint_miqcp_matrix_v1",
        "status": (
            "PASS_ALL_CASES_CLASSIFIED"
            if all(row["status"].startswith("PASS") for row in records)
            else "PARTIAL_MATRIX_CONTAINS_TIME_LIMIT_OR_UNVERIFIED_CASES"
        ),
        "registration": {
            "path": str(REGISTRATION.relative_to(ROOT)),
            "sha256": _sha256(REGISTRATION),
        },
        "case_runner": {
            "path": str(CASE_RUNNER.relative_to(ROOT)),
            "sha256": _sha256(CASE_RUNNER),
        },
        "case_count": len(records),
        "global_or_infeasible_pass_count": sum(
            row["status"].startswith("PASS") for row in records
        ),
        "partial_count": sum(
            not row["status"].startswith("PASS") for row in records
        ),
        "independent_ac_verified_incumbent_count": sum(
            row["independent_original_ac_verified"] for row in records
        ),
        "case_outputs": records,
        "matrix_wall_seconds": time.perf_counter() - started,
    }
    MATRIX_OUTPUT.write_text(
        json.dumps(matrix, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(MATRIX_OUTPUT)
    lines = [
        "# Jabr Table-V exact joint AC-MIQCP matrix v1",
        "",
        f"Status: **{matrix['status']}**",
        f"Matrix wall time: {matrix['matrix_wall_seconds']} s",
        "",
        "| Case | Status | Objective | Lower bound | Gap (%) | Nodes | Time (s) | Independent AC |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in records:
        lines.append(
            "| {case_key} | {status} | {objective} | {lower_bound} | "
            "{gap_percent} | {node_count} | {runtime_seconds} | {ac} |".format(
                **row,
                ac=(
                    "PASS"
                    if row["independent_original_ac_verified"]
                    else "NA/PARTIAL"
                ),
            )
        )
    lines.extend(("", f"JSON SHA-256: {digest}", ""))
    MATRIX_MARKDOWN.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "event": "matrix_finished",
        "status": matrix["status"],
        "output": str(MATRIX_OUTPUT),
        "sha256": digest,
        "matrix_wall_seconds": matrix["matrix_wall_seconds"],
    }, indent=2, sort_keys=True), flush=True)
    return 0 if matrix["status"].startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
