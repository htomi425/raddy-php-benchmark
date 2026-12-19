"""Small offline checks for the experiment. No servers or oha needed."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bench


class ExperimentTest(unittest.TestCase):
    def test_fixtures(self):
        hashes = {
            (
                73,
                "ascii",
            ): "b240bdaa6a7a784b729f829b07889c379ca1ff379625af719f4dfbb6c5b32abd",
            (
                73,
                "ja",
            ): "61c7eddcea6fd7df529b0495b6bd6335a45f37408336617a9f93099a8ebe18cf",
            (
                300,
                "ascii",
            ): "f5f8908c1ae3a49d2ef72e0b39b8b452cf68283c5aa732369bcc104750ddc476",
            (
                300,
                "ja",
            ): "33b152406e5a687cd632a0ed64098d61cfffb02b6ad01c3eea8227ad774bb2f6",
        }
        original = (bench.ROOT / "public/worker.php").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            for n, lang in bench.CASES:
                root = Path(folder) / f"{n}-{lang}"
                body = bench.fixture(root, n, lang)
                self.assertEqual(hashlib.sha256(body).hexdigest(), hashes[n, lang])
                source = (root / "worker.php").read_text(encoding="utf-8")
                self.assertIn(f"$i <= {n};", source)
                self.assertIn(
                    "商品説明--" if lang == "ja" else "payload-chunk-", source
                )
                if (n, lang) == (300, "ascii"):
                    self.assertEqual(original, source)

    def measure(self, **override):
        data = {
            "summary": {"total": 2.5, "totalData": 20},
            "statusCodeDistribution": {"200": 10},
            "errorDistribution": {},
            "latencyPercentiles": {"p99": 0.012},
        }
        data.update(override)
        with patch.object(
            bench.subprocess, "check_output", return_value=json.dumps(data).encode()
        ) as oha:
            rate, tail = bench.load(1, 8000, 100, 2, b"{}")
            self.assertIn("-w", oha.call_args.args[0])
            return rate, tail

    def test_completed_per_actual_second(self):
        self.assertEqual(self.measure(), (4, 12))

    def test_reject_dirty_run(self):
        for changes in (
            {"summary": {"total": 2.5, "totalData": 19}},
            {"statusCodeDistribution": {"200": 10, "500": 1}},
            {"errorDistribution": {"aborted due to deadline": 1}},
            {"errorDistribution": {"timeout": 1}},
        ):
            with self.subTest(changes=changes), self.assertRaises(RuntimeError):
                self.measure(**changes)


if __name__ == "__main__":
    unittest.main()
