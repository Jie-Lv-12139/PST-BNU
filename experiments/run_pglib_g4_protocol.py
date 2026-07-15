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
from dataclasses import asdict, dataclass
from pathlib import Path

from pst_decomp.pglib_g4_protocol import (
    G4ProtocolConfig,
    G4ProtocolRegistration,
    build_g4_protocol_plan,
    g4_command,
    observe_g4_artifact,
    validate_g4_registration,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = Path("results/experiments/g4_protocols")
_MACOS_PEAK = re.compile(r"^\s*(\d+)\s+maximum resident set size\s*$", re.M)
_GNU_PEAK = re.compile(r"Maximum resident set size \(kbytes\):\s*(\d+)")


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
    parser.add_argument("--registration", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--plan-only", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    registration_path = _absolute_from_project(args.registration)
    registration = _load_registration(registration_path)
    spec_path = _absolute_from_project(Path(registration.spec_path))
    config = _load_config(spec_path)
    plan = build_g4_protocol_plan(config, project_root=PROJECT_ROOT)
    validate_g4_registration(registration, plan)
    if args.plan_only:
        print(plan.to_json(), end="")
        return

    environment = _environment_snapshot(
        registration_path,
        spec_path,
        config=config,
    )
    if environment["git_tracked_dirty"]:
        raise RuntimeError("formal G4 execution requires a clean tracked worktree")
    if (
        environment["logical_cpu_count"] is None
        or environment["logical_cpu_count"] < config.declared_core_budget
    ):
        raise RuntimeError("formal G4 host has fewer CPUs than declared")

    output_root = _absolute_from_project(args.output_root)
    protocol_dir = output_root / config.protocol_id
    expected_paths = tuple(
        _absolute_from_project(Path(value))
        for value in (
            plan.expected_raw_artifact_path,
            plan.expected_report_path,
            plan.expected_scenario_manifest_path,
        )
    )
    collisions = tuple(
        path for path in (protocol_dir, *expected_paths) if path.exists()
    )
    if collisions:
        raise RuntimeError(
            "formal G4 output collision: "
            + ", ".join(str(path) for path in collisions)
        )

    protocol_dir.mkdir(parents=True, exist_ok=False)
    plan_path = protocol_dir / "plan.json"
    state_path = protocol_dir / "state.json"
    stdout_path = protocol_dir / "stdout.log"
    stderr_path = protocol_dir / "stderr.log"
    plan_path.write_text(plan.to_json(), encoding="utf-8")
    command = g4_command(
        plan,
        python_executable=sys.executable,
    )
    state = {
        "plan": plan.to_record(),
        "environment": environment,
        "command": list(command),
        "execution_status": "RUNNING",
        "g4_gate_status": "PARTIAL",
        "process": None,
        "observation": None,
    }
    _write_json(state_path, state)

    process = _run_process(
        command,
        timeout_seconds=config.process_timeout_seconds,
    )
    stdout_path.write_text(process.stdout, encoding="utf-8")
    stderr_path.write_text(process.stderr, encoding="utf-8")
    observation = None
    execution_status = process.status
    raw_path, report_path, manifest_path = expected_paths
    if process.status == "SUCCESS":
        if not report_path.is_file():
            execution_status = "MISSING_RENDERED_ARTIFACT"
        elif not raw_path.is_file() or not manifest_path.is_file():
            execution_status = "MISSING_RAW_ARTIFACT"
        else:
            observation = observe_g4_artifact(
                plan,
                raw_path,
                scenario_manifest_path=manifest_path,
            )
            execution_status = (
                observation.artifact_status
                if observation.eligible else "INELIGIBLE_ARTIFACT"
            )
    state.update({
        "execution_status": execution_status,
        "g4_gate_status": (
            "PASS"
            if observation is not None
            and observation.eligible
            and observation.artifact_status == "PASS"
            else "NOT_ESTABLISHED"
            if observation is not None
            and observation.eligible
            and observation.artifact_status == "NO_DRO_BENEFIT"
            else "PARTIAL"
        ),
        "process": {
            **asdict(process),
            "stdout": None,
            "stderr": None,
            "stdout_path": str(stdout_path),
            "stderr_path": str(stderr_path),
            "stdout_sha256": _text_sha256(process.stdout),
            "stderr_sha256": _text_sha256(process.stderr),
        },
        "observation": (
            observation.to_record() if observation is not None else None
        ),
    })
    _write_json(state_path, state)
    print(plan_path)
    print(state_path)
    print(raw_path)
    print(report_path)
    print(manifest_path)


def _load_registration(path: Path) -> G4ProtocolRegistration:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G4 registration must be readable JSON") from exc
    return G4ProtocolRegistration.from_record(record)


def _load_config(path: Path) -> G4ProtocolConfig:
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("G4 protocol spec must be readable JSON") from exc
    return G4ProtocolConfig.from_record(record)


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
    return _ProcessResult(
        status=(
            "TIMEOUT"
            if timed_out else "SUCCESS" if process.returncode == 0 else "FAILED"
        ),
        return_code=process.returncode,
        wall_seconds=time.perf_counter() - start,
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


def _environment_snapshot(registration_path, spec_path, *, config):
    tracked_status = _git_output((
        "status",
        "--porcelain",
        "--untracked-files=no",
    ))
    tracked_inputs = (
        Path("experiments/run_pglib_g4_protocol.py"),
        Path("experiments/run_pglib_dro_oos.py"),
        Path("src/pst_decomp/pglib_g4_protocol.py"),
        Path("src/pst_decomp/matpower_dro_experiment.py"),
        Path("src/pst_decomp/matpower_oos_evaluation.py"),
        Path("src/pst_decomp/matpower_uncertainty.py"),
        _project_relative(registration_path),
        _project_relative(spec_path),
        Path(config.placement_reference_artifact),
    )
    return {
        "git_commit": _git_output(("rev-parse", "HEAD")).strip(),
        "git_branch": _git_output(("branch", "--show-current")).strip(),
        "git_tracked_dirty": bool(tracked_status.strip()),
        "git_tracked_status": tracked_status,
        "logical_cpu_count": os.cpu_count(),
        "declared_core_budget": config.declared_core_budget,
        "python_executable": sys.executable,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "input_sha256": {
            str(path): _tracked_file_sha256(path)
            for path in dict.fromkeys(tracked_inputs)
        },
    }


def _git_output(arguments):
    result = subprocess.run(
        ("git", *arguments),
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _absolute_from_project(path: Path) -> Path:
    return path if path.is_absolute() else PROJECT_ROOT / path


def _project_relative(path: Path) -> Path:
    absolute = _absolute_from_project(path).resolve()
    try:
        return absolute.relative_to(PROJECT_ROOT.resolve())
    except ValueError as exc:
        raise ValueError("formal G4 inputs must be inside the project") from exc


def _file_sha256(path):
    if not path.is_file():
        raise ValueError(f"formal G4 input is missing: {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tracked_file_sha256(path):
    relative = _project_relative(path)
    result = subprocess.run(
        ("git", "ls-files", "--error-unmatch", str(relative)),
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"formal G4 input is not git tracked: {relative}")
    return _file_sha256(_absolute_from_project(relative))


def _text_sha256(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _write_json(path, record):
    path.write_text(
        json.dumps(
            record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
