import unittest
from pathlib import Path

from pst_decomp.kocuk_migration import (
    audit_kocuk_migration,
    render_kocuk_migration_report,
)


ROOT = Path(".")
REFERENCE_ROOT = ROOT / "../17 分支定界+移相变压器/src/kocuk_bim"


class KocukMigrationTests(unittest.TestCase):
    def test_audit_finds_upstream_kocuk_sources(self):
        audit = audit_kocuk_migration(REFERENCE_ROOT)
        upstream_files = {item.upstream_file for item in audit.items}

        self.assertIn("tap_endogenous.py", upstream_files)
        self.assertIn("spatial_bc.py", upstream_files)
        self.assertIn("socp_model.py", upstream_files)
        self.assertEqual(audit.status, "PASS")

    def test_audit_keeps_required_migration_gaps_visible(self):
        audit = audit_kocuk_migration(REFERENCE_ROOT)
        blocking = {
            item.component
            for item in audit.items
            if item.blocking and item.current_status != "ported"
        }

        self.assertIn("solver_dependency", blocking)
        self.assertIn("bim_socp_relaxation", blocking)
        self.assertIn("spatial_branching", blocking)
        self.assertIn("strong_cut_semantics", blocking)
        self.assertEqual(audit.verdict, "partial_migration_map_only")

    def test_report_prevents_finite_cut_overclaim(self):
        report = render_kocuk_migration_report(audit_kocuk_migration(REFERENCE_ROOT))

        self.assertIn("Status: PASS", report)
        self.assertIn("finite no-good cuts are not strong SOCP/Benders cuts", report)
        self.assertIn("partial_migration_map_only", report)


if __name__ == "__main__":
    unittest.main()
