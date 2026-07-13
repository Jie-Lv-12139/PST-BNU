import json
import unittest

from experiments.run_pglib_case30_truth_closure_scheme_a import (
    OUTPUT_JSON,
    PARENT_PATH,
    _parent_ac_results,
    _surviving_taps,
)


class Case30TruthClosureSchemeATests(unittest.TestCase):
    def test_committed_scheme_a_artifact_closes_truth_without_uncertified_cuts(self):
        payload = json.loads(OUTPUT_JSON.read_text(encoding="utf-8"))
        audit = payload["truth_tap_audit"]

        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["tap_cost"], 0.0)
        self.assertEqual(
            payload["certificate_acceptance_rule"],
            "native_gurobi_objbound_plus_psd_sep_s_plus_normalized_coverage",
        )
        self.assertEqual(audit["certified_truth_tap_vector"], [1, -1])
        self.assertTrue(audit["objective_gap_closed"])
        self.assertTrue(audit["tap_identity_certified"])
        self.assertEqual(audit["surviving_tap_vectors"], [[1, -1]])
        self.assertLessEqual(audit["gap_percent"], 0.1)
        for certificate in payload["kocuk_bound_certificates"]:
            self.assertEqual(certificate["cycle_mccormick_cut_count"], 0)
            self.assertEqual(
                certificate["cycle_discretized_mccormick_cut_count"],
                0,
            )
            self.assertGreaterEqual(certificate["min_cycle_sdp_eigenvalue"], 0.0)

    def test_parent_artifact_reconstructs_full_domain_and_three_survivors(self):
        payload = json.loads(PARENT_PATH.read_text(encoding="utf-8"))

        results = _parent_ac_results(payload)

        self.assertEqual(len(results), 9)
        self.assertEqual(_surviving_taps(results), ((1, -1), (1, 0), (1, 1)))
        self.assertTrue(all(result.status == "TIME_LIMIT_WITH_SOLUTION" for result in results))

    def test_parent_artifact_rejects_nonzero_tap_cost(self):
        payload = json.loads(PARENT_PATH.read_text(encoding="utf-8"))
        tampered = {**payload, "direct_tap_cost": 1.0}

        with self.assertRaisesRegex(ValueError, "cost-free"):
            _parent_ac_results(tampered)

    def test_parent_artifact_requires_the_exact_cartesian_tap_domain(self):
        payload = json.loads(PARENT_PATH.read_text(encoding="utf-8"))
        audit = payload["truth_tap_audit"]
        rows = [dict(row) for row in audit["tap_rows"]]
        rows[0] = {**rows[0], "tap_vector": [2, 2]}
        tampered = {
            **payload,
            "truth_tap_audit": {**audit, "tap_rows": rows},
        }

        with self.assertRaisesRegex(ValueError, "exact nine-vector tap domain"):
            _parent_ac_results(tampered)


if __name__ == "__main__":
    unittest.main()
