import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from summarize_bench import BASELINE_TAG, render_db_changes
from test_oha_metrics import sample


class DatabaseChangesTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.start = self.root / f"{BASELINE_TAG}_db_rw_before.txt"
        self.end = self.root / f"{BASELINE_TAG}_db_rw_after.txt"
        self.oha = self.root / f"{BASELINE_TAG}_db_rw.json"
        self.oha.write_text(json.dumps(sample(20)))

    def snapshots(self, updates=20, commits=20, changed=7):
        self.start.write_text("Com_commit\t300\nCom_update\t400\nInnodb_rows_updated\t120\n")
        self.end.write_text(
            f"Com_update\t{400 + updates}\nInnodb_rows_updated\t{120 + changed}\nCom_commit\t{300 + commits}\n"
        )

    def test_older_artifacts_and_filtered_runs(self):
        self.assertEqual(render_db_changes(self.root), "")
        self.snapshots()
        self.oha.unlink()
        self.assertEqual(render_db_changes(self.root), "")

    def test_changed_rows_per_elapsed_second_and_update(self):
        self.snapshots()
        self.assertIn("| 20 | 20 | 20 | 7 | 3.5 | 35.0% |", render_db_changes(self.root))

    def test_measured_zero(self):
        self.snapshots(changed=0)
        self.assertIn("| 20 | 20 | 20 | 0 | 0.0 | 0.0% |", render_db_changes(self.root))

    def test_missing_malformed_or_reset_counter(self):
        self.snapshots(changed=-1)
        expected = "| 20 | - | - | - | - | - |"
        self.assertIn(expected, render_db_changes(self.root))
        self.end.unlink()
        self.assertIn(expected, render_db_changes(self.root))
        self.end.write_text("Com_commit\t320\nCom_update\t420\nInnodb_rows_updated\t?\n")
        self.assertIn(expected, render_db_changes(self.root))

    def test_inconsistent_counts(self):
        for counts in ((21, 20, 7), (20, 19, 7), (20, 20, 21)):
            with self.subTest(counts=counts):
                self.snapshots(*counts)
                self.assertNotIn("%", render_db_changes(self.root))

    def test_failed_or_empty_run(self):
        self.snapshots()
        self.oha.write_text(json.dumps(sample(20, aborted=1)))
        self.assertIn("| 20 | 20 | 20 | 7 | - | - |", render_db_changes(self.root))
        self.snapshots(0, 0, 0)
        self.oha.write_text(json.dumps(sample(0)))
        self.assertIn("| 0 | 0 | 0 | 0 | - | - |", render_db_changes(self.root))


if __name__ == "__main__":
    unittest.main()
