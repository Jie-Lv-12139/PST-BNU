from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from pst_decomp.pglib_g3_campaign import (
    G3_REQUIRED_COMPARATORS,
    G3CampaignConfig,
    PGLibG3CampaignReport,
    analyze_g3_campaign,
    assess_g3_suite,
    build_g3_campaign_plan,
    observe_g3_artifact,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = Path("results/experiments/g3_campaigns")
_SUITE_ID = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite-spec", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--plan-only", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    suite = _load_suite(_absolute_from_project(args.suite_spec))
    if args.plan_only:
        print(json.dumps(suite, indent=2, sort_keys=True) + "\n", end="")
        return

    output_root = _absolute_from_project(args.output_root)
    reports = []
    outcomes = []
    environments = []
    for campaign in suite["campaigns"]:
        path = output_root / campaign["campaign_id"] / "report.json"
        if not path.is_file():
            outcomes.append({
                **campaign,
                "report_path": str(path),
                "report_status": "MISSING",
                "instance_conclusion": "PARTIAL",
            })
            continue
        try:
            report = PGLibG3CampaignReport.from_record(
                json.loads(path.read_text(encoding="utf-8"))
            )
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise RuntimeError(f"invalid G3 campaign report: {path}") from exc
        if (
            report.campaign_id != campaign["campaign_id"]
            or report.plan_fingerprint != campaign["plan_fingerprint"]
        ):
            raise RuntimeError(f"G3 report does not match frozen suite: {path}")
        plan = _load_campaign_plan(campaign["spec_path"])
        state_path = output_root / campaign["campaign_id"] / "state.json"
        environment = _validate_campaign_state(
            state_path,
            plan=plan,
            report=report,
        )
        environments.append(_common_environment_record(environment))
        timed_runs = {
            run.run_id: run for run in plan.runs if run.phase == "TIMED"
        }
        try:
            reaudited_observations = tuple(
                observe_g3_artifact(
                    plan,
                    timed_runs[observation.run_id],
                    observation.artifact_path,
                    process_wall_seconds=observation.process_wall_seconds,
                    peak_memory_mb=observation.peak_memory_mb,
                )
                for observation in report.observations
            )
        except KeyError as exc:
            raise RuntimeError(f"G3 report contains an unknown run: {path}") from exc
        reaudited = analyze_g3_campaign(plan, reaudited_observations)
        if reaudited.to_record() != report.to_record():
            raise RuntimeError(f"G3 report does not match raw artifacts: {path}")
        reports.append(reaudited)
        outcomes.append({
            **campaign,
            "report_path": str(path),
            "state_path": str(state_path),
            "report_status": reaudited.status,
            "instance_conclusion": reaudited.instance_conclusion,
        })
    if environments and any(
        environment != environments[0] for environment in environments[1:]
    ):
        raise RuntimeError("G3 suite campaigns used different code environments")
    assessment = assess_g3_suite(
        reports,
        expected_campaign_ids=tuple(
            campaign["campaign_id"] for campaign in suite["campaigns"]
        ),
    )
    record = {
        "suite_id": suite["suite_id"],
        "suite_spec": suite,
        "campaign_outcomes": outcomes,
        "assessment": assessment.to_record(),
        "trans_g3_status": assessment.status,
    }
    suite_dir = output_root / suite["suite_id"]
    suite_dir.mkdir(parents=True, exist_ok=True)
    raw_path = suite_dir / "report.json"
    rendered_path = suite_dir / "report.md"
    raw_path.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    rendered_path.write_text(_render_suite(record), encoding="utf-8")
    print(raw_path)
    print(rendered_path)


def _load_suite(path: Path) -> dict[str, object]:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G3 suite spec must be readable JSON") from exc
    if not isinstance(record, dict):
        raise ValueError("G3 suite spec must be an object")
    expected_keys = {
        "campaigns",
        "decision_rule",
        "minimum_campaign_count",
        "proposed_method",
        "required_comparators",
        "suite_id",
    }
    if set(record) != expected_keys:
        raise ValueError("G3 suite spec fields do not match the frozen schema")
    if (
        not isinstance(record["suite_id"], str)
        or _SUITE_ID.fullmatch(record["suite_id"]) is None
        or record["decision_rule"]
        != "claim_aligned_strict_positive_instance_majority"
        or record["minimum_campaign_count"] != 3
        or record["proposed_method"] != "M"
        or record["required_comparators"] != list(G3_REQUIRED_COMPARATORS)
    ):
        raise ValueError("G3 suite decision protocol is invalid")
    campaigns = record["campaigns"]
    if not isinstance(campaigns, list) or len(campaigns) < 3:
        raise ValueError("G3 suite requires at least three campaigns")
    normalized = []
    protocols = []
    for item in campaigns:
        if not isinstance(item, dict) or set(item) != {
            "campaign_id",
            "plan_fingerprint",
            "spec_path",
        }:
            raise ValueError("G3 suite campaign entry is invalid")
        spec_path = _inside_project(item["spec_path"])
        plan = _load_campaign_plan(spec_path)
        config = plan.config
        if (
            item["campaign_id"] != config.campaign_id
            or item["plan_fingerprint"] != plan.fingerprint
        ):
            raise ValueError("G3 suite campaign fingerprint mismatch")
        normalized.append({
            "campaign_id": config.campaign_id,
            "case_name": config.case_name,
            "plan_fingerprint": plan.fingerprint,
            "spec_path": str(spec_path.relative_to(PROJECT_ROOT)),
            "run_count": len(plan.runs),
            "timed_run_count": sum(run.phase == "TIMED" for run in plan.runs),
        })
        protocols.append(_suite_protocol_record(config))
    identifiers = tuple(item["campaign_id"] for item in normalized)
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("G3 suite campaign ids must be unique")
    case_names = tuple(item["case_name"] for item in normalized)
    if len(set(case_names)) != len(case_names):
        raise ValueError("G3 suite cases must be unique")
    if any(protocol != protocols[0] for protocol in protocols[1:]):
        raise ValueError("G3 suite campaigns must share one comparison protocol")
    return {
        **record,
        "campaigns": normalized,
        "required_positive_count": len(normalized) // 2 + 1,
    }


def _render_suite(record) -> str:
    assessment = record["assessment"]
    lines = [
        "# PGLib G3 Suite",
        "",
        f"Status: {record['trans_g3_status']}",
        "",
        "| Campaign | Report status | Instance conclusion |",
        "| --- | --- | --- |",
    ]
    for outcome in record["campaign_outcomes"]:
        lines.append(
            f"| {outcome['campaign_id']} | {outcome['report_status']} | "
            f"{outcome['instance_conclusion']} |"
        )
    lines.extend((
        "",
        f"Complete instances: {assessment['complete_instance_count']}",
        f"Positive instances: {assessment['positive_instance_count']}",
        f"Required positives: {assessment['required_positive_count']}",
        "",
        "PASS requires all frozen campaigns to be complete and a strict positive",
        "majority in which M beats direct B2 and every B3-B5 ablation under the",
        "claim-aligned metric rules. Missing or ineligible evidence is PARTIAL.",
    ))
    return "\n".join(lines) + "\n"


def _load_campaign_plan(path):
    spec_path = _inside_project(path)
    try:
        config = G3CampaignConfig.from_record(
            json.loads(spec_path.read_text(encoding="utf-8"))
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(f"invalid G3 campaign spec: {spec_path}") from exc
    return build_g3_campaign_plan(config)


def _validate_campaign_state(path, *, plan, report):
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"invalid G3 campaign state: {path}") from exc
    environment = state.get("environment")
    executions = state.get("executions")
    campaign_status = state.get("campaign_status")
    valid_campaign_statuses = {report.status}
    if report.status == "PARTIAL":
        valid_campaign_statuses.add("WARMUP_FAILED")
    if (
        state.get("plan") != plan.to_record()
        or not isinstance(environment, dict)
        or state.get("environment_fingerprint") != _fingerprint(environment)
        or not isinstance(executions, list)
        or campaign_status not in valid_campaign_statuses
        or state.get("instance_conclusion") != report.instance_conclusion
    ):
        raise RuntimeError(f"G3 campaign state does not match report: {path}")
    execution_ids = tuple(item.get("run_id") for item in executions)
    expected_ids = tuple(run.run_id for run in plan.runs)
    if report.status == "PASS" and (
        execution_ids != expected_ids
        or any(item.get("status") != "SUCCESS" for item in executions)
    ):
        raise RuntimeError(f"complete G3 report has an incomplete state: {path}")
    state_observations = tuple(
        item["observation"] for item in executions
        if item.get("observation") is not None
    )
    if state_observations != tuple(
        observation.to_record() for observation in report.observations
    ):
        raise RuntimeError(f"G3 state observations do not match report: {path}")
    return environment


def _common_environment_record(environment):
    record = dict(environment)
    tracked = record.get("tracked_input_sha256")
    if not isinstance(tracked, dict):
        raise RuntimeError("G3 environment lacks tracked input hashes")
    common_paths = {
        "experiments/run_pglib_g3_campaign.py",
        "experiments/run_pglib_small_case_matrix.py",
        "src/pst_decomp/pglib_g3_campaign.py",
    }
    common_hashes = {
        key: tracked.get(key) for key in sorted(common_paths)
    }
    if any(value is None for value in common_hashes.values()):
        raise RuntimeError("G3 environment lacks common code hashes")
    record["tracked_input_sha256"] = common_hashes
    return record


def _fingerprint(record):
    raw = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _suite_protocol_record(config):
    record = config.to_record()
    for key in ("campaign_id", "case_name", "method_order_seed"):
        record.pop(key)
    arguments = []
    skip_next = False
    excluded = {"--case", "--placement-reference-artifact"}
    for token in config.matrix_arguments:
        if skip_next:
            skip_next = False
            continue
        if token in excluded:
            skip_next = True
            continue
        if any(token.startswith(option + "=") for option in excluded):
            continue
        arguments.append(token)
    record["matrix_arguments"] = arguments
    return record


def _inside_project(path) -> Path:
    absolute = _absolute_from_project(path).resolve()
    try:
        absolute.relative_to(PROJECT_ROOT.resolve())
    except ValueError as exc:
        raise ValueError("G3 suite campaign specs must be inside the project") from exc
    return absolute


def _absolute_from_project(path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


if __name__ == "__main__":
    main()
