from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from pst_decomp.pglib_g3_campaign import (
    G3ArtifactObservation,
    G3CampaignConfig,
    analyze_g3_campaign,
    build_g3_campaign_plan,
    g3_matrix_command,
    observe_g3_artifact,
    render_g3_campaign_report,
)
from pst_decomp.pglib_small_case_matrix import publication_result_paths


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = Path("results/experiments/g3_campaigns")
_MACOS_PEAK = re.compile(r"^\s*(\d+)\s+maximum resident set size\s*$", re.M)
_GNU_PEAK = re.compile(
    r"Maximum resident set size \(kbytes\):\s*(\d+)",
)


@dataclass(frozen=True)
class _ProcessResult:
    status: str
    return_code: int | None
    wall_seconds: float
    peak_memory_mb: float | None
    stdout: str
    stderr: str


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--resume", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    spec_path = _absolute_from_project(args.spec)
    config = _load_config(spec_path)
    plan = build_g3_campaign_plan(config)
    if args.plan_only:
        print(plan.to_json(), end="")
        return

    environment = _environment_snapshot(spec_path, config=config)
    if environment["git_tracked_dirty"]:
        raise RuntimeError("formal G3 campaign requires a clean tracked worktree")
    if (
        environment["logical_cpu_count"] is None
        or environment["logical_cpu_count"] < config.comparison_core_budget
    ):
        raise RuntimeError("formal G3 campaign host has fewer CPUs than declared")
    output_root = _absolute_from_project(args.output_root)
    campaign_dir = output_root / config.campaign_id
    campaign_dir.mkdir(parents=True, exist_ok=True)
    plan_path = campaign_dir / "plan.json"
    state_path = campaign_dir / "state.json"
    report_path = campaign_dir / "report.md"
    report_json_path = campaign_dir / "report.json"
    _freeze_plan(plan_path, plan.to_json())
    state = _load_or_create_state(
        state_path,
        plan=plan.to_record(),
        environment=environment,
        resume=args.resume,
    )
    executions = state["executions"]
    completed_ids = {record["run_id"] for record in executions}
    for run in plan.runs:
        if run.phase == "TIMED" and _warmup_gate_failed(plan, executions):
            state["campaign_status"] = "WARMUP_FAILED"
            _write_state(state_path, state)
            break
        if run.run_id in completed_ids:
            continue
        command = g3_matrix_command(
            plan,
            run,
            python_executable=sys.executable,
        )
        stdout_path = campaign_dir / f"{run.run_id}.stdout.log"
        stderr_path = campaign_dir / f"{run.run_id}.stderr.log"
        collision = _run_output_collision(
            plan,
            run,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
        )
        if collision is not None:
            execution = {
                **run.to_record(),
                "status": "OUTPUT_COLLISION",
                "return_code": None,
                "process_wall_seconds": 0.0,
                "peak_memory_mb": None,
                "command": list(command),
                "stdout_path": str(stdout_path),
                "stderr_path": str(stderr_path),
                "stdout_sha256": None,
                "stderr_sha256": None,
                "artifact_path": collision,
                "report_path": None,
                "observation": None,
            }
        else:
            process = _run_process(
                command,
                timeout_seconds=config.process_timeout_seconds,
            )
            stdout_path.write_text(process.stdout, encoding="utf-8")
            stderr_path.write_text(process.stderr, encoding="utf-8")
            execution = _execution_record(
                plan,
                run,
                command=command,
                process=process,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
            )
        executions.append(execution)
        completed_ids.add(run.run_id)
        _write_state(state_path, state)

    observations = tuple(
        G3ArtifactObservation.from_record(record["observation"])
        for record in executions
        if record.get("observation") is not None
    )
    report = analyze_g3_campaign(plan, observations)
    report_json_path.write_text(report.to_json(), encoding="utf-8")
    report_path.write_text(
        render_g3_campaign_report(report),
        encoding="utf-8",
    )
    state["campaign_status"] = (
        "WARMUP_FAILED"
        if _warmup_gate_failed(plan, executions) else report.status
    )
    state["instance_conclusion"] = report.instance_conclusion
    state["report_json_path"] = str(report_json_path)
    state["report_path"] = str(report_path)
    _write_state(state_path, state)
    print(plan_path)
    print(state_path)
    print(report_json_path)
    print(report_path)


def _load_config(path: Path) -> G3CampaignConfig:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G3 campaign spec must be readable JSON") from exc
    return G3CampaignConfig.from_record(record)


def _freeze_plan(path: Path, text: str) -> None:
    if path.exists():
        if path.read_text(encoding="utf-8") != text:
            raise RuntimeError("existing G3 campaign plan does not match the spec")
        return
    path.write_text(text, encoding="utf-8")


def _load_or_create_state(path, *, plan, environment, resume):
    environment_fingerprint = _fingerprint(environment)
    if path.exists():
        if not resume:
            raise RuntimeError("G3 campaign state exists; use --resume")
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise RuntimeError("existing G3 campaign state is invalid") from exc
        if state.get("plan") != plan:
            raise RuntimeError("resume plan does not match existing G3 state")
        if state.get("environment_fingerprint") != environment_fingerprint:
            raise RuntimeError("resume environment differs from existing G3 state")
        if not isinstance(state.get("executions"), list):
            raise RuntimeError("existing G3 execution ledger is invalid")
        return state
    if resume:
        raise RuntimeError("cannot resume a G3 campaign without state")
    state = {
        "plan": plan,
        "environment": environment,
        "environment_fingerprint": environment_fingerprint,
        "executions": [],
        "campaign_status": "RUNNING",
        "instance_conclusion": "PARTIAL",
    }
    _write_state(path, state)
    return state


def _execution_record(
    plan,
    run,
    *,
    command,
    process,
    stdout_path,
    stderr_path,
):
    observation = None
    artifact_path = None
    rendered_path = None
    status = process.status
    if process.status == "SUCCESS" and run.phase == "TIMED":
        raw_path, report_path = publication_result_paths(
            plan.config.case_name,
            pst_count=plan.config.pst_count,
            artifact_suffix=run.artifact_suffix,
        )
        artifact_path = str(_absolute_from_project(raw_path))
        rendered_path = str(_absolute_from_project(report_path))
        if not Path(rendered_path).is_file():
            status = "MISSING_RENDERED_ARTIFACT"
        else:
            observation = observe_g3_artifact(
                plan,
                run,
                artifact_path,
                process_wall_seconds=process.wall_seconds,
                peak_memory_mb=process.peak_memory_mb,
            )
            if not observation.eligible:
                status = "INELIGIBLE_ARTIFACT"
    return {
        **run.to_record(),
        "status": status,
        "return_code": process.return_code,
        "process_wall_seconds": process.wall_seconds,
        "peak_memory_mb": process.peak_memory_mb,
        "command": list(command),
        "stdout_path": str(stdout_path),
        "stderr_path": str(stderr_path),
        "stdout_sha256": _text_sha256(process.stdout),
        "stderr_sha256": _text_sha256(process.stderr),
        "artifact_path": artifact_path,
        "report_path": rendered_path,
        "observation": (
            observation.to_record() if observation is not None else None
        ),
    }


def _warmup_gate_failed(plan, executions):
    warmup_ids = {
        run.run_id for run in plan.runs if run.phase == "WARMUP"
    }
    records = {
        record["run_id"]: record for record in executions
        if record.get("run_id") in warmup_ids
    }
    return (
        len(records) == len(warmup_ids)
        and any(record.get("status") != "SUCCESS" for record in records.values())
    )


def _run_output_collision(plan, run, *, stdout_path, stderr_path):
    for path in (stdout_path, stderr_path):
        if path.exists():
            return str(path)
    if run.phase == "TIMED":
        raw_path, report_path = publication_result_paths(
            plan.config.case_name,
            pst_count=plan.config.pst_count,
            artifact_suffix=run.artifact_suffix,
        )
        for path in (raw_path, report_path):
            absolute = _absolute_from_project(path)
            if absolute.exists():
                return str(absolute)
    return None


def _run_process(command, *, timeout_seconds):
    wrapped = _time_wrapped_command(command)
    environment = os.environ.copy()
    existing_pythonpath = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = (
        f"src{os.pathsep}{existing_pythonpath}"
        if existing_pythonpath else "src"
    )
    environment.update({
        "PYTHONHASHSEED": "0",
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
    })
    start = time.perf_counter()
    process = subprocess.Popen(
        wrapped,
        cwd=PROJECT_ROOT,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=(os.name == "posix"),
    )
    timed_out = False
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        timed_out = True
        _terminate_process_group(process)
        stdout, stderr = process.communicate()
    wall = time.perf_counter() - start
    return _ProcessResult(
        status=(
            "TIMEOUT"
            if timed_out else "SUCCESS" if process.returncode == 0 else "FAILED"
        ),
        return_code=process.returncode,
        wall_seconds=wall,
        peak_memory_mb=_parse_peak_memory_mb(stderr),
        stdout=stdout,
        stderr=stderr,
    )


def _terminate_process_group(process) -> None:
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        else:
            process.terminate()
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=10.0)
    except subprocess.TimeoutExpired:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except ProcessLookupError:
            return
        process.wait()


def _time_wrapped_command(command):
    timer = Path("/usr/bin/time")
    if not timer.is_file():
        return tuple(command)
    option = "-l" if sys.platform == "darwin" else "-v"
    return (str(timer), option, *command)


def _parse_peak_memory_mb(stderr):
    mac = _MACOS_PEAK.search(stderr)
    if mac is not None:
        return int(mac.group(1)) / (1024.0 * 1024.0)
    gnu = _GNU_PEAK.search(stderr)
    if gnu is not None:
        return int(gnu.group(1)) / 1024.0
    return None


def _environment_snapshot(spec_path=None, *, config=None):
    tracked_inputs = (
        Path("experiments/run_pglib_g3_campaign.py"),
        Path("experiments/run_pglib_small_case_matrix.py"),
        Path("src/pst_decomp/pglib_g3_campaign.py"),
    ) + ((Path(spec_path),) if spec_path is not None else ()) + (
        tuple(Path(path) for path in config.reference_artifact_paths)
        if config is not None else ()
    )
    tracked_inputs = tuple(dict.fromkeys(tracked_inputs))
    tracked_hashes = {
        str(_project_relative(path)): _tracked_file_sha256(path)
        for path in tracked_inputs
    }
    tracked_status = _git_output((
        "status",
        "--porcelain",
        "--untracked-files=no",
    ))
    return {
        "git_commit": _git_output(("rev-parse", "HEAD")),
        "git_branch": _git_output(("branch", "--show-current")),
        "git_tracked_dirty": bool(tracked_status),
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "logical_cpu_count": os.cpu_count(),
        "cvxpy_version": _module_version("cvxpy"),
        "scipy_version": _module_version("scipy"),
        "gurobipy_version": _gurobi_version(),
        "tracked_input_sha256": tracked_hashes,
        "thread_environment": {
            "PYTHONHASHSEED": "0",
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
            "NUMEXPR_NUM_THREADS": "1",
        },
    }


def _module_version(name):
    try:
        module = __import__(name)
    except ImportError:
        return None
    return getattr(module, "__version__", None)


def _gurobi_version():
    try:
        import gurobipy
    except ImportError:
        return None
    return ".".join(str(value) for value in gurobipy.gurobi.version())


def _git_output(arguments):
    result = subprocess.run(
        ("git", *arguments),
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _tracked_file_sha256(path):
    relative = _project_relative(path)
    try:
        _git_output(("ls-files", "--error-unmatch", "--", str(relative)))
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            f"formal G3 campaign input is not tracked: {relative}"
        ) from exc
    return hashlib.sha256((PROJECT_ROOT / relative).read_bytes()).hexdigest()


def _project_relative(path):
    absolute = _absolute_from_project(path).resolve()
    try:
        return absolute.relative_to(PROJECT_ROOT.resolve())
    except ValueError as exc:
        raise RuntimeError("formal G3 campaign inputs must be inside the project") from exc


def _write_state(path, state):
    temporary = path.with_name(f".{path.name}.tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        stream.write(
            json.dumps(state, indent=2, sort_keys=True, allow_nan=False) + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def _fingerprint(record):
    raw = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _text_sha256(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _absolute_from_project(path):
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


if __name__ == "__main__":
    main()
