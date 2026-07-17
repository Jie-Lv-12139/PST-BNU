import json
import tempfile
import unittest
from pathlib import Path

from experiments.run_pglib_dro_oos import (
    PGLIB_G4_CHECKPOINT_VERSION,
    _artifact_suffix,
    _load_checkpoint_envelope,
    _parser,
    _plan_fingerprint,
    _validate_protocol_metadata,
    _write_checkpoint_envelope,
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
        self.assertEqual(args.branching_certificate_wall_fraction, 0.0)
        self.assertIsNone(args.checkpoint_path)
        self.assertFalse(args.resume_from_checkpoint)

    def test_artifact_suffix_cannot_escape_results_directory(self):
        self.assertEqual(_artifact_suffix("spatial-tv-dro"), "spatial-tv-dro")
        with self.assertRaisesRegex(Exception, "artifact suffix"):
            _artifact_suffix("../outside")

    def test_protocol_metadata_must_be_complete_and_sha256_typed(self):
        fingerprint = "a" * 64
        self.assertEqual(_plan_fingerprint(fingerprint), fingerprint)
        checkpoint = Path("checkpoint.json")
        _validate_protocol_metadata(
            "formal-g4",
            fingerprint,
            checkpoint_path=checkpoint,
        )
        with self.assertRaisesRegex(Exception, "SHA-256"):
            _plan_fingerprint("not-a-hash")
        with self.assertRaisesRegex(ValueError, "supplied together"):
            _validate_protocol_metadata("formal-g4", None)
        with self.assertRaisesRegex(ValueError, "requires --checkpoint-path"):
            _validate_protocol_metadata("formal-g4", fingerprint)
        with self.assertRaisesRegex(ValueError, "resume requires"):
            _validate_protocol_metadata(
                None,
                None,
                resume_from_checkpoint=True,
            )

    def test_checkpoint_envelope_is_atomic_and_plan_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "checkpoint.json"
            fingerprint = "a" * 64
            _write_checkpoint_envelope(
                path,
                protocol_id="formal-g4",
                plan_fingerprint=fingerprint,
                experiment_checkpoint=None,
            )

            record = json.loads(path.read_text())
            self.assertEqual(
                record["checkpoint_version"],
                PGLIB_G4_CHECKPOINT_VERSION,
            )
            self.assertIsNone(record["experiment_checkpoint_sha256"])
            self.assertIsNone(_load_checkpoint_envelope(
                path,
                protocol_id="formal-g4",
                plan_fingerprint=fingerprint,
            ))
            self.assertFalse(path.with_name("checkpoint.json.tmp").exists())
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                _load_checkpoint_envelope(
                    path,
                    protocol_id="formal-g4",
                    plan_fingerprint="b" * 64,
                )
            record["experiment_checkpoint_sha256"] = "0" * 64
            path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, "empty checkpoint hash"):
                _load_checkpoint_envelope(
                    path,
                    protocol_id="formal-g4",
                    plan_fingerprint=fingerprint,
                )


if __name__ == "__main__":
    unittest.main()
