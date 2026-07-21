import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


MANIFEST = (
    ROOT
    / "experiments"
    / "pst_13tap_physical_final_v4_erratum_v1.json"
)


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_erratum_manifest_is_hash_sealed():
    expected = (
        ROOT
        / "experiments"
        / "pst_13tap_physical_final_v4_erratum_v1.sha256"
    ).read_text(encoding="utf-8").split()[0]

    assert _sha256(MANIFEST) == expected


def test_erratum_changes_only_output_path_and_multitap_audit_kind():
    record = _load(MANIFEST)
    original_path = ROOT / record["immutable_original"]["path"]
    corrected_path = ROOT / record["corrected_entrypoint"]["path"]
    original = original_path.read_text(encoding="utf-8")
    corrected = corrected_path.read_text(encoding="utf-8")

    assert original.count('pst_13tap_physical_final_v4.json') == 1
    assert original.count('audit_kind="BASELINE"') == 1
    expected = original.replace(
        'pst_13tap_physical_final_v4.json',
        'pst_13tap_physical_final_v4_erratum.json',
        1,
    ).replace(
        'audit_kind="BASELINE"',
        'audit_kind="TRUTH"',
        1,
    )

    assert corrected == expected
    assert _sha256(original_path) == record["immutable_original"]["sha256"]
    assert _sha256(corrected_path) == record["corrected_entrypoint"]["sha256"]


def test_erratum_rechecks_frozen_inputs_and_recorded_outputs():
    record = _load(MANIFEST)

    for row in record["frozen_inputs"] + record["recorded_outputs"]:
        assert _sha256(ROOT / row["path"]) == row["sha256"]

    benefit = record["benefit_certificate_provenance"]
    assert _sha256(ROOT / benefit["preregistration_path"]) == (
        benefit["preregistration_sha256"]
    )
    assert _sha256(ROOT / benefit["runner_path"]) == benefit["runner_sha256"]


def test_recorded_e14_semantics_match_the_erratum_boundary():
    record = _load(MANIFEST)
    final = _load(ROOT / record["recorded_outputs"][0]["path"])
    benefit = _load(ROOT / record["recorded_outputs"][1]["path"])

    assert final["fresh_original_ac_audit"]["audit_kind"] == "TRUTH"
    assert [
        row["tap_vector"]
        for row in final["fresh_original_ac_audit"]["tap_rows"]
    ] == [[0, 0], [4, 0], [4, -5]]
    assert final["status"] == "PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE"
    assert final["scientific_checks"]["strict_luo"] is False
    assert final["scientific_checks"]["integrated_kocuk_luo"] is False
    assert benefit["status"] == (
        "PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE"
    )
    assert benefit["certified_benefit"]["lower_bound"] == 100.0
    assert benefit["certified_benefit"]["benefit_to_M_width_ratio"] > 500000.0
