import json
import unittest

from experiments.run_pglib_case30_truth_closure_scheme_a import (
    PARENT_PATH,
    _parent_ac_results,
    _surviving_taps,
)


class Case30TruthClosureSchemeATests(unittest.TestCase):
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
