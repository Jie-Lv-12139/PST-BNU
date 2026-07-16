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
G4_RUN_STATE_VERSION = "g4_runner_state_v2"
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
    parser.add_argument("--resume", action="store_true")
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
        if args.resume:
            raise ValueError("--plan-only and --resume are mutually exclusive")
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
    plan_path = protocol_dir / "plan.json"
    state_path = protocol_dir / "state.json"
    checkpoint_path = protocol_dir / "checkpoint.json"
    if args.resume:
        state = _load_resume_state(
            protocol_dir=protocol_dir,
            plan_path=plan_path,
            state_path=state_path,
            checkpoint_path=checkpoint_path,
            plan=plan,
            environment=environment,
        )
        existing = tuple(path.is_file() for path in expected_paths)
        if all(existing):
            raw_path, report_path, manifest_path = expected_paths
            observation = observe_g4_artifact(
                plan,
                raw_path,
                scenario_manifest_path=manifest_path,
            )
            if observation.eligible or not checkpoint_path.is_file():
                state.update({
                    "execution_status": (
                        observation.artifact_status
                        if observation.eligible else "INELIGIBLE_ARTIFACT"
                    ),
                    "g4_gate_status": _g4_gate_status(observation),
                    "observation": observation.to_record(),
                })
                _write_json(state_path, state)
                _print_output_paths(
                    plan_path,
                    state_path,
                    checkpoint_path,
                    expected_paths,
                )
                return
        if not checkpoint_path.is_file():
            raise RuntimeError("formal G4 resume checkpoint is missing")
    else:
        collisions = tuple(
            path for path in (protocol_dir, *expected_paths) if path.exists()
        )
        if collisions:
            raise RuntimeError(
                "formal G4 output collision: "
                + ", ".join(str(path) for path in collisions)
            )
        protocol_dir.mkdir(parents=True, exist_ok=False)
        plan_path.write_text(plan.to_json(), encoding="utf-8")
        state = {
            "state_version": G4_RUN_STATE_VERSION,
            "plan": plan.to_record(),
            "environment": environment,
            "environment_fingerprint": _record_sha256(environment),
            "checkpoint_path": str(checkpoint_path),
            "checkpoint_sha256": None,
            "command": None,
            "execution_status": "NOT_STARTED",
            "g4_gate_status": "PARTIAL",
            "process": None,
            "observation": None,
            "attempts": [],
        }

    attempt_number = len(state["attempts"]) + 1
    stdout_path = protocol_dir / f"attempt-{attempt_number:03d}.stdout.log"
    stderr_path = protocol_dir / f"attempt-{attempt_number:03d}.stderr.log"
    if stdout_path.exists() or stderr_path.exists():
        raise RuntimeError("formal G4 attempt-log collision")
    command = g4_command(
        plan,
        python_executable=sys.executable,
        checkpoint_path=checkpoint_path,
        resume=args.resume,
    )
    attempt = {
        "attempt_number": attempt_number,
        "resume": args.resume,
        "command": list(command),
        "execution_status": "RUNNING",
        "process": None,
        "checkpoint_sha256": None,
    }
    state["attempts"].append(attempt)
    state.update({
        "command": list(command),
        "execution_status": "RUNNING",
        "g4_gate_status": "PARTIAL",
        "process": None,
        "observation": None,
    })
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
    process_record = {
        **asdict(process),
        "stdout": None,
        "stderr": None,
        "stdout_path": str(stdout_path),
        "stderr_path": str(stderr_path),
        "stdout_sha256": _text_sha256(process.stdout),
        "stderr_sha256": _text_sha256(process.stderr),
    }
    checkpoint_sha256 = (
        _file_sha256(checkpoint_path)
        if checkpoint_path.is_file() else None
    )
    state["attempts"][-1].update({
        "execution_status": execution_status,
        "process": process_record,
        "checkpoint_sha256": checkpoint_sha256,
    })
    state.update({
        "execution_status": execution_status,
        "g4_gate_status": _g4_gate_status(observation),
        "process": process_record,
        "checkpoint_sha256": checkpoint_sha256,
        "observation": (
            observation.to_record() if observation is not None else None
        ),
    })
    _write_json(state_path, state)
    _print_output_paths(
        plan_path,
        state_path,
        checkpoint_path,
        expected_paths,
    )


def _load_resume_state(
    *,
    protocol_dir,
    plan_path,
    state_path,
    checkpoint_path,
    plan,
    environment,
):
    if not protocol_dir.is_dir():
        raise RuntimeError("formal G4 resume directory is missing")
    expected_plan = json.loads(plan.to_json())
    frozen_plan = _load_json_record(plan_path, "G4 frozen plan")
    if frozen_plan != expected_plan:
        raise RuntimeError("formal G4 resume plan does not match exactly")
    state = _load_json_record(state_path, "G4 runner state")
    required_keys = {
        "state_version",
        "plan",
        "environment",
        "environment_fingerprint",
        "checkpoint_path",
        "checkpoint_sha256",
        "command",
        "execution_status",
        "g4_gate_status",
        "process",
        "observation",
        "attempts",
    }
    if set(state) != required_keys:
        raise ValueError("G4 runner state schema is invalid")
    if state["state_version"] != G4_RUN_STATE_VERSION:
        raise RuntimeError("formal G4 resume state version mismatch")
    if state["plan"] != expected_plan:
        raise RuntimeError("formal G4 resume state plan mismatch")
    stored_environment = state["environment"]
    stored_fingerprint = state["environment_fingerprint"]
    if (
        not isinstance(stored_environment, dict)
        or stored_fingerprint != _record_sha256(stored_environment)
    ):
        raise ValueError("G4 stored environment fingerprint is invalid")
    if (
        stored_environment != environment
        or stored_fingerprint != _record_sha256(environment)
    ):
        raise RuntimeError("formal G4 resume environment does not match exactly")
    if state["checkpoint_path"] != str(checkpoint_path):
        raise RuntimeError("formal G4 resume checkpoint path mismatch")
    sealed_checkpoint_sha256 = state["checkpoint_sha256"]
    if sealed_checkpoint_sha256 is not None and (
        not isinstance(sealed_checkpoint_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", sealed_checkpoint_sha256) is None
    ):
        raise ValueError("G4 sealed checkpoint hash is invalid")
    if (
        checkpoint_path.is_file()
        and sealed_checkpoint_sha256 is not None
        and _file_sha256(checkpoint_path) != sealed_checkpoint_sha256
    ):
        raise RuntimeError("formal G4 resume checkpoint hash mismatch")
    attempts = state["attempts"]
    if (
        not isinstance(attempts, list)
        or any(not isinstance(item, dict) for item in attempts)
        or tuple(item.get("attempt_number") for item in attempts)
        != tuple(range(1, len(attempts) + 1))
    ):
        raise ValueError("G4 attempt ledger is invalid")
    return state


def _load_json_record(path, label):
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label} must be readable JSON") from exc
    if not isinstance(record, dict):
        raise ValueError(f"{label} must be a JSON object")
    return record


def _g4_gate_status(observation):
    if (
        observation is not None
        and observation.eligible
        and observation.artifact_status == "PASS"
    ):
        return "PASS"
    if (
        observation is not None
        and observation.eligible
        and observation.artifact_status == "NO_DRO_BENEFIT"
    ):
        return "NOT_ESTABLISHED"
    return "PARTIAL"


def _print_output_paths(plan_path, state_path, checkpoint_path, expected_paths):
    print(plan_path)
    print(state_path)
    print(checkpoint_path)
    for path in expected_paths:
        print(path)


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


def _record_sha256(value):
    return hashlib.sha256(
        json.dumps(
            value,
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()


def _write_json(path, record):
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.write_text(
        json.dumps(
            record,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


if __name__ == "__main__":
    main()
