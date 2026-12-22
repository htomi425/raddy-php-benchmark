import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from mysql_storage import parse, record, report_rows
from summarize_bench import render_host_info

SAMPLE = "/var/lib/mysql/\t1\t1\t1\ntmpfs 4096 524288\n"


class MySQLStorageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.host = self.root / "host_info.json"
        self.info = {
            "github_run_number": "73",
            "raddy_worker_settings": {
                "raddy-ferric-worker-glibc": {"threads": 4, "queue": 512}
            },
        }
        self.host.write_text(json.dumps(self.info))

    def test_tmpfs_limit_and_flush_settings(self):
        record(self.host, SAMPLE)
        data = json.loads(self.host.read_text())
        self.assertEqual(
            data.pop("mysql_storage"),
            {
                "filesystem": "tmpfs",
                "tmpfs_bytes": 2**31,
                "innodb_flush_log_at_trx_commit": 1,
                "sync_binlog": 1,
                "log_bin": 1,
            },
        )
        self.assertEqual(data, self.info)
        report = render_host_info(self.root)
        self.assertIn("`tmpfs`（上限 2,048.0 MiB）", report)
        self.assertIn("`innodb_flush_log_at_trx_commit=1`", report)
        self.assertIn("`threads=4`", report)
        self.assertIn("#73", report)

    def test_block_sizes_and_non_default_settings(self):
        storage = parse("/var/lib/mysql\t2\t0\t0\ntmpfs 65536 32768")
        self.assertEqual(storage["tmpfs_bytes"], 2**31)
        self.assertIn("`sync_binlog=0` / `log_bin=0`", report_rows(storage)[1])

    def test_other_filesystems_have_no_tmpfs_limit(self):
        for fs in ("ext2/ext3", "overlayfs", "xfs"):
            with self.subTest(fs=fs):
                storage = parse(SAMPLE.replace("tmpfs", fs))
                self.assertNotIn("tmpfs_bytes", storage)
                row = report_rows(storage)[0]
                self.assertIn(f"`{fs}`", row)
                self.assertNotIn("MiB", row)

    def test_bad_probe_keeps_host_information_intact(self):
        before = self.host.read_bytes()
        for sample in (
            "",
            SAMPLE.splitlines()[0],
            SAMPLE + "extra\n",
            SAMPLE.replace("/var/lib/mysql/", "/data/"),
            SAMPLE.replace("tmpfs", "bad|value"),
            SAMPLE.replace("4096", "0"),
            SAMPLE.replace("524288", "-1"),
            SAMPLE.replace("1\t1\t1", "3\t1\t1"),
            SAMPLE.replace("1\t1\t1", "1\t4294967296\t1"),
            SAMPLE.replace("1\t1\t1", "1\t1\t2"),
        ):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                record(self.host, sample)
        self.assertEqual(self.host.read_bytes(), before)

    def test_old_and_invalid_metadata_are_ignored(self):
        original = render_host_info(self.root)
        self.assertNotIn("MySQL", original)
        storage = parse(SAMPLE)
        for invalid in (
            None,
            [],
            {"filesystem": "tmpfs"},
            dict(storage, filesystem="xfs"),
            dict(storage, tmpfs_bytes=0),
            dict(storage, log_bin=True),
            dict(storage, sync_binlog="1"),
        ):
            with self.subTest(invalid=invalid):
                self.host.write_text(json.dumps(dict(self.info, mysql_storage=invalid)))
                self.assertEqual(render_host_info(self.root), original)


if __name__ == "__main__":
    unittest.main()
