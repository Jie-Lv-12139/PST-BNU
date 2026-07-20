import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCREEN = ROOT / "results" / "experiments" / "pst_13tap_physical_prescreen_v1.json"
GATE = ROOT / "results" / "experiments" / "pst_13tap_physical_go_gate_v1.json"


def test_prescreen_authorizes_heavy_run_with_large_margin():
    record = json.loads(SCREEN.read_text(encoding="utf-8"))
    assert record["status"] == "PASS_GO"
    assert record["go_gate"] == "GO"
    assert record["zero_tap"]["all_scenarios_original_ac_pass"]
    assert record["best_far_sentinel"]["far"]
    assert record["best_far_sentinel"]["all_scenarios_original_ac_pass"]
    assert record["best_far_absolute_improvement"] >= 100.0
    assert record["best_far_relative_improvement"] >= 0.01
    assert record["worker_failures"] == 0
    assert record["ac_oracle_calls"] == 52


def test_go_gate_releases_only_boolean_authorization_and_hashes():
    gate = json.loads(GATE.read_text(encoding="utf-8"))
    assert gate["authorization"] == "GO"
    assert set(gate) == {
        "schema_version",
        "authorization",
        "preregistration_sha256",
        "scenario_set_fingerprint",
        "prescreen_artifact_sha256",
    }
    assert not any(
        token in key
        for key in gate
        for token in ("tap", "objective", "bound", "point", "cut", "warm")
    )
    assert hashlib.sha256(SCREEN.read_bytes()).hexdigest() == gate[
        "prescreen_artifact_sha256"
    ]
