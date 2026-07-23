import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _build_study,
)
from pst_decomp.matpower_uncertainty import (
    build_load_scenario_set_from_bus_factors,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_spatial_sensitivity_m_preflight_preregistration.json"
)
EXPECTED_SHA256 = (
    "1982298b11f27204bdffaa36bedfeacf1920676d84e6ae4719c2e4b0d97acad6"
)


class Case30SpatialSensitivityMPreflightProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.source = json.loads(
            (
                ROOT
                / cls.registration["training_factor"]["source_artifact_path"]
            ).read_text(encoding="utf-8")
        )
        cls.physical = build_preregistered_physical_bundle()
        cls.study = _build_study(cls.physical.study.network, (0, 5))

    def test_registration_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.registration["status"], "FROZEN_BEFORE_EXECUTION"
        )
        runner = self.registration["runner"]
        self.assertEqual(
            hashlib.sha256((ROOT / runner["path"]).read_bytes()).hexdigest(),
            runner["sha256"],
        )
        for item in self.registration["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )

    def test_train_factor_is_exactly_the_ac_selected_row(self):
        selected = self.source["ac_funnel"]["selected_probe"]
        config = self.registration["training_factor"]
        self.assertEqual(selected["recipient_bus_id"], 2)
        self.assertEqual(selected["total_load_share"], 0.2)
        self.assertEqual(
            selected["factor_record"]["factor_sha256"],
            config["factor_sha256"],
        )
        factors = tuple(selected["factor_record"]["bus_load_multipliers"])
        scenario_set = build_load_scenario_set_from_bus_factors(
            self.study,
            role="TRAIN",
            scenario_names=(config["scenario_name"],),
            bus_load_multiplier_rows=(factors,),
            nominal_probabilities=(1.0,),
            generator_name="case30_spatial_sensitivity_m_preflight_v1",
            generator_configuration={
                "source_artifact_sha256": config["source_artifact_sha256"],
                "recipient_bus_id": 2,
                "total_load_share": 0.2,
                "shift_mw": 56.68,
                "selection_scope": "TRAIN_M_preflight_only",
            },
        )
        self.assertEqual(
            scenario_set.scenarios[0].factor_sha256,
            config["factor_sha256"],
        )
        self.assertEqual(scenario_set.fingerprint, config["scenario_set_fingerprint"])

    def test_solver_architecture_matches_clean_v2_path(self):
        config = self.registration["m_configuration"]
        self.assertEqual(config["wall_seconds"], 1800.0)
        self.assertEqual(config["relative_gap_tolerance"], 0.02)
        self.assertEqual(config["max_spatial_nodes"], 7)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["ordinary_obbt_solver"], "GUROBI_NATIVE")
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertEqual(config["partition_transfer_mode"], "full")
        self.assertTrue(config["use_leaf_parametric_cuts"])
        self.assertTrue(config["persistent_master_required"])
        self.assertTrue(config["parallel_pobbt_required"])
        gates = self.registration["scientific_acceptance"]
        self.assertEqual(gates["far_tap_minimum_index"], 4)
        self.assertEqual(gates["maximum_combined_access_fraction"], 0.5)
        self.assertIn("strict_Luo_PASS", gates["hard_gates"])
        self.assertIn("integrated_Kocuk_Luo_PASS", gates["hard_gates"])

    def test_formal_factor_is_exactly_frozen_but_not_executed(self):
        train = tuple(
            self.source["ac_funnel"]["selected_probe"]["factor_record"][
                "bus_load_multipliers"
            ]
        )
        base = self.physical.scenarios.scenarios[1].bus_load_multipliers
        config = self.registration["formal_holdout"]
        factors = tuple(
            float(left) + float(config["shrink_weight"]) * (
                float(right) - float(left)
            )
            for left, right in zip(base, train)
        )
        scenario_set = build_load_scenario_set_from_bus_factors(
            self.study,
            role="TEST",
            scenario_names=(config["scenario_name"],),
            bus_load_multiplier_rows=(factors,),
            nominal_probabilities=(1.0,),
            generator_name="case30_spatial_sensitivity_formal_holdout_v1",
            generator_configuration={
                "source_train_factor_sha256": self.registration[
                    "training_factor"
                ]["factor_sha256"],
                "shrink_weight": 0.98,
                "recipient_bus_id": 2,
                "formal_total_load_share": 0.196,
                "formal_shift_mw": 55.5464,
                "selection_scope": "FORMAL_TEST_not_executed",
            },
        )
        self.assertEqual(
            scenario_set.scenarios[0].factor_sha256,
            config["factor_sha256"],
        )
        self.assertEqual(scenario_set.fingerprint, config["scenario_set_fingerprint"])
        self.assertEqual(config["execution_in_this_stage"], "forbidden")
        forbidden = " ".join(
            self.registration["information_firewall"][
                "formal_M_may_not_read"
            ]
        )
        self.assertIn("TRAIN M tap", forbidden)
        self.assertIn("exhaustive 169-vector truth", forbidden)


if __name__ == "__main__":
    unittest.main()
