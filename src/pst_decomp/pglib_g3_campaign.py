from __future__ import annotations

import hashlib
import json
import math
import random
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import median
from typing import Literal, Mapping, Sequence


G3_METHODS = ("B2", "B3", "B4", "B5", "M")
G3_REQUIRED_COMPARATORS = ("B2", "B3", "B4", "B5")
G3Phase = Literal["WARMUP", "TIMED"]
_CAMPAIGN_ID = re.compile(r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?")
_EXPECTED_CASE_NAMES = {
    "case5": "pglib_opf_case5_pjm",
    "case14": "pglib_opf_case14_ieee",
    "case30": "pglib_opf_case30_ieee",
    "case57": "pglib_opf_case57_ieee",
    "case118": "pglib_opf_case118_ieee",
}
_FORBIDDEN_MATRIX_OPTIONS = frozenset({
    "--ac-solver-threads-per-worker",
    "--artifact-suffix",
    "--methods",
    "--require-branching-certificate",
    "--scenario-parallel-backend",
    "--scenario-parallel-workers",
    "--warm-up",
})
_SCENARIO_CONFIGURATION_KEYS = frozenset({
    "scenario_count_declared",
    "scenario_count_active",
    "scenario_definition_kind",
    "scenario_names_json",
    "scenario_load_multipliers_json",
    "nominal_probabilities_json",
    "total_variation_radius",
    "total_variation_radius_convention",
    "scenario_set_fingerprint",
    "scenario_role",
    "scenario_generator_name",
    "scenario_generator_configuration_json",
    "scenario_factor_hashes_json",
    "scenario_power_factor_convention",
})


@dataclass(frozen=True)
class G3CampaignConfig:
    campaign_id: str
    methods: tuple[str, ...]
    warmup_count: int
    timed_repetition_count: int
    method_order_seed: int
    process_timeout_seconds: float
    matrix_arguments: tuple[str, ...]
    required_comparators: tuple[str, ...] = G3_REQUIRED_COMPARATORS
    minimum_gap_improvement_pp: float = 0.01
    minimum_wall_speedup_fraction: float = 0.05
    gap_noninferiority_tolerance_pp: float = 0.01
    wall_noninferiority_tolerance_fraction: float = 0.05
    minimum_oracle_reduction: int = 1
    physical_tolerance: float = 1e-6

    def __post_init__(self) -> None:
        if (
            not isinstance(self.campaign_id, str)
            or _CAMPAIGN_ID.fullmatch(self.campaign_id) is None
        ):
            raise ValueError("G3 campaign id must be lowercase alphanumeric")
        if (
            not self.methods
            or len(frozenset(self.methods)) != len(self.methods)
            or any(method not in G3_METHODS for method in self.methods)
        ):
            raise ValueError("G3 campaign methods must be unique B2-B5/M methods")
        if tuple(self.required_comparators) != G3_REQUIRED_COMPARATORS:
            raise ValueError(
                "formal G3 campaign requires B2, B3, B4, and B5 comparators"
            )
        if not {*G3_REQUIRED_COMPARATORS, "M"}.issubset(self.methods):
            raise ValueError("formal G3 campaign requires B2-B5 and M")
        _positive_integer(self.warmup_count, "G3 warm-up count")
        if (
            isinstance(self.timed_repetition_count, bool)
            or not isinstance(self.timed_repetition_count, int)
            or self.timed_repetition_count < 3
        ):
            raise ValueError("G3 timed repetition count must be at least three")
        if isinstance(self.method_order_seed, bool) or not isinstance(
            self.method_order_seed,
            int,
        ):
            raise ValueError("G3 method-order seed must be an integer")
        _positive_finite(self.process_timeout_seconds, "G3 process timeout")
        if not self.matrix_arguments or any(
            not isinstance(argument, str) or not argument
            for argument in self.matrix_arguments
        ):
            raise ValueError("G3 matrix arguments must be nonempty strings")
        for option in _FORBIDDEN_MATRIX_OPTIONS:
            if _matrix_option_values(self.matrix_arguments, option):
                raise ValueError(f"G3 campaign owns matrix option {option}")
        for required in ("--case", "--taps", "--comparison-core-budget"):
            values = _matrix_option_values(self.matrix_arguments, required)
            if len(values) != 1:
                raise ValueError(f"G3 matrix arguments require one {required}")
        if self.case_name not in _EXPECTED_CASE_NAMES:
            raise ValueError("G3 campaign case is unsupported")
        if len(_matrix_option_values(self.matrix_arguments, "--pst-count")) > 1:
            raise ValueError("G3 matrix arguments allow at most one --pst-count")
        _positive_integer(self.pst_count, "G3 PST count")
        _positive_integer(self.comparison_core_budget, "G3 comparison core budget")
        if len(self.tap_values) < 2 or 0 not in self.tap_values:
            raise ValueError("G3 tap domain must contain zero and a nonzero tap")
        if len(frozenset(self.tap_values)) != len(self.tap_values):
            raise ValueError("G3 tap domain must contain unique integers")
        scenario_multipliers = _matrix_option_values(
            self.matrix_arguments,
            "--scenario-load-multipliers",
        )
        spatial_counts = _matrix_option_values(
            self.matrix_arguments,
            "--spatial-scenario-count",
        )
        if len(scenario_multipliers) > 1 or len(spatial_counts) > 1:
            raise ValueError("G3 campaign requires one scenario definition")
        if scenario_multipliers and spatial_counts:
            raise ValueError("G3 campaign cannot mix scalar and spatial scenarios")
        if spatial_counts:
            _positive_integer(
                _matrix_integer(self.matrix_arguments, "--spatial-scenario-count"),
                "G3 spatial scenario count",
            )
            if self.scenario_count < 2:
                raise ValueError("G3 campaign requires at least two scenarios")
            if _matrix_option_values(self.matrix_arguments, "--nominal-probabilities"):
                raise ValueError(
                    "G3 spatial campaign cannot declare legacy probabilities"
                )
        else:
            if len(scenario_multipliers) != 1:
                raise ValueError("G3 campaign requires explicit scenarios")
            if self.scenario_count < 2:
                raise ValueError("G3 campaign requires at least two scenarios")
            multipliers = _matrix_float_tuple(
                self.matrix_arguments,
                "--scenario-load-multipliers",
            )
            if any(value <= 0.0 for value in multipliers):
                raise ValueError("G3 scenario multipliers must be positive")
            probabilities = _matrix_float_tuple(
                self.matrix_arguments,
                "--nominal-probabilities",
            )
            if (
                len(probabilities) != self.scenario_count
                or any(value <= 0.0 for value in probabilities)
                or not math.isclose(sum(probabilities), 1.0, abs_tol=1e-12)
            ):
                raise ValueError(
                    "G3 nominal probabilities must be positive and sum to one"
                )
        radius = _required_nonnegative_matrix_float(
            self.matrix_arguments,
            "--total-variation-radius",
        )
        if radius > 2.0:
            raise ValueError("G3 full-L1 ambiguity radius cannot exceed two")
        _required_positive_matrix_float(
            self.matrix_arguments,
            "--oracle-ac-time-limit-seconds",
        )
        _positive_integer(
            _matrix_integer(self.matrix_arguments, "--max-spatial-nodes"),
            "G3 maximum spatial nodes",
        )
        obbt_fraction = _required_positive_matrix_float(
            self.matrix_arguments,
            "--perspective-obbt-wall-fraction",
        )
        if obbt_fraction >= 1.0:
            raise ValueError("G3 perspective OBBT fraction must be below one")
        continuation_fraction = _required_positive_matrix_float(
            self.matrix_arguments,
            "--spatial-continuation-wall-fraction",
        )
        if continuation_fraction >= 1.0:
            raise ValueError(
                "G3 spatial continuation fraction must be below one"
            )
        if _matrix_option_values(
            self.matrix_arguments,
            "--luo-initial-tap-policy",
        ) != ("zero_tap_then_master",):
            raise ValueError(
                "formal G3 campaign requires zero_tap_then_master Luo "
                "initialization"
            )
        declared_method_wall = 0.0
        if "B2" in self.methods:
            declared_method_wall = max(
                declared_method_wall,
                sum(
                    _required_positive_matrix_float(self.matrix_arguments, option)
                    for option in (
                        "--direct-pobbt-time-limit-seconds",
                        "--direct-time-limit-seconds",
                        "--direct-ac-time-limit-seconds",
                    )
                ),
            )
        if any(method in {"B3", "B4", "B5", "M"} for method in self.methods):
            declared_method_wall = max(
                declared_method_wall,
                _required_positive_matrix_float(
                    self.matrix_arguments,
                    "--luo-max-wall-seconds",
                ),
            )
        if self.process_timeout_seconds < declared_method_wall + 30.0:
            raise ValueError(
                "G3 process timeout must exceed the largest declared method "
                "wall budget by at least 30 seconds"
            )
        for value, label in (
            (self.minimum_gap_improvement_pp, "G3 gap improvement threshold"),
            (self.minimum_wall_speedup_fraction, "G3 wall speedup threshold"),
            (self.gap_noninferiority_tolerance_pp, "G3 gap tolerance"),
            (
                self.wall_noninferiority_tolerance_fraction,
                "G3 wall tolerance",
            ),
            (self.physical_tolerance, "G3 physical tolerance"),
        ):
            _nonnegative_finite(value, label)
        _positive_integer(self.minimum_oracle_reduction, "G3 oracle reduction")

    @property
    def case_name(self) -> str:
        return _single_matrix_option(self.matrix_arguments, "--case")

    @property
    def pst_count(self) -> int:
        values = _matrix_option_values(self.matrix_arguments, "--pst-count")
        return int(values[0]) if values else 1

    @property
    def comparison_core_budget(self) -> int:
        return int(_single_matrix_option(
            self.matrix_arguments,
            "--comparison-core-budget",
        ))

    @property
    def tap_values(self) -> tuple[int, ...]:
        raw = _single_matrix_option(self.matrix_arguments, "--taps")
        try:
            tokens = tuple(value.strip() for value in raw.split(","))
            if not tokens or any(not token for token in tokens):
                raise ValueError
            values = tuple(int(token) for token in tokens)
        except (AttributeError, ValueError) as exc:
            raise ValueError("G3 tap domain must be comma-separated integers") from exc
        return values

    @property
    def scenario_kind(self) -> str:
        return (
            "bus_profile"
            if _matrix_option_values(self.matrix_arguments, "--spatial-scenario-count")
            else "uniform_scalar"
        )

    @property
    def scenario_count(self) -> int:
        if self.scenario_kind == "bus_profile":
            return _matrix_integer(self.matrix_arguments, "--spatial-scenario-count")
        return len(_matrix_float_tuple(
            self.matrix_arguments,
            "--scenario-load-multipliers",
        ))

    @property
    def reference_artifact_paths(self) -> tuple[str, ...]:
        return tuple(
            value
            for option in (
                "--placement-reference-artifact",
                "--truth-reference-artifact",
            )
            for value in _matrix_option_values(self.matrix_arguments, option)
        )

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "methods": list(self.methods),
            "matrix_arguments": list(self.matrix_arguments),
            "required_comparators": list(self.required_comparators),
            "case_name": self.case_name,
            "pst_count": self.pst_count,
            "comparison_core_budget": self.comparison_core_budget,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, object]) -> G3CampaignConfig:
        if not isinstance(record, Mapping):
            raise ValueError("G3 campaign configuration must be an object")
        allowed = {
            "campaign_id",
            "methods",
            "warmup_count",
            "timed_repetition_count",
            "method_order_seed",
            "process_timeout_seconds",
            "matrix_arguments",
            "required_comparators",
            "minimum_gap_improvement_pp",
            "minimum_wall_speedup_fraction",
            "gap_noninferiority_tolerance_pp",
            "wall_noninferiority_tolerance_fraction",
            "minimum_oracle_reduction",
            "physical_tolerance",
            "case_name",
            "pst_count",
            "comparison_core_budget",
        }
        unknown = set(record) - allowed
        if unknown:
            raise ValueError(f"unknown G3 campaign configuration keys: {unknown}")
        defaults = {
            "minimum_gap_improvement_pp": 0.01,
            "minimum_wall_speedup_fraction": 0.05,
            "gap_noninferiority_tolerance_pp": 0.01,
            "wall_noninferiority_tolerance_fraction": 0.05,
            "minimum_oracle_reduction": 1,
            "physical_tolerance": 1e-6,
        }
        try:
            config = cls(
                campaign_id=record["campaign_id"],
                methods=tuple(record["methods"]),
                warmup_count=record["warmup_count"],
                timed_repetition_count=record["timed_repetition_count"],
                method_order_seed=record["method_order_seed"],
                process_timeout_seconds=record["process_timeout_seconds"],
                matrix_arguments=tuple(record["matrix_arguments"]),
                required_comparators=tuple(
                    record.get(
                        "required_comparators",
                        G3_REQUIRED_COMPARATORS,
                    )
                ),
                **{
                    key: record.get(key, value)
                    for key, value in defaults.items()
                },
            )
        except (KeyError, TypeError) as exc:
            raise ValueError("G3 campaign configuration is incomplete") from exc
        for key, actual in (
            ("case_name", config.case_name),
            ("pst_count", config.pst_count),
            ("comparison_core_budget", config.comparison_core_budget),
        ):
            if key in record and record[key] != actual:
                raise ValueError(f"derived G3 campaign field {key} is inconsistent")
        return config


@dataclass(frozen=True)
class G3RunSpec:
    run_id: str
    global_sequence: int
    phase: G3Phase
    repetition: int
    sequence_position: int
    method: str
    artifact_suffix: str | None

    def to_record(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class G3CampaignPlan:
    config: G3CampaignConfig
    runs: tuple[G3RunSpec, ...]
    fingerprint: str

    def to_record(self) -> dict[str, object]:
        return {
            "config": self.config.to_record(),
            "runs": [run.to_record() for run in self.runs],
            "fingerprint": self.fingerprint,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_record(), indent=2, sort_keys=True) + "\n"


def build_g3_campaign_plan(config: G3CampaignConfig) -> G3CampaignPlan:
    base_order = list(config.methods)
    random.Random(config.method_order_seed).shuffle(base_order)
    runs: list[G3RunSpec] = []
    global_sequence = 0
    for phase, count in (
        ("WARMUP", config.warmup_count),
        ("TIMED", config.timed_repetition_count),
    ):
        for repetition in range(1, count + 1):
            shift = (repetition - 1) % len(base_order)
            order = base_order[shift:] + base_order[:shift]
            for position, method in enumerate(order, start=1):
                global_sequence += 1
                phase_token = "warmup" if phase == "WARMUP" else "rep"
                run_id = f"{phase_token}-{repetition:02d}-{method.lower()}"
                suffix = (
                    None
                    if phase == "WARMUP"
                    else f"{config.campaign_id}-r{repetition:02d}-{method.lower()}"
                )
                runs.append(G3RunSpec(
                    run_id=run_id,
                    global_sequence=global_sequence,
                    phase=phase,
                    repetition=repetition,
                    sequence_position=position,
                    method=method,
                    artifact_suffix=suffix,
                ))
    record = {
        "config": config.to_record(),
        "runs": [run.to_record() for run in runs],
    }
    return G3CampaignPlan(
        config=config,
        runs=tuple(runs),
        fingerprint=_record_fingerprint(record),
    )


def g3_matrix_command(
    plan: G3CampaignPlan,
    run: G3RunSpec,
    *,
    python_executable: str,
    matrix_script: str = "experiments/run_pglib_small_case_matrix.py",
) -> tuple[str, ...]:
    command = (
        python_executable,
        matrix_script,
        *plan.config.matrix_arguments,
        "--methods",
        run.method,
    )
    if run.phase == "WARMUP":
        return command + ("--warm-up",)
    if run.artifact_suffix is None:
        raise ValueError("timed G3 run requires an artifact suffix")
    return command + ("--artifact-suffix", run.artifact_suffix)


@dataclass(frozen=True)
class G3ArtifactObservation:
    run_id: str
    repetition: int
    method: str
    artifact_path: str
    artifact_sha256: str | None
    eligible: bool
    audit_errors: tuple[str, ...]
    row_status: str
    termination_reason: str
    tap_vector: tuple[int, ...]
    lower_bound: float | None
    upper_bound: float | None
    gap_percent: float | None
    wall_seconds: float | None
    process_wall_seconds: float | None
    peak_memory_mb: float | None
    scenario_oracle_calls: int | None
    scenario_worker_failures: int | None
    study_signature: str | None
    scenario_signature: str | None

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "tap_vector": list(self.tap_vector),
            "audit_errors": list(self.audit_errors),
        }

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> G3ArtifactObservation:
        try:
            return cls(
                run_id=record["run_id"],
                repetition=record["repetition"],
                method=record["method"],
                artifact_path=record["artifact_path"],
                artifact_sha256=record["artifact_sha256"],
                eligible=record["eligible"],
                audit_errors=tuple(record["audit_errors"]),
                row_status=record["row_status"],
                termination_reason=record["termination_reason"],
                tap_vector=tuple(record["tap_vector"]),
                lower_bound=record["lower_bound"],
                upper_bound=record["upper_bound"],
                gap_percent=record["gap_percent"],
                wall_seconds=record["wall_seconds"],
                process_wall_seconds=record["process_wall_seconds"],
                peak_memory_mb=record["peak_memory_mb"],
                scenario_oracle_calls=record["scenario_oracle_calls"],
                scenario_worker_failures=record["scenario_worker_failures"],
                study_signature=record["study_signature"],
                scenario_signature=record["scenario_signature"],
            )
        except (KeyError, TypeError) as exc:
            raise ValueError("G3 observation record is incomplete") from exc


def observe_g3_artifact(
    plan: G3CampaignPlan,
    run: G3RunSpec,
    artifact_path: str | Path,
    *,
    process_wall_seconds: float | None,
    peak_memory_mb: float | None,
) -> G3ArtifactObservation:
    if run.phase != "TIMED":
        raise ValueError("only timed G3 runs have publication artifacts")
    path = Path(artifact_path)
    errors: list[str] = []
    payload: object = None
    raw = b""
    if not path.is_file():
        errors.append("artifact_missing")
    else:
        raw = path.read_bytes()
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            errors.append("artifact_invalid_json")
    record = payload if isinstance(payload, dict) else {}
    rows = record.get("rows")
    if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
        errors.append("artifact_requires_one_method_row")
        row: dict[str, object] = {}
    else:
        row = rows[0]
    if row.get("method") != run.method:
        errors.append("method_mismatch")
    configuration = record.get("run_configuration")
    if not isinstance(configuration, dict):
        errors.append("run_configuration_missing")
        configuration = {}
    _audit_frozen_protocol(
        plan.config,
        run.method,
        record,
        row,
        configuration,
        errors,
    )
    worker_failures = _nonnegative_int_or_none(
        row.get("scenario_parallel_worker_failure_count")
    )
    if worker_failures != 0:
        errors.append("scenario_worker_failure")
    row_status = str(row.get("status", "MISSING"))
    if row_status not in {"PASS", "PARTIAL"}:
        errors.append("row_has_no_anytime_result")
    tap_vector = _integer_tuple(row.get("tap_vector"))
    if (
        len(tap_vector) != plan.config.pst_count
        or any(value not in plan.config.tap_values for value in tap_vector)
    ):
        errors.append("tap_vector_outside_frozen_domain")
    lower_bound = _finite_float_or_none(row.get("lower_bound"))
    upper_bound = _finite_float_or_none(row.get("upper_bound"))
    gap_percent = _finite_float_or_none(row.get("gap_percent"))
    wall_seconds = _finite_float_or_none(row.get("wall_seconds"))
    if lower_bound is None or upper_bound is None or lower_bound > upper_bound + 1e-6:
        errors.append("invalid_anytime_bounds")
    if gap_percent is None or gap_percent < 0.0:
        errors.append("invalid_gap_percent")
    if (
        lower_bound is not None
        and upper_bound is not None
        and gap_percent is not None
        and lower_bound <= upper_bound + 1e-6
        and not math.isclose(
            gap_percent,
            100.0 * max(0.0, upper_bound - lower_bound)
            / max(abs(upper_bound), 1.0),
            rel_tol=1e-8,
            abs_tol=1e-6,
        )
    ):
        errors.append("gap_bound_inconsistency")
    if wall_seconds is None or wall_seconds <= 0.0:
        errors.append("invalid_method_wall")
    oracle_calls = _nonnegative_int_or_none(row.get("scenario_oracle_calls"))
    if oracle_calls is None or oracle_calls <= 0:
        errors.append("scenario_oracle_calls_missing")
    balance = _finite_float_or_none(row.get("ac_balance_residual"))
    violation = _finite_float_or_none(row.get("max_limit_violation"))
    if (
        balance is None
        or balance < 0.0
        or balance > plan.config.physical_tolerance
    ):
        errors.append("ac_balance_audit_failed")
    if (
        violation is None
        or violation < 0.0
        or violation > plan.config.physical_tolerance
    ):
        errors.append("ac_limit_audit_failed")
    process_wall = _finite_float_or_none(process_wall_seconds)
    peak_memory = _finite_float_or_none(peak_memory_mb)
    if process_wall is None or process_wall <= 0.0:
        errors.append("process_wall_missing")
    elif wall_seconds is not None and process_wall + 0.1 < wall_seconds:
        errors.append("process_wall_below_method_wall")
    if peak_memory is None or peak_memory <= 0.0:
        errors.append("peak_memory_missing")
    study_record = {
        key: record.get(key)
        for key in (
            "case",
            "dataset_version",
            "source_sha256",
            "pst_count",
            "pst_branch_indices",
            "pst_endpoints",
            "placement_rule",
            "placement_information_scope",
            "tap_domains",
            "tap_steps_deg",
            "direct_tap_cost",
        )
    }
    study_record.update({
        key: configuration.get(key)
        for key in (
            "placement_reference_artifact",
            "placement_reference_sha256",
        )
    })
    study_signature = (
        _record_fingerprint(study_record) if record else None
    )
    scenario_record = {
        key: configuration[key]
        for key in sorted(_SCENARIO_CONFIGURATION_KEYS)
        if key in configuration
    }
    scenario_signature = (
        _record_fingerprint(scenario_record) if scenario_record else None
    )
    if scenario_signature is None:
        errors.append("scenario_signature_missing")
    return G3ArtifactObservation(
        run_id=run.run_id,
        repetition=run.repetition,
        method=run.method,
        artifact_path=str(path),
        artifact_sha256=(hashlib.sha256(raw).hexdigest() if raw else None),
        eligible=not errors,
        audit_errors=tuple(errors),
        row_status=row_status,
        termination_reason=str(row.get("termination_reason", "MISSING")),
        tap_vector=tap_vector,
        lower_bound=lower_bound,
        upper_bound=upper_bound,
        gap_percent=gap_percent,
        wall_seconds=wall_seconds,
        process_wall_seconds=process_wall,
        peak_memory_mb=peak_memory,
        scenario_oracle_calls=oracle_calls,
        scenario_worker_failures=worker_failures,
        study_signature=study_signature,
        scenario_signature=scenario_signature,
    )


def _audit_frozen_protocol(
    config,
    method,
    record,
    row,
    run_configuration,
    errors,
):
    if record.get("case") != _EXPECTED_CASE_NAMES[config.case_name]:
        errors.append("case_mismatch")
    if record.get("dataset_version") != "v23.07":
        errors.append("dataset_version_mismatch")
    source_sha = record.get("source_sha256")
    if not isinstance(source_sha, str) or re.fullmatch(r"[0-9a-f]{64}", source_sha) is None:
        errors.append("source_sha256_missing")
    if record.get("pst_count") != config.pst_count:
        errors.append("pst_count_mismatch")
    branch_indices = _integer_tuple(record.get("pst_branch_indices"))
    if len(branch_indices) != config.pst_count or len(set(branch_indices)) != len(
        branch_indices
    ):
        errors.append("pst_branch_indices_invalid")
    endpoints = record.get("pst_endpoints")
    if (
        not isinstance(endpoints, list)
        or len(endpoints) != config.pst_count
        or any(
            not isinstance(endpoint, list)
            or len(endpoint) != 2
            or any(
                isinstance(bus, bool) or not isinstance(bus, int)
                for bus in endpoint
            )
            for endpoint in endpoints
        )
    ):
        errors.append("pst_endpoints_invalid")
    expected_domains = [list(config.tap_values) for _ in range(config.pst_count)]
    if record.get("tap_domains") != expected_domains:
        errors.append("tap_domains_mismatch")
    steps = record.get("tap_steps_deg")
    if (
        not isinstance(steps, list)
        or len(steps) != config.pst_count
        or any(not _same_float(step, 1.0) for step in steps)
    ):
        errors.append("tap_steps_mismatch")
    if record.get("pst_on_cycle") is not True:
        errors.append("pst_not_on_cycle")
    if not _is_zero(record.get("direct_tap_cost")) or not _is_zero(
        row.get("tap_cost")
    ):
        errors.append("tap_cost_not_zero")

    expected_selector_count = config.pst_count * len(config.tap_values)
    expected_cartesian_count = len(config.tap_values) ** config.pst_count
    if row.get("selector_encoding") != "factorized_per_pst_one_hot":
        errors.append("selector_encoding_mismatch")
    if row.get("selector_binary_count") != expected_selector_count:
        errors.append("selector_count_mismatch")
    if row.get("cartesian_tap_vector_count") != expected_cartesian_count:
        errors.append("cartesian_count_mismatch")
    if row.get("active_path_uses_exhaustive_truth") is not False:
        errors.append("exhaustive_truth_path_forbidden")
    if row.get("active_path_materialized_tap_vectors") is not False:
        errors.append("cartesian_materialization_forbidden")
    if _positive_int_or_none(row.get("model_solve_count")) is None:
        errors.append("model_solve_count_missing")
    strict_status = row.get("strict_luo_status")
    integrated_status = row.get("integrated_kocuk_luo_status")
    if method == "B2":
        if strict_status != "NOT_APPLICABLE" or integrated_status != "NOT_APPLICABLE":
            errors.append("b2_algorithm_status_mismatch")
    else:
        if strict_status not in {"PASS", "PARTIAL"}:
            errors.append("strict_luo_status_missing")
        if method in {"B4", "B5", "M"} and integrated_status not in {
            "PASS",
            "PARTIAL",
        }:
            errors.append("integrated_kocuk_luo_status_missing")

    _audit_scenario_protocol(config, run_configuration, errors)
    _audit_resource_protocol(config, method, row, run_configuration, errors)
    planned_reference = _matrix_option_values(
        config.matrix_arguments,
        "--placement-reference-artifact",
    )
    if planned_reference:
        if run_configuration.get("placement_reference_artifact") != planned_reference[0]:
            errors.append("placement_reference_mismatch")
        reference_sha = run_configuration.get("placement_reference_sha256")
        if (
            not isinstance(reference_sha, str)
            or re.fullmatch(r"[0-9a-f]{64}", reference_sha) is None
        ):
            errors.append("placement_reference_sha256_missing")


def _audit_scenario_protocol(config, run_configuration, errors):
    expected_count = config.scenario_count
    if run_configuration.get("scenario_count_declared") != expected_count:
        errors.append("scenario_count_mismatch")
    if run_configuration.get("scenario_count_active") != expected_count:
        errors.append("active_scenario_count_mismatch")
    if run_configuration.get("scenario_definition_kind") != config.scenario_kind:
        errors.append("scenario_kind_mismatch")
    names = _json_array(run_configuration.get("scenario_names_json"))
    if (
        names is None
        or len(names) != expected_count
        or any(not isinstance(name, str) or not name for name in names)
        or len(set(names)) != expected_count
    ):
        errors.append("scenario_names_invalid")
    multipliers = _json_numeric_tuple(
        run_configuration.get("scenario_load_multipliers_json")
    )
    if (
        multipliers is None
        or len(multipliers) != expected_count
        or any(value <= 0.0 for value in multipliers)
    ):
        errors.append("scenario_multipliers_invalid")
    probabilities = _json_numeric_tuple(
        run_configuration.get("nominal_probabilities_json")
    )
    if (
        probabilities is None
        or len(probabilities) != expected_count
        or any(value <= 0.0 for value in probabilities)
        or not math.isclose(sum(probabilities), 1.0, abs_tol=1e-12)
    ):
        errors.append("scenario_probabilities_invalid")
    if config.scenario_kind == "uniform_scalar":
        expected_multipliers = _matrix_float_tuple(
            config.matrix_arguments,
            "--scenario-load-multipliers",
        )
        expected_probabilities = _matrix_float_tuple(
            config.matrix_arguments,
            "--nominal-probabilities",
        )
        if not _same_float_tuple(multipliers, expected_multipliers):
            errors.append("scenario_multipliers_mismatch")
        if not _same_float_tuple(probabilities, expected_probabilities):
            errors.append("scenario_probabilities_mismatch")
    elif (
        run_configuration.get("scenario_set_fingerprint") is None
        or run_configuration.get("scenario_power_factor_convention")
        != "same_bus_multiplier_for_pd_and_qd"
    ):
        errors.append("spatial_scenario_provenance_missing")
    expected_radius = _required_nonnegative_matrix_float(
        config.matrix_arguments,
        "--total-variation-radius",
    )
    if not _same_float(run_configuration.get("total_variation_radius"), expected_radius):
        errors.append("total_variation_radius_mismatch")
    if (
        run_configuration.get("total_variation_radius_convention")
        != "l1_probability_distance"
    ):
        errors.append("total_variation_convention_mismatch")


def _audit_resource_protocol(config, method, row, run_configuration, errors):
    core_budget = config.comparison_core_budget
    workers = min(core_budget, config.scenario_count)
    threads = core_budget // workers
    maximum_ac_threads = workers * threads
    backend = "spawn_process" if workers > 1 else "sequential"
    if run_configuration.get("comparison_core_budget") != core_budget:
        errors.append("comparison_core_budget_mismatch")
    if (
        run_configuration.get("comparison_resource_policy")
        != "stagewise_concurrency_not_above_declared_core_budget"
    ):
        errors.append("comparison_resource_policy_mismatch")
    if row.get("declared_core_budget") != core_budget:
        errors.append("row_core_budget_mismatch")
    expected_row = {
        "scenario_parallel_workers_requested": workers,
        "scenario_parallel_workers_effective": workers,
        "scenario_parallel_backend": backend,
        "ac_solver_threads_per_worker": threads,
    }
    for key, expected in expected_row.items():
        if row.get(key) != expected:
            errors.append(f"row_resource_mismatch:{key}")
    if method == "B2":
        expected_configuration = {
            "direct_misocp_solver_threads": core_budget,
            "direct_ac_parallel_workers": workers,
            "direct_ac_parallel_backend": backend,
            "direct_ac_solver_threads_per_worker": threads,
            "direct_maximum_concurrent_solver_threads": core_budget,
        }
        if row.get("primary_solver_threads") != core_budget:
            errors.append("b2_misocp_thread_mismatch")
        if row.get("parallel_stage") != "selected_tap_ac_recovery":
            errors.append("b2_parallel_stage_mismatch")
        for option, key in (
            ("--direct-pobbt-time-limit-seconds", "direct_pobbt_time_limit_seconds"),
            ("--direct-time-limit-seconds", "direct_time_limit_seconds"),
            ("--direct-ac-time-limit-seconds", "direct_ac_time_limit_seconds"),
        ):
            if not _same_float(
                run_configuration.get(key),
                _required_positive_matrix_float(config.matrix_arguments, option),
            ):
                errors.append(f"method_budget_mismatch:{key}")
    else:
        expected_configuration = {
            "scenario_parallel_workers": workers,
            "scenario_parallel_backend": backend,
            "ac_solver_threads_per_worker": threads,
            "maximum_concurrent_ac_solver_threads": maximum_ac_threads,
            "scenario_parallel_stage_policy": (
                "scenario_preprocessing_and_fixed_tap_oracles"
            ),
            "luo_initial_tap_policy": "zero_tap_then_master",
        }
        if row.get("primary_solver_threads") != threads:
            errors.append("luo_primary_thread_mismatch")
        if row.get("parallel_stage") != (
            "scenario_preprocessing_and_fixed_tap_oracles"
        ):
            errors.append("luo_parallel_stage_mismatch")
        for option, key in (
            ("--luo-max-wall-seconds", "luo_max_wall_seconds"),
            ("--oracle-ac-time-limit-seconds", "oracle_ac_time_limit_seconds"),
            ("--perspective-obbt-wall-fraction", "perspective_obbt_wall_fraction"),
        ):
            if not _same_float(
                run_configuration.get(key),
                _required_positive_matrix_float(config.matrix_arguments, option),
            ):
                errors.append(f"method_budget_mismatch:{key}")
        maximum_nodes = _matrix_integer(config.matrix_arguments, "--max-spatial-nodes")
        if run_configuration.get("max_spatial_nodes_requested") != maximum_nodes:
            errors.append("method_budget_mismatch:max_spatial_nodes_requested")
        effective = _json_object(
            run_configuration.get("effective_main_loop_max_spatial_nodes_by_method")
        )
        expected_nodes = 1 if method in {"B3", "B5"} else maximum_nodes
        if effective is None or effective.get(method) != expected_nodes:
            errors.append("effective_spatial_node_budget_mismatch")
        if method == "M":
            continuation_fraction = _required_positive_matrix_float(
                config.matrix_arguments,
                "--spatial-continuation-wall-fraction",
            )
            if run_configuration.get("m_root_first_schedule") != (
                "b5_equivalent_root_cut_then_same_tree_continuation"
            ):
                errors.append("m_root_first_schedule_mismatch")
            if not _same_float(
                run_configuration.get("spatial_continuation_wall_fraction"),
                continuation_fraction,
            ):
                errors.append("m_continuation_fraction_mismatch")
            if not _same_float(
                row.get("spatial_continuation_wall_fraction"),
                continuation_fraction,
            ):
                errors.append("m_row_continuation_fraction_mismatch")
            if not _positive_int_or_none(row.get("root_first_cglp_cuts")):
                errors.append("m_root_first_cut_missing")
            if not _positive_int_or_none(row.get("root_snapshot_oracles")):
                errors.append("m_root_snapshot_missing")
            if not _positive_int_or_none(row.get("branching_oracles")):
                errors.append("m_spatial_branching_missing")
            if not _positive_int_or_none(
                row.get("spatial_refinement_cglp_cuts")
            ):
                errors.append("m_spatial_refinement_cut_missing")
            if not _positive_finite_or_none(
                row.get("root_phase_work_seconds")
            ):
                errors.append("m_root_phase_work_missing")
            if not _positive_finite_or_none(
                row.get("branch_phase_work_seconds")
            ):
                errors.append("m_branch_phase_work_missing")
    for key, expected in expected_configuration.items():
        if run_configuration.get(key) != expected:
            errors.append(f"configuration_resource_mismatch:{key}")


@dataclass(frozen=True)
class G3MethodSummary:
    method: str
    expected_runs: int
    eligible_runs: int
    median_gap_percent: float | None
    median_wall_seconds: float | None
    median_process_wall_seconds: float | None
    median_peak_memory_mb: float | None
    median_scenario_oracle_calls: float | None


@dataclass(frozen=True)
class G3PairwiseComparison:
    comparator: str
    proposed_method: str
    expected_pairs: int
    eligible_pairs: int
    median_gap_improvement_pp: float | None
    median_wall_speedup_fraction: float | None
    median_oracle_reduction: float | None
    positive_metrics: tuple[str, ...]
    conclusion: str


@dataclass(frozen=True)
class PGLibG3CampaignReport:
    status: str
    campaign_id: str
    plan_fingerprint: str
    expected_timed_runs: int
    observed_timed_runs: int
    eligible_timed_runs: int
    integrity_errors: tuple[str, ...]
    method_summaries: tuple[G3MethodSummary, ...]
    pairwise_comparisons: tuple[G3PairwiseComparison, ...]
    instance_conclusion: str
    trans_g3_status: str
    observations: tuple[G3ArtifactObservation, ...]

    def to_record(self) -> dict[str, object]:
        return {
            "status": self.status,
            "campaign_id": self.campaign_id,
            "plan_fingerprint": self.plan_fingerprint,
            "expected_timed_runs": self.expected_timed_runs,
            "observed_timed_runs": self.observed_timed_runs,
            "eligible_timed_runs": self.eligible_timed_runs,
            "integrity_errors": list(self.integrity_errors),
            "method_summaries": [
                asdict(summary) for summary in self.method_summaries
            ],
            "pairwise_comparisons": [
                {
                    **asdict(comparison),
                    "positive_metrics": list(comparison.positive_metrics),
                }
                for comparison in self.pairwise_comparisons
            ],
            "instance_conclusion": self.instance_conclusion,
            "trans_g3_status": self.trans_g3_status,
            "observations": [
                observation.to_record() for observation in self.observations
            ],
        }

    def to_json(self) -> str:
        return json.dumps(
            self.to_record(),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        ) + "\n"

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, object],
    ) -> PGLibG3CampaignReport:
        try:
            return cls(
                status=record["status"],
                campaign_id=record["campaign_id"],
                plan_fingerprint=record["plan_fingerprint"],
                expected_timed_runs=record["expected_timed_runs"],
                observed_timed_runs=record["observed_timed_runs"],
                eligible_timed_runs=record["eligible_timed_runs"],
                integrity_errors=tuple(record["integrity_errors"]),
                method_summaries=tuple(
                    G3MethodSummary(**item)
                    for item in record["method_summaries"]
                ),
                pairwise_comparisons=tuple(
                    G3PairwiseComparison(
                        **{
                            **item,
                            "positive_metrics": tuple(item["positive_metrics"]),
                        }
                    )
                    for item in record["pairwise_comparisons"]
                ),
                instance_conclusion=record["instance_conclusion"],
                trans_g3_status=record["trans_g3_status"],
                observations=tuple(
                    G3ArtifactObservation.from_record(item)
                    for item in record["observations"]
                ),
            )
        except (KeyError, TypeError) as exc:
            raise ValueError("G3 campaign report record is incomplete") from exc


def analyze_g3_campaign(
    plan: G3CampaignPlan,
    observations: Sequence[G3ArtifactObservation],
) -> PGLibG3CampaignReport:
    timed_specs = tuple(run for run in plan.runs if run.phase == "TIMED")
    observed = tuple(observations)
    errors: list[str] = []
    by_run_id: dict[str, G3ArtifactObservation] = {}
    for observation in observed:
        if observation.run_id in by_run_id:
            errors.append(f"duplicate_observation:{observation.run_id}")
        by_run_id[observation.run_id] = observation
    expected_ids = {run.run_id for run in timed_specs}
    for run_id in sorted(expected_ids - set(by_run_id)):
        errors.append(f"missing_observation:{run_id}")
    for run_id in sorted(set(by_run_id) - expected_ids):
        errors.append(f"unexpected_observation:{run_id}")
    eligible = tuple(
        observation
        for observation in observed
        if observation.run_id in expected_ids and observation.eligible
    )
    expected_observations = tuple(
        observation for observation in observed
        if observation.run_id in expected_ids
    )
    study_signatures = {
        observation.study_signature for observation in expected_observations
        if observation.study_signature is not None
    }
    scenario_signatures = {
        observation.scenario_signature
        for observation in expected_observations
        if observation.scenario_signature is not None
    }
    if len(study_signatures) > 1:
        errors.append("study_identity_mismatch")
    if len(scenario_signatures) > 1:
        errors.append("scenario_identity_mismatch")
    if any(not observation.eligible for observation in observed):
        errors.append("ineligible_timed_observation")
    summaries = tuple(
        _method_summary(
            method,
            plan.config.timed_repetition_count,
            tuple(item for item in eligible if item.method == method),
        )
        for method in plan.config.methods
    )
    pairwise = tuple(
        _pairwise_comparison(plan, comparator, by_run_id)
        for comparator in plan.config.methods
        if comparator != "M"
    )
    required_pairs = {
        item.comparator: item for item in pairwise
        if item.comparator in plan.config.required_comparators
    }
    integrity_complete = (
        not errors
        and len(observed) == len(timed_specs)
        and len(eligible) == len(timed_specs)
    )
    if (
        not integrity_complete
        or set(required_pairs) != set(plan.config.required_comparators)
    ):
        instance_conclusion = "PARTIAL"
    elif any(item.conclusion == "PARTIAL" for item in required_pairs.values()):
        instance_conclusion = "PARTIAL"
    elif all(item.conclusion == "POSITIVE" for item in required_pairs.values()):
        instance_conclusion = "POSITIVE"
    else:
        instance_conclusion = "NEGATIVE"
    return PGLibG3CampaignReport(
        status="PASS" if integrity_complete else "PARTIAL",
        campaign_id=plan.config.campaign_id,
        plan_fingerprint=plan.fingerprint,
        expected_timed_runs=len(timed_specs),
        observed_timed_runs=len(observed),
        eligible_timed_runs=len(eligible),
        integrity_errors=tuple(errors),
        method_summaries=summaries,
        pairwise_comparisons=pairwise,
        instance_conclusion=instance_conclusion,
        trans_g3_status="NOT_COMPLETE_SINGLE_INSTANCE",
        observations=observed,
    )


@dataclass(frozen=True)
class G3SuiteAssessment:
    status: str
    expected_campaign_ids: tuple[str, ...]
    complete_instance_count: int
    positive_instance_count: int
    required_positive_count: int
    missing_campaign_ids: tuple[str, ...]
    partial_campaign_ids: tuple[str, ...]

    def to_record(self) -> dict[str, object]:
        return {
            **asdict(self),
            "expected_campaign_ids": list(self.expected_campaign_ids),
            "missing_campaign_ids": list(self.missing_campaign_ids),
            "partial_campaign_ids": list(self.partial_campaign_ids),
        }


def assess_g3_suite(
    reports: Sequence[PGLibG3CampaignReport],
    *,
    expected_campaign_ids: Sequence[str],
) -> G3SuiteAssessment:
    expected = tuple(expected_campaign_ids)
    if len(expected) < 3 or len(frozenset(expected)) != len(expected):
        raise ValueError("G3 suite requires at least three unique campaigns")
    by_id = {report.campaign_id: report for report in reports}
    if len(by_id) != len(tuple(reports)):
        raise ValueError("G3 suite reports must have unique campaign ids")
    unexpected = set(by_id) - set(expected)
    if unexpected:
        raise ValueError(f"unexpected G3 campaign reports: {unexpected}")
    missing = tuple(item for item in expected if item not in by_id)
    partial = tuple(
        item for item in expected
        if item in by_id and (
            by_id[item].status != "PASS"
            or by_id[item].instance_conclusion == "PARTIAL"
        )
    )
    complete = tuple(
        by_id[item] for item in expected
        if item in by_id
        and by_id[item].status == "PASS"
        and by_id[item].instance_conclusion in {"POSITIVE", "NEGATIVE"}
    )
    positive = sum(
        report.instance_conclusion == "POSITIVE" for report in complete
    )
    required = len(expected) // 2 + 1
    status = (
        "PARTIAL"
        if missing or partial or len(complete) != len(expected)
        else "PASS" if positive >= required else "FAIL"
    )
    return G3SuiteAssessment(
        status=status,
        expected_campaign_ids=expected,
        complete_instance_count=len(complete),
        positive_instance_count=positive,
        required_positive_count=required,
        missing_campaign_ids=missing,
        partial_campaign_ids=partial,
    )


def render_g3_campaign_report(report: PGLibG3CampaignReport) -> str:
    lines = [
        "# PGLib G3 Campaign",
        "",
        f"Status: {report.status}",
        f"Instance conclusion: {report.instance_conclusion}",
        f"Transactions G3 status: {report.trans_g3_status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `experiment_campaign_report`",
        "- verification_scope: `single_predeclared_g3_instance`",
        f"- campaign_id: `{report.campaign_id}`",
        f"- plan_fingerprint: `{report.plan_fingerprint}`",
        "- limitation: `single instance cannot close the cross-instance G3 gate`",
        "",
        "## Coverage",
        "",
        f"- expected_timed_runs: `{report.expected_timed_runs}`",
        f"- observed_timed_runs: `{report.observed_timed_runs}`",
        f"- eligible_timed_runs: `{report.eligible_timed_runs}`",
        f"- integrity_errors: `{list(report.integrity_errors)}`",
        "",
        "## Method Medians",
        "",
        "| Method | Eligible/expected | Gap (%) | Method wall (s) | Process wall (s) | Peak memory (MB) | Scenario oracles |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in report.method_summaries:
        lines.append(
            f"| {item.method} | {item.eligible_runs}/{item.expected_runs} | "
            f"{_number_text(item.median_gap_percent)} | "
            f"{_number_text(item.median_wall_seconds)} | "
            f"{_number_text(item.median_process_wall_seconds)} | "
            f"{_number_text(item.median_peak_memory_mb)} | "
            f"{_number_text(item.median_scenario_oracle_calls)} |"
        )
    lines.extend((
        "",
        "## Paired M Comparisons",
        "",
        "Positive gap improvement means M has a smaller gap; positive wall "
        "speedup means M is faster; positive oracle reduction means M uses "
        "fewer scenario oracles.",
        "",
        "| Comparator | Pairs | Gap improvement (pp) | Wall speedup | Oracle reduction | Positive metrics | Conclusion |",
        "| --- | ---: | ---: | ---: | ---: | --- | --- |",
    ))
    for item in report.pairwise_comparisons:
        lines.append(
            f"| {item.comparator} | {item.eligible_pairs}/{item.expected_pairs} | "
            f"{_number_text(item.median_gap_improvement_pp)} | "
            f"{_number_text(item.median_wall_speedup_fraction)} | "
            f"{_number_text(item.median_oracle_reduction)} | "
            f"{', '.join(item.positive_metrics) or 'none'} | "
            f"{item.conclusion} |"
        )
    lines.extend((
        "",
        "## Interpretation",
        "",
        "Warm-up runs are excluded. Timed runs are paired by repetition after",
        "a seeded cyclic method-order rotation. Artifact eligibility requires",
        "identical study/scenario identities, the declared common-core ledger,",
        "finite anytime bounds, physical AC audits, and peak-memory accounting.",
        "A POSITIVE instance must improve over B2-B5 under the frozen",
        "thresholds. For B2, only gap or wall is an admissible claim metric;",
        "scenario-oracle counts are not comparable to direct extensive-form",
        "work. Transactions-level G3 requires a predeclared majority over",
        "at least three complete nontrivial instance campaigns.",
    ))
    return "\n".join(lines) + "\n"


def _method_summary(method, expected, observations):
    return G3MethodSummary(
        method=method,
        expected_runs=expected,
        eligible_runs=len(observations),
        median_gap_percent=_median_field(observations, "gap_percent"),
        median_wall_seconds=_median_field(observations, "wall_seconds"),
        median_process_wall_seconds=_median_field(
            observations,
            "process_wall_seconds",
        ),
        median_peak_memory_mb=_median_field(observations, "peak_memory_mb"),
        median_scenario_oracle_calls=_median_field(
            observations,
            "scenario_oracle_calls",
        ),
    )


def _pairwise_comparison(plan, comparator, by_run_id):
    gaps: list[float] = []
    speedups: list[float] = []
    oracle_reductions: list[float] = []
    for repetition in range(1, plan.config.timed_repetition_count + 1):
        comparator_id = f"rep-{repetition:02d}-{comparator.lower()}"
        proposed_id = f"rep-{repetition:02d}-m"
        left = by_run_id.get(comparator_id)
        right = by_run_id.get(proposed_id)
        if left is None or right is None or not left.eligible or not right.eligible:
            continue
        gaps.append(float(left.gap_percent - right.gap_percent))
        speedups.append(float(
            (left.wall_seconds - right.wall_seconds) / left.wall_seconds
        ))
        oracle_reductions.append(float(
            left.scenario_oracle_calls - right.scenario_oracle_calls
        ))
    expected = plan.config.timed_repetition_count
    if len(gaps) != expected:
        return G3PairwiseComparison(
            comparator=comparator,
            proposed_method="M",
            expected_pairs=expected,
            eligible_pairs=len(gaps),
            median_gap_improvement_pp=None,
            median_wall_speedup_fraction=None,
            median_oracle_reduction=None,
            positive_metrics=(),
            conclusion="PARTIAL",
        )
    gap_gain = float(median(gaps))
    wall_gain = float(median(speedups))
    oracle_gain = float(median(oracle_reductions))
    gap_noninferior = (
        gap_gain >= -plan.config.gap_noninferiority_tolerance_pp
    )
    wall_noninferior = (
        wall_gain >= -plan.config.wall_noninferiority_tolerance_fraction
    )
    positive: list[str] = []
    if gap_gain >= plan.config.minimum_gap_improvement_pp:
        positive.append("gap")
    if (
        wall_gain >= plan.config.minimum_wall_speedup_fraction
        and gap_noninferior
    ):
        positive.append("wall")
    if (
        comparator != "B2"
        and oracle_gain >= plan.config.minimum_oracle_reduction
        and gap_noninferior
        and wall_noninferior
    ):
        positive.append("scenario_oracles")
    return G3PairwiseComparison(
        comparator=comparator,
        proposed_method="M",
        expected_pairs=expected,
        eligible_pairs=len(gaps),
        median_gap_improvement_pp=gap_gain,
        median_wall_speedup_fraction=wall_gain,
        median_oracle_reduction=oracle_gain,
        positive_metrics=tuple(positive),
        conclusion="POSITIVE" if positive else "NEGATIVE",
    )


def _matrix_option_values(arguments, option):
    values: list[str] = []
    index = 0
    while index < len(arguments):
        token = arguments[index]
        if token == option:
            if index + 1 >= len(arguments):
                raise ValueError(f"matrix option {option} requires a value")
            values.append(arguments[index + 1])
            index += 2
            continue
        prefix = option + "="
        if token.startswith(prefix):
            values.append(token[len(prefix):])
        index += 1
    return tuple(values)


def _single_matrix_option(arguments, option):
    values = _matrix_option_values(arguments, option)
    if len(values) != 1:
        raise ValueError(f"matrix option {option} must occur exactly once")
    return values[0]


def _required_positive_matrix_float(arguments, option):
    raw = _single_matrix_option(arguments, option)
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"matrix option {option} must be finite and positive") from exc
    if not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"matrix option {option} must be finite and positive")
    return value


def _required_nonnegative_matrix_float(arguments, option):
    raw = _single_matrix_option(arguments, option)
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            f"matrix option {option} must be finite and nonnegative"
        ) from exc
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(f"matrix option {option} must be finite and nonnegative")
    return value


def _matrix_integer(arguments, option):
    raw = _single_matrix_option(arguments, option)
    try:
        return int(raw)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"matrix option {option} must be an integer") from exc


def _matrix_float_tuple(arguments, option):
    raw = _single_matrix_option(arguments, option)
    try:
        tokens = tuple(value.strip() for value in raw.split(","))
        if not tokens or any(not token for token in tokens):
            raise ValueError
        values = tuple(float(token) for token in tokens)
    except (AttributeError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            f"matrix option {option} must be comma-separated finite numbers"
        ) from exc
    if any(not math.isfinite(value) for value in values):
        raise ValueError(
            f"matrix option {option} must be comma-separated finite numbers"
        )
    return values


def _json_array(value):
    if not isinstance(value, str):
        return None
    try:
        result = json.loads(value)
    except json.JSONDecodeError:
        return None
    return result if isinstance(result, list) else None


def _json_object(value):
    if not isinstance(value, str):
        return None
    try:
        result = json.loads(value)
    except json.JSONDecodeError:
        return None
    return result if isinstance(result, dict) else None


def _json_numeric_tuple(value):
    items = _json_array(value)
    if items is None or any(
        isinstance(item, bool)
        or not isinstance(item, (int, float))
        or not math.isfinite(item)
        for item in items
    ):
        return None
    return tuple(float(item) for item in items)


def _same_float(left, right):
    if (
        isinstance(left, bool)
        or not isinstance(left, (int, float))
        or isinstance(right, bool)
        or not isinstance(right, (int, float))
    ):
        return False
    return math.isfinite(left) and math.isfinite(right) and math.isclose(
        float(left),
        float(right),
        rel_tol=1e-12,
        abs_tol=1e-12,
    )


def _same_float_tuple(left, right):
    return (
        left is not None
        and right is not None
        and len(left) == len(right)
        and all(_same_float(a, b) for a, b in zip(left, right))
    )


def _record_fingerprint(record):
    payload = json.dumps(
        record,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _positive_integer(value, label):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _positive_finite(value, label):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0.0
    ):
        raise ValueError(f"{label} must be finite and positive")
    return float(value)


def _nonnegative_finite(value, label):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0.0
    ):
        raise ValueError(f"{label} must be finite and nonnegative")
    return float(value)


def _is_zero(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value) and abs(float(value)) <= 1e-12


def _finite_float_or_none(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _positive_finite_or_none(value):
    result = _finite_float_or_none(value)
    return result if result is not None and result > 0.0 else None


def _positive_int_or_none(value):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return value


def _nonnegative_int_or_none(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _integer_tuple(value):
    if not isinstance(value, list) or any(
        isinstance(item, bool) or not isinstance(item, int) for item in value
    ):
        return ()
    return tuple(value)


def _median_field(observations, field):
    values = tuple(
        getattr(observation, field)
        for observation in observations
        if getattr(observation, field) is not None
    )
    return float(median(values)) if values else None


def _number_text(value):
    return "NA" if value is None else f"{value:.6f}"
