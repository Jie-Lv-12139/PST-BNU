import hashlib
import json
import unittest
from pathlib import Path

import numpy as np

from experiments import (
    run_case30_13tap_dual_recipient_spatial_ac_gate as runner,
)
from experiments.run_case30_13tap_dual_recipient_ac_funnel import (
    _dual_factors,
)
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_dual_recipient_spatial_"
    "preregistration.json"
)


class Case30DualRecipientSpatialProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            REGISTRATION.read_text(encoding="utf-8")
        )
        cls.physical = build_preregistered_physical_bundle(
            ROOT / cls.registration["base_physical_protocol"]["path"]
        )

    def test_protocol_and_runner_are_hash_locked(self):
        protocol = self.registration
        self.assertEqual(
            protocol["status"],
            "FROZEN_BEFORE_FORMAL_AC_GATE",
        )
        runner_path = ROOT / protocol["ac_runner"]["path"]
        self.assertEqual(
            hashlib.sha256(runner_path.read_bytes()).hexdigest(),
            protocol["ac_runner"]["sha256"],
        )
        for item in protocol["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )

    def test_realistic_pst_domain_and_zero_cost_are_fixed(self):
        physics = self.registration["fixed_physics"]
        self.assertEqual(physics["tap_indices"], list(range(-6, 7)))
        self.assertEqual(physics["step_degrees"], 2.5)
        self.assertEqual(physics["direct_tap_cost"], 0.0)
        self.assertEqual(physics["analytical_cartesian_count"], 169)
        study, _ = runner._scenario_set(self.physical, self.registration)
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(study.tap_cost((0, 0)), 0.0)

    def test_frozen_scenarios_preserve_load_and_match_hashes(self):
        _, scenario_set = runner._scenario_set(
            self.physical,
            self.registration,
        )
        frozen = self.registration["formal_scenarios"]
        self.assertEqual(len(scenario_set.scenarios), 4)
        self.assertEqual(scenario_set.fingerprint, frozen[
            "scenario_set_fingerprint"
        ])
        self.assertEqual(
            tuple(row.factor_sha256 for row in scenario_set.scenarios),
            tuple(frozen["factor_sha256"]),
        )
        network = self.physical.study.network
        base = np.asarray([bus.pd_mw for bus in network.buses], dtype=float)
        positive = np.flatnonzero(base > 0.0)
        source = self.physical.scenarios.scenarios[1]
        anchor = np.asarray(
            _dual_factors(
                network,
                source.bus_load_multipliers,
                0.125,
            ),
            dtype=float,
        )
        observed_rows = set()
        for row in scenario_set.scenarios:
            factors = np.asarray(row.bus_load_multipliers, dtype=float)
            self.assertAlmostEqual(float(base @ factors), float(base.sum()), 9)
            jitter = (factors - 0.95 * anchor) / 0.05
            self.assertGreaterEqual(float(jitter[positive].min()), 0.8 - 1e-12)
            self.assertLessEqual(float(jitter[positive].max()), 1.2 + 1e-12)
            self.assertAlmostEqual(float(base @ jitter), float(base.sum()), 9)
            observed_rows.add(tuple(factors))
        self.assertEqual(len(observed_rows), 4)

    def test_firewall_and_solver_arm_are_frozen_before_ac(self):
        template = self.registration["formal_m_template_frozen_before_ac"]
        firewall = self.registration["information_firewall"]
        self.assertFalse(template["execution_authority"])
        self.assertEqual(template["partition_reference_max_rounds"], 0)
        self.assertEqual(template["partition_transfer_mode"], "baseline")
        self.assertEqual(template["initial_tap_vector"], [0, 0])
        self.assertTrue(template["require_branching_certificate"])
        self.assertEqual(template["wall_seconds"], 18000.0)
        self.assertIn(
            "the AC gate result, tap objectives, states, or rankings",
            firewall["future_formal_m_may_not_read"],
        )
        self.assertEqual(
            self.registration["scenario_design_provenance"][
                "resampling_after_ac_or_m"
            ],
            "forbidden",
        )

    def test_ac_gate_is_a_strict_conjunction(self):
        summaries = (
            {
                "complete": True,
                "robust_lower_bound": 100.0,
                "robust_upper_bound": 101.0,
            },
            {
                "complete": True,
                "robust_lower_bound": 79.0,
                "robust_upper_bound": 80.0,
            },
            {
                "complete": True,
                "robust_lower_bound": 85.0,
                "robust_upper_bound": 86.0,
            },
        )
        passed = runner._evaluate_gate(
            summaries,
            self.registration,
            worker_failure_count=0,
        )
        self.assertEqual(passed["status"], "PASS")
        failed = runner._evaluate_gate(
            summaries,
            self.registration,
            worker_failure_count=1,
        )
        self.assertEqual(failed["status"], "NO_GO")
        self.assertFalse(failed["checks"]["zero_worker_failures"])

    def test_new_files_remain_reviewable(self):
        for path in (REGISTRATION, Path(runner.__file__)):
            self.assertLessEqual(
                len(path.read_text(encoding="utf-8").splitlines()),
                300,
            )


if __name__ == "__main__":
    unittest.main()
