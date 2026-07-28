import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case24_13tap_restoration_ac_funnel import (
    CASE_PATH,
    PREREGISTRATION,
    _adjudicate,
    _reactive_factors,
)
from experiments.run_case57_13tap_congestion_training import (
    _cycle_projection_rank,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_publication_study import eligible_pst_branch_indices


ROOT = Path(__file__).resolve().parents[1]


class Case24RestorationACFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
        cls.network = load_pglib_case(CASE_PATH)

    def test_network_and_source_freeze_are_exact(self):
        registration = self.registration
        self.assertEqual(registration["status"], "FROZEN_BEFORE_ORIGINAL_AC")
        self.assertEqual(
            registration["network"]["source_sha256"],
            self.network.source_sha256,
        )
        self.assertEqual(self.network.name, "pglib_opf_case24_ieee_rts")
        for source in registration["source_freeze"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source["sha256"])

    def test_profile_preserves_registered_total_and_positive_factors(self):
        factors = tuple(self.registration["active_load_factors"])
        self.assertEqual(len(factors), len(self.network.buses))
        self.assertGreater(min(factors), 0.0)
        total = sum(
            bus.pd_mw * factors[index]
            for index, bus in enumerate(self.network.buses)
        )
        self.assertAlmostEqual(total, 3277.5, places=9)
        for elasticity in self.registration["reactive_elasticities"]:
            self.assertGreater(min(_reactive_factors(factors, elasticity)), 0.0)

    def test_candidates_are_independent_cycle_pairs_with_full_paths(self):
        eligible = frozenset(eligible_pst_branch_indices(self.network))
        candidates = self.registration["candidate_paths"]
        self.assertEqual(len(candidates), 6)
        for candidate in candidates:
            branches = tuple(candidate["pst_branch_indices"])
            self.assertEqual(len(branches), 2)
            self.assertEqual(len(frozenset(branches)), 2)
            self.assertTrue(set(branches).issubset(eligible))
            rank, sigma = _cycle_projection_rank(branches, self.network)
            self.assertEqual(rank, 2)
            self.assertAlmostEqual(
                sigma,
                candidate["cycle_projection_minimum_singular_value"],
                places=12,
            )
            path = candidate["path_taps"]
            self.assertEqual(len(path), 6)
            self.assertTrue(
                all(
                    len(tap) == 2
                    and all(isinstance(value, int) for value in tap)
                    and max(map(abs, tap)) == amplitude
                    for amplitude, tap in enumerate(path, start=1)
                )
            )
            self.assertGreaterEqual(max(map(abs, path[-1])), 4)

    def test_call_budget_and_factorized_domain_are_honest(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["zero_calls"], 3)
        self.assertEqual(solver["path_calls"], 108)
        self.assertEqual(solver["maximum_ac_calls"], 111)
        self.assertEqual(self.registration["pst"]["cartesian_size_metadata_only"], 169)
        self.assertFalse(
            self.registration["pst"]["cartesian_domain_may_be_expanded"]
        )
        self.assertFalse(
            self.registration["information_firewall"][
                "screened_tap_objective_bound_ac_state_or_dc_state_may_enter_future_master"
            ]
        )

    def test_exact_infeasibility_is_accepted_but_timeout_is_not(self):
        gate = self.registration["go_gate"]
        branch_values = [
            branch.rate_a_mva * 0.9 for branch in self.network.branches
        ]
        far = {
            "solver_status": "OPTIMAL",
            "objective": 100.0,
            "physical_status": "PASS",
            "worker_error": None,
            "tap_vector": [4, -4],
            "branch_from_mva": branch_values,
            "branch_to_mva": branch_values,
        }
        exact_infeasible = {
            "solver_status": "INFEASIBLE",
            "objective": None,
            "physical_status": "PARTIAL",
            "worker_error": None,
        }
        timeout = {
            "solver_status": "TIME_LIMIT",
            "objective": None,
            "physical_status": "PARTIAL",
            "worker_error": None,
        }

        accepted = _adjudicate(
            exact_infeasible,
            (far,),
            self.network,
            gate,
        )
        rejected = _adjudicate(timeout, (far,), self.network, gate)

        self.assertTrue(accepted["passed"])
        self.assertEqual(accepted["zero_status_mode"], "EXACT_INFEASIBLE")
        self.assertFalse(rejected["passed"])
        self.assertEqual(rejected["zero_status_mode"], "UNRESOLVED")

    def test_frozen_result_is_complete_no_go_when_present(self):
        path = Path(
            "results/experiments/case24_13tap_restoration_ac_training_v1.json"
        )
        if not path.is_file():
            self.skipTest("case24 restoration AC result has not been run")
        result = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "NO_GO")
        self.assertEqual(result["ac_call_count"], 111)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertIsNone(result["selected_candidate"])
        self.assertFalse(result["tap_domain"]["cartesian_domain_expanded"])
        self.assertEqual(
            sum(row["solver_status"] == "INFEASIBLE" for row in result["all_ac_rows"]),
            110,
        )
        self.assertEqual(
            sum(row["physical_status"] == "PASS" for row in result["all_ac_rows"]),
            0,
        )


if __name__ == "__main__":
    unittest.main()
