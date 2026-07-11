import json
import tempfile
import unittest
from pathlib import Path

from pst_decomp.matpower_case import (
    MatpowerParseError,
    load_pglib_case,
    parse_matpower_text,
)


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


class MatpowerCaseTests(unittest.TestCase):
    def test_loads_versioned_pglib_case5_with_verified_hash(self):
        case = load_pglib_case(CASE_PATH)

        self.assertEqual(case.name, "pglib_opf_case5_pjm")
        self.assertEqual(case.matpower_version, "2")
        self.assertEqual(case.dataset_version, "v23.07")
        self.assertEqual(case.base_mva, 100.0)
        self.assertEqual(case.source_sha256, "cadf7501a15c2d508820493cef6acc85757274197e74c40bcec4fc4ecf619e6f")
        self.assertEqual(len(case.buses), 5)
        self.assertEqual(len(case.generators), 5)
        self.assertEqual(len(case.generator_costs), 5)
        self.assertEqual(len(case.branches), 6)
        self.assertEqual(case.reference_bus_id, 4)
        self.assertEqual(case.cycle_rank, 2)

    def test_preserves_matpower_physical_fields_and_costs(self):
        case = load_pglib_case(CASE_PATH)

        bus2 = case.bus_by_id(2)
        self.assertEqual(bus2.bus_type, 1)
        self.assertAlmostEqual(bus2.pd_mw, 300.0)
        self.assertAlmostEqual(bus2.qd_mvar, 98.61)
        self.assertAlmostEqual(bus2.vmax, 1.1)
        self.assertAlmostEqual(bus2.vmin, 0.9)

        branch = case.branches[0]
        self.assertEqual((branch.from_bus, branch.to_bus), (1, 2))
        self.assertAlmostEqual(branch.r_pu, 0.00281)
        self.assertAlmostEqual(branch.x_pu, 0.0281)
        self.assertAlmostEqual(branch.b_pu, 0.00712)
        self.assertAlmostEqual(branch.rate_a_mva, 400.0)
        self.assertAlmostEqual(branch.effective_ratio, 1.0)
        self.assertAlmostEqual(branch.angle_min_deg, -30.0)
        self.assertAlmostEqual(branch.angle_max_deg, 30.0)

        self.assertAlmostEqual(case.generator_costs[0].evaluate(20.0), 280.0)
        self.assertAlmostEqual(case.total_load_mw, 1000.0)
        self.assertAlmostEqual(case.total_pmax_mw, 1530.0)

    def test_manifest_hash_mismatch_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            case_path = root / CASE_PATH.name
            case_path.write_text(CASE_PATH.read_text(encoding="utf-8") + "\n% tampered\n", encoding="utf-8")
            manifest = {
                "dataset": "PGLib-OPF",
                "license": "CC-BY-4.0",
                "source_repository": "https://github.com/power-grid-lib/pglib-opf",
                "source_tag": "v23.07",
                "files": {case_path.name: {"sha256": "0" * 64}},
            }
            (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                load_pglib_case(case_path)

    def test_parser_rejects_executable_matlab_expressions(self):
        source = """
        function mpc = unsafe_case
        mpc.version = '2';
        mpc.baseMVA = system('echo unsafe');
        """

        with self.assertRaises(MatpowerParseError):
            parse_matpower_text(source)

    def test_parser_rejects_ragged_matrices(self):
        source = """
        function mpc = ragged_case
        mpc.version = '2';
        mpc.baseMVA = 100;
        mpc.bus = [1 2; 3];
        """

        with self.assertRaisesRegex(MatpowerParseError, "matrix rows"):
            parse_matpower_text(source)


if __name__ == "__main__":
    unittest.main()
