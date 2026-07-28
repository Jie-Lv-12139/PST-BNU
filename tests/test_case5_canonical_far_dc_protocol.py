import hashlib
import json
import unittest

from experiments.case5_cycle_signature_dc_support import (
    CYCLE_MATRIX,
    CanonicalSignature,
    Case5PersistentDCOPF,
    canonical_cycle_signatures,
    cycle_signature,
    load_profile,
)
from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT / "experiments" / "case5_canonical_far_dc_preregistration.json"
)
RUNNER = ROOT / "experiments" / "run_case5_canonical_far_dc_screen.py"


class Case5CanonicalFarDCProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.signatures = canonical_cycle_signatures()

    def test_cycle_quotient_and_canonical_distance_are_exact(self):
        self.assertEqual(CYCLE_MATRIX, ((0, 0, 1, -1), (1, -1, 0, 1)))
        self.assertEqual(len(self.signatures), 769)
        self.assertEqual(
            len({row.signature for row in self.signatures}),
            len(self.signatures),
        )
        for row in self.signatures:
            self.assertEqual(cycle_signature(row.tap_vector), row.signature)
            self.assertEqual(
                max(abs(value) for value in row.tap_vector),
                row.minimum_linf,
            )
        distance_counts = {
            distance: sum(
                row.minimum_linf == distance for row in self.signatures
            )
            for distance in range(7)
        }
        self.assertEqual(
            distance_counts,
            {0: 1, 1: 28, 2: 68, 3: 108, 4: 148, 5: 188, 6: 228},
        )

    def test_load_grid_is_frozen_and_positive(self):
        grid = self.registration["load_grid"]
        profiles = [
            load_profile(
                total_scale=scale,
                bus_4_share=share_4,
                bus_2_fraction_of_remainder=fraction_2,
            )
            for scale in grid["total_scales"]
            for share_4 in grid["bus_4_shares"]
            for fraction_2 in grid["bus_2_fractions_of_remainder"]
        ]
        self.assertEqual(len(profiles), grid["profile_count"])
        for profile in profiles:
            self.assertAlmostEqual(
                sum(profile["load_mw"].values()),
                profile["total_load_mw"],
            )
            self.assertTrue(all(value > 0.0 for value in profile["load_mw"].values()))

    def test_runner_never_constructs_the_tap_cartesian_product(self):
        source = RUNNER.read_text(encoding="utf-8")
        support = (
            ROOT
            / "experiments"
            / "case5_cycle_signature_dc_support.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("itertools.product", source)
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", support)
        self.assertNotIn(".tap_vectors(", support)
        self.assertIn("GO_PREREGISTER_ORIGINAL_AC", source)

    def test_prior_equivalent_winners_have_identical_dc_objective(self):
        profile = load_profile(
            total_scale=1.0,
            bus_4_share=0.4,
            bus_2_fraction_of_remainder=0.5,
        )
        solver = Case5PersistentDCOPF()
        solver.set_profile(profile)
        taps = (
            (-1, 0, -1, 0),
            (-1, 1, 0, 1),
            (0, 1, -1, 0),
        )
        rows = [
            solver.solve(
                CanonicalSignature(
                    signature=cycle_signature(tap),
                    tap_vector=tap,
                    minimum_linf=max(abs(value) for value in tap),
                    minimum_l1=sum(abs(value) for value in tap),
                )
            )
            for tap in taps
        ]
        self.assertEqual(
            {tuple(row["signature"]) for row in rows},
            {(-1, -1)},
        )
        self.assertTrue(all(row["objective"] is not None for row in rows))
        for row in rows[1:]:
            self.assertAlmostEqual(
                row["objective"],
                rows[0]["objective"],
                places=6,
            )

    def test_sources_are_hash_locked(self):
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )


if __name__ == "__main__":
    unittest.main()
