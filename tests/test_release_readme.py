from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_release_readme_preserves_status_and_reproduction_entrypoints():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    normalized = " ".join(readme.split())

    assert "PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE" in readme
    assert "PARTIAL_PUBLIC_RELEASE_METADATA" in readme
    assert "strict Luo and integrated Kocuk-Luo" in readme
    assert "remain `PARTIAL`" in readme
    assert "38 of 169" in readme
    assert "greater than 100 PGLib objective-cost units" in normalized
    assert "experiments/verify_tpwrs_release.py" in readme
    assert "PASS_FROZEN_ARTIFACT_INTEGRITY" in readme
    assert "experiments/build_tpwrs_reproducibility_manifest.py" in readme
    assert "tests/test_matpower_luo_decomposition.py" in readme
    assert "Do not rerun them merely to check the repository" in normalized
    assert "submission_ready = false" in readme
    assert "docs/public_release_hygiene.md" in readme
    assert "should not be pushed directly to GitHub" in normalized


def test_release_test_requirements_extend_the_frozen_solver_environment():
    requirements = (ROOT / "requirements-test.txt").read_text(
        encoding="utf-8"
    ).splitlines()

    assert requirements == [
        "-r requirements-conic.txt",
        "pytest==9.1.1",
    ]
