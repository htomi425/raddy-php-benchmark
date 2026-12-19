import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from raddy_worker_settings import WORKER_TAGS, read_settings, record
from summarize_bench import render_host_info


class WorkerSettingsTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.host = self.root / "host_info.json"
        self.host.write_text('{"github_run_number":"56","cpu_model":"test cpu"}')
        self.config = json.loads(
            Path(__file__).with_name("raddy_embed.worker.json").read_text()
        )
        self.routes = self.config["apps"]["http"]["servers"]["srv0"]["routes"]
        self.handler = self.routes[-1]["handle"][0]

    def test_record_only_selected_pool_settings(self):
        self.handler["threads"] = 8
        self.handler["extra"] = "unrelated"
        self.assertTrue(record(self.host, WORKER_TAGS[0], self.config))
        self.handler.update(threads=2, queue=128)
        self.assertTrue(record(self.host, WORKER_TAGS[1], self.config))
        info = json.loads(self.host.read_text())
        self.assertEqual(
            info["raddy_worker_settings"],
            {
                WORKER_TAGS[0]: {"threads": 8, "queue": 512},
                WORKER_TAGS[1]: {"threads": 2, "queue": 128},
            },
        )
        report = render_host_info(self.root)
        self.assertIn("test cpu", report)
        self.assertIn("#56", report)
        self.assertIn("glibc の設定 | `threads=8` / `queue=512`", report)
        self.assertIn("musl の設定 | `threads=2` / `queue=128`", report)

    def test_no_guessing(self):
        before = self.host.read_bytes()
        self.assertFalse(record(self.host, "frankenphp-worker-glibc", self.config))
        for value in (True, "2", None, -1, 0):
            self.handler["threads"] = value
            self.assertFalse(record(self.host, WORKER_TAGS[0], self.config))
        self.assertEqual(self.host.read_bytes(), before)
        self.assertNotIn("threads=", render_host_info(self.root))

    def test_multiple_or_missing_workers(self):
        self.assertIsNone(read_settings({}))
        self.assertIsNone(
            read_settings(
                json.loads(Path(__file__).with_name("raddy_embed.json").read_text())
            )
        )
        self.routes.append(self.routes[-1])
        self.assertIsNone(read_settings(self.config))
        self.routes.pop()
        del self.handler["queue"]
        self.assertIsNone(read_settings(self.config))

    def test_other_apps_do_not_inherit_pool_labels(self):
        info = {
            "raddy_worker_settings": {
                "frankenphp-worker-glibc": {"threads": 8, "queue": 512}
            }
        }
        self.host.write_text(json.dumps(info))
        self.assertNotIn("threads=", render_host_info(self.root))

    def test_malformed_metadata_is_ignored(self):
        self.host.write_text(
            json.dumps({"raddy_worker_settings": {WORKER_TAGS[0]: {"threads": 4}}})
        )
        self.assertNotIn("threads=", render_host_info(self.root))
