from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pst_decomp.pglib_g4_suite import (
    assess_g4_suite_artifacts,
    build_g4_suite_plan,
    load_g4_suite_config,
    render_g4_suite_report,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = Path("results/experiments/g4_suites")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite-spec", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--plan-only", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    config = load_g4_suite_config(_absolute_from_project(args.suite_spec))
    plan = build_g4_suite_plan(config, project_root=PROJECT_ROOT)
    if args.plan_only:
        print(plan.to_json(), end="")
        return

    assessment = assess_g4_suite_artifacts(plan, project_root=PROJECT_ROOT)
    record = {
        "plan": plan.to_record(),
        "assessment": assessment.to_record(),
        "trans_g4_status": assessment.status,
    }
    suite_dir = _absolute_from_project(args.output_root) / config.suite_id
    suite_dir.mkdir(parents=True, exist_ok=True)
    raw_path = suite_dir / "report.json"
    rendered_path = suite_dir / "report.md"
    raw_path.write_text(
        json.dumps(record, allow_nan=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    rendered_path.write_text(
        render_g4_suite_report(assessment),
        encoding="utf-8",
    )
    print(raw_path)
    print(rendered_path)


def _absolute_from_project(path: Path) -> Path:
    return path if path.is_absolute() else PROJECT_ROOT / path


if __name__ == "__main__":
    main()
