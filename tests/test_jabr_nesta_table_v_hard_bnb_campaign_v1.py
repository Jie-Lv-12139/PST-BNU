import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GROUP_RUNNER = ROOT / "experiments/run_jabr_nesta_table_v_hard_bnb_group_v1.py"
CAMPAIGN_RUNNER = ROOT / "experiments/run_jabr_nesta_table_v_hard_bnb_campaign_v1.py"
PREREGISTRATION = ROOT / "experiments/jabr_nesta_table_v_hard_bnb_campaign_v1_preregistration.json"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class JabrTableVHardBNBCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.group_runner = _load(GROUP_RUNNER, "jabr_hard_bnb_group")
        cls.campaign_runner = _load(CAMPAIGN_RUNNER, "jabr_hard_bnb_campaign")
        cls.registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))

    def test_registration_freezes_complete_core_groups_and_ten_hour_stop(self):
        self.assertEqual(
            self.registration["status"], "FROZEN_BEFORE_FORMAL_EXECUTION"
        )
        self.assertEqual(
            self.registration["stop_rule"]["minimum_total_evidenced_wall_seconds"],
            36000,
        )
        self.assertEqual(
            self.registration["validity_gates"]["complete_core_product"],
            [1, 4, 8],
        )
        for group in self.registration["group_order"]:
            self.assertEqual(sorted(group["execution_order"]), [1, 4, 8])

    def test_group_selection_is_short_matrix_driven_and_not_pst(self):
        methods = {group["method"] for group in self.registration["group_order"]}
        self.assertEqual(methods, {self.group_runner.METHOD_M, self.group_runner.EXACT_MIQCP})
        self.assertTrue(
            all("pst" not in group["case_key"].lower() for group in self.registration["group_order"])
        )
        self.assertIn("not the 4-PST", self.registration["purpose"])

    def test_stop_threshold_is_checked_without_requested_time_substitution(self):
        stop = self.campaign_runner._should_stop
        self.assertFalse(stop(35999.999, 36000.0))
        self.assertTrue(stop(36000.0, 36000.0))

    def test_certificate_gap_uses_own_verified_ac_objective(self):
        class Result:
            objective = 110.0

        audit = {"physical": True, "result_object": Result()}
        row = self.group_runner._certificate_metrics(100.0, audit)
        self.assertAlmostEqual(row["certified_gap_to_independent_ac"], 10.0 / 110.0)
        self.assertTrue(row["lower_bound_leq_independent_ac"])

    def test_missing_ac_audit_stays_partial(self):
        row = self.group_runner._certificate_metrics(100.0, None)
        self.assertIsNone(row["certified_gap_to_independent_ac"])
        self.assertIsNone(row["lower_bound_leq_independent_ac"])


if __name__ == "__main__":
    unittest.main()
