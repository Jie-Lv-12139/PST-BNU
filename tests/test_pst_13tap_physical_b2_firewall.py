from pathlib import Path
from unittest.mock import patch

from experiments import run_pst_13tap_physical_b2 as b2_cli


def test_b2_input_loader_never_opens_main_method_artifacts():
    original_bytes = Path.read_bytes
    original_text = Path.read_text

    def guarded_bytes(path):
        assert path.name not in b2_cli._FORBIDDEN_MAIN_ARTIFACTS
        return original_bytes(path)

    def guarded_text(path, *args, **kwargs):
        assert path.name not in b2_cli._FORBIDDEN_MAIN_ARTIFACTS
        return original_text(path, *args, **kwargs)

    with patch.object(Path, "read_bytes", guarded_bytes), patch.object(
        Path, "read_text", guarded_text
    ):
        bundle, config, zero = b2_cli._comparator_inputs()
    assert bundle.registration["independent_comparator"]["label"] == (
        "B2_SHARED_FACTORIZED_SELECTOR"
    )
    assert config["initialization"] == "zero_tap_ac_only"
    assert zero == (0, 0)


def test_b2_runner_records_a_literal_zero_baseline_interpretation():
    source = Path(b2_cli.__file__).read_text(encoding="utf-8")
    assert "zero_tap_original_ac_baseline_only" in source
    assert "direct_misocp_warm_start_injected" in source
    assert "methods=(\"B2\",)" in source
