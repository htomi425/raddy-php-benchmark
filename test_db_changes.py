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
        report = render_db_changes(self.root)
        self.assertIn("| 20 | 20 | 20 | 7 | 3.5 | 35.0% |", report)
        self.assertNotIn("行ロック待ち", report)

    def test_wait_counters_include_measured_zero_and_cumulative_ms(self):
        self.snapshots()
        with self.start.open("a") as f:
            f.write("Innodb_row_lock_waits\t2\nInnodb_row_lock_time\t40\nInnodb_log_waits\t5\n"
                    "Innodb_buffer_pool_wait_free\t3\nInnodb_data_fsyncs\t100\n")
        with self.end.open("a") as f:
            f.write("Innodb_data_fsyncs\t1430\nInnodb_row_lock_time\t65\nInnodb_log_waits\t5\n"
                    "Innodb_buffer_pool_wait_free\t4\nInnodb_row_lock_waits\t5\n")
        report = render_db_changes(self.root)
        self.assertIn("| 3 | 25 | 0 | 1 | 1,330 |", report)
        self.assertIn("| 20 | 20 | 20 | 7 | 3.5 | 35.0% |", report)

    def test_optional_counter_gaps_do_not_hide_writes(self):
        self.snapshots()
        with self.start.open("a") as f:
            f.write("Innodb_row_lock_waits\t5\nInnodb_row_lock_time\t40\nInnodb_log_waits\t0\n")
        with self.end.open("a") as f:
            f.write("Innodb_row_lock_waits\t3\nInnodb_row_lock_time\t?\nInnodb_log_waits\t0\n"
                    "Innodb_data_fsyncs\t900\n")
        report = render_db_changes(self.root)
        self.assertIn("| - | - | 0 | - | - |", report)
        self.assertIn("| 20 | 20 | 20 | 7 | 3.5 | 35.0% |", report)

    def test_missing_snapshot_is_not_zero_waits(self):
        self.start.write_text("Innodb_row_lock_waits\t0\nInnodb_log_waits\t0\n")
        report = render_db_changes(self.root)
        self.assertIn("行ロック待ち", report)
        self.assertIn("| 20 | - | - | - | - | - |", report)
        self.assertIn("Worker (Go + C / glibc) | - | - | - | - | - |", report)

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
