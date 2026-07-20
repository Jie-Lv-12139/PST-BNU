from pathlib import Path
from unittest.mock import patch

from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
    load_physical_go_gate,
)


def test_m_gate_loader_never_opens_full_prescreen_artifact():
    bundle = build_preregistered_physical_bundle()
    original = Path.read_bytes

    def guarded_read(path):
        assert path.name != "pst_13tap_physical_prescreen_v1.json"
        return original(path)

    with patch.object(Path, "read_bytes", guarded_read):
        gate, gate_path, gate_sha256 = load_physical_go_gate(bundle)
    assert gate["authorization"] == "GO"
    assert gate_path == (
        ROOT / "results" / "experiments" / "pst_13tap_physical_go_gate_v1.json"
    )
    assert len(gate_sha256) == 64


def test_m_gate_rejects_optimizer_information(tmp_path):
    bundle = build_preregistered_physical_bundle()
    leaking_gate = tmp_path / "gate.json"
    leaking_gate.write_text(
        "{\"authorization\": \"GO\", \"tap_vector\": [4, 0]}\n",
        encoding="utf-8",
    )
    try:
        load_physical_go_gate(bundle, leaking_gate)
    except ValueError as exc:
        assert "non-firewalled fields" in str(exc)
    else:
        raise AssertionError("gate loader accepted optimizer information")
