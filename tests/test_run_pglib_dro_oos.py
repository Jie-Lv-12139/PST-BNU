import unittest

from experiments.run_pglib_dro_oos import (
    _artifact_suffix,
    _parser,
    _plan_fingerprint,
    _validate_protocol_metadata,
)


class RunPGLibDROOutOfSampleTests(unittest.TestCase):
    def test_publication_defaults_freeze_split_and_radius_protocol(self):
        args = _parser().parse_args((
            "--case",
            "case118",
            "--taps=-6,-5,-4,-3,-2,-1,0,1,2,3,4,5,6",
        ))

        self.assertEqual(args.radius_candidates, (0.0, 0.05, 0.1, 0.2))
        self.assertEqual(args.training_scenario_count, 20)
        self.assertEqual(args.training_seed, 2026071101)
        self.assertEqual(args.calibration_batch_count, 20)
        self.assertEqual(args.calibration_scenarios_per_batch, 20)
        self.assertEqual(args.calibration_seed, 2026071201)
        self.assertEqual(args.test_batch_count, 36)
        self.assertEqual(args.test_scenarios_per_batch, 20)
        self.assertEqual(args.test_seed, 2026071301)
        self.assertEqual(args.maximum_mean_cost_increase_fraction, 0.02)
        self.assertEqual(args.cvar_level, 0.95)
        self.assertEqual(args.test_confidence_level, 0.95)
        self.assertEqual(args.oos_ac_relative_gap_tolerance, 1e-6)
        self.assertEqual(args.oos_parallel_workers, 1)
        self.assertEqual(args.oos_parallel_backend, "auto")
        self.assertEqual(args.oos_ac_solver_threads_per_worker, 1)
        self.assertEqual(args.global_log_sigma, 0.03)
        self.assertEqual(args.local_log_sigma, 0.05)

    def test_artifact_suffix_cannot_escape_results_directory(self):
        self.assertEqual(_artifact_suffix("spatial-tv-dro"), "spatial-tv-dro")
        with self.assertRaisesRegex(Exception, "artifact suffix"):
            _artifact_suffix("../outside")

    def test_protocol_metadata_must_be_complete_and_sha256_typed(self):
        fingerprint = "a" * 64
        self.assertEqual(_plan_fingerprint(fingerprint), fingerprint)
        _validate_protocol_metadata("formal-g4", fingerprint)
        with self.assertRaisesRegex(Exception, "SHA-256"):
            _plan_fingerprint("not-a-hash")
        with self.assertRaisesRegex(ValueError, "supplied together"):
            _validate_protocol_metadata("formal-g4", None)


if __name__ == "__main__":
    unittest.main()
