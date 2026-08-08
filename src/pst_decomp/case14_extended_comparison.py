from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import platform
import subprocess
import sys
from pathlib import Path

from .case14_congestion_protocol import build_case14_study
from .matpower_uncertainty import build_load_scenario_set_from_bus_factors


ROOT = Path(__file__).resolve().parents[2]
PREREGISTRATION = ROOT / "experiments/case14_jabr_extended_comparison_preregistration_v1.json"


def load_extended_study():
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != (
        "FROZEN_BEFORE_JABR_ADAPTATION_IMPLEMENTATION_OR_EXTENDED_EXECUTION"
    ):
        raise ValueError("case14 Jabr extension registration is inactive")
    frozen = registration["frozen_inputs"]
    for path_key, sha_key in (
        ("network_path", "network_sha256"),
        ("scenario_path", "scenario_sha256"),
        ("prior_comparison_path", "prior_comparison_sha256"),
    ):
        if sha256(ROOT / frozen[path_key]) != frozen[sha_key]:
            raise ValueError(f"registered extended-comparison source drifted: {frozen[path_key]}")
    scenario = json.loads((ROOT / frozen["scenario_path"]).read_text(encoding="utf-8"))
    study = build_case14_study(tuple(registration["pst"]["branch_indices"]))
    scenario_set = build_load_scenario_set_from_bus_factors(
        study,
        role="INTEGRATION",
        scenario_names=(scenario["scenario_name"],),
        bus_load_multiplier_rows=(scenario["bus_load_multipliers"],),
        nominal_probabilities=(1.0,),
        generator_name="case14_jabr_extended_comparison_v1",
        generator_configuration={
            "source_scenario_sha256": frozen["scenario_sha256"],
            "power_factor_rule": "same_bus_multiplier_for_pd_and_qd",
            "non_load_network_data": "unchanged",
        },
    )
    scenario_study, = scenario_set.studies
    if (
        scenario_study.network.source_sha256 != frozen["network_sha256"]
        or scenario_study.selector_layout.block_sizes != (13, 13, 13, 13)
        or scenario_study.tap_vector_count != 28561
        or scenario_study.tap_cost((0, 0, 0, 0)) != 0.0
    ):
        raise ValueError("extended comparison physical identity drifted")
    return registration, scenario_study, scenario_set


def environment_record():
    return {
        "git_commit": _git("rev-parse", "HEAD"),
        "git_branch": _git("branch", "--show-current"),
        "tracked_worktree_dirty": bool(
            _git("status", "--porcelain", "--untracked-files=no")
        ),
        "python": sys.version,
        "platform": platform.platform(),
    }


def json_safe(value):
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utc_now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _git(*args):
    return subprocess.run(
        ("git", *args),
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
