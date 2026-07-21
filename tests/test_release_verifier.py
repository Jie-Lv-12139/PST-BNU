from pathlib import Path

from experiments.verify_tpwrs_release import verify


ROOT = Path(__file__).resolve().parents[1]


def test_portable_release_verifier_accepts_the_frozen_package():
    result = verify(ROOT)

    assert result["status"] == "PASS_FROZEN_ARTIFACT_INTEGRITY"
    assert result["frozen_file_count"] == 38
    assert all(result["checks"].values())
    assert not result["current_platform_reexecution_claimed"]


def test_portable_release_verifier_rejects_missing_frozen_files(tmp_path):
    source = ROOT / "results/experiments"
    target = tmp_path / "results/experiments"
    target.mkdir(parents=True)
    for filename in (
        "tpwrs_reproducibility_manifest_v1.json",
        "tpwrs_reproducibility_manifest_v1.md",
    ):
        (target / filename).write_bytes((source / filename).read_bytes())

    result = verify(tmp_path)

    assert result["status"] == "FAIL_FROZEN_ARTIFACT_INTEGRITY"
    assert result["checks"]["manifest_hashes_verified"]
    assert not result["checks"]["frozen_file_hashes_verified"]
