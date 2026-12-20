"""Offline checks for the experiment. No servers or oha needed."""

import asyncio
import hashlib
import json
import tempfile
import unittest
from itertools import permutations
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import bench


def sample(**overrides):
    data = {
        "summary": {"total": 2.5, "totalData": 20},
        "statusCodeDistribution": {"200": 10},
        "errorDistribution": {},
        "latencyPercentiles": {"p99": 0.012},
    }
    return data | overrides


class ExperimentTest(unittest.TestCase):
    def test_fixtures(self):
        original = (bench.ROOT / "public/worker.php").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder:
            for n, lang in bench.EXPECTED:
                root = Path(folder) / f"{n}-{lang}"
                bench.fixture(root, n, lang)
                source = (root / "worker.php").read_text(encoding="utf-8")
                self.assertIn(f"$i <= {n};", source)
                self.assertIn(
                    "商品説明--" if lang == "ja" else "payload-chunk-", source
                )
                if (n, lang) == (300, "ascii"):
                    self.assertEqual(original, source)

    def test_reject_wrong_body_or_status(self):
        expected = (2, hashlib.sha256(b"{}").hexdigest())
        with patch.object(bench.http.client, "HTTPConnection") as http:
            response = http.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b"{}"
            bench.verify(8000, expected)
            for status, body in [(200, b"[]"), (200, b"{} "), (500, b"{}")]:
                response.status, response.read.return_value = status, body
                with (
                    self.subTest(status=status, body=body),
                    self.assertRaises(RuntimeError),
                ):
                    bench.verify(8000, expected)
            self.assertEqual(http.return_value.close.call_count, 4)

    def test_completed_per_actual_second(self):
        self.assertEqual(bench.metrics(sample(), 2, None), (4, 12))

    def test_reject_dirty_run(self):
        for changes in (
            {"summary": {"total": 2.5, "totalData": 19}},
            {"statusCodeDistribution": {"200": 10, "500": 1}},
            {"errorDistribution": {"aborted due to deadline": 1}},
            {"errorDistribution": {"timeout": 1}},
        ):
            with self.subTest(changes=changes), self.assertRaises(RuntimeError):
                bench.metrics(sample(**changes), 2, None)

    def test_balanced_schedule(self):
        for variants in (bench.VARIANTS, bench.BOUNDARY):
            cases = list(bench.EXPECTED)
            rows = list(bench.schedule(variants, cases, False))
            self.assertEqual(len(rows), 6 * 3 * len(cases))
            for case in cases:
                modes = [m for _, n, lang, m in rows if (n, lang) == case]
                self.assertEqual(
                    [tuple(modes[i : i + 3]) for i in range(0, 18, 3)],
                    list(permutations(variants)),
                )
            self.assertEqual(
                list(bench.schedule(variants, cases, True)), rows[: 3 * len(cases)]
            )


class BuildTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "SHA256SUMS"
        self.default = ["Cargo.lock", *bench.VARIANTS]
        self.write_build(self.default)

    def write_build(self, names):
        lines = []
        for name in names:
            data = name.encode()
            (self.root / name).write_bytes(data)
            lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        self.manifest.write_text("".join(lines), encoding="ascii")

    def test_selected_build(self):
        bench.check_build(self.root, False)
        with self.assertRaises(ValueError):
            bench.check_build(self.root, True)
        self.write_build([*self.default, "bound"])
        bench.check_build(self.root, False)
        bench.check_build(self.root, True)

    def test_reject_modified_or_missing_binary(self):
        stock = self.root / "stock"
        stock.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            bench.check_build(self.root, False)
        stock.unlink()
        with self.assertRaises(ValueError):
            bench.check_build(self.root, False)

    def test_reject_unexpected_entries_and_symlinks(self):
        self.write_build(["Cargo.lock", "stock", "stock", "blocks"])
        with self.assertRaises(ValueError):
            bench.check_build(self.root, False)
        self.write_build(self.default)
        stock = self.root / "stock"
        stock.rename(self.root / "other")
        stock.symlink_to("other")
        with self.assertRaises(ValueError):
            bench.check_build(self.root, False)
        self.manifest.unlink()
        self.manifest.symlink_to("missing")
        with self.assertRaises(ValueError):
            bench.check_build(self.root, False)


class ProcessTest(unittest.IsolatedAsyncioTestCase):
    @patch.object(bench, "tool", side_effect=lambda name: "/dir with space/" + name)
    @patch.object(asyncio, "create_subprocess_exec")
    async def test_load_uses_separate_arguments_and_waits(self, spawn, _tool):
        process = spawn.return_value
        process.returncode = 0
        process.communicate.return_value = (json.dumps(sample()).encode(), None)
        self.assertEqual(await bench.load(1, 8000, 100, 2, 2), (4, 12))
        args = spawn.call_args.args
        self.assertEqual(
            args[:4], ("/dir with space/taskset", "-c", "1", "/dir with space/oha")
        )
        self.assertIn("-w", args)
        self.assertEqual(args[-1], "http://127.0.0.1:8000/large.php")
        process.returncode = 1
        with self.assertRaises(RuntimeError):
            await bench.load(1, 8000, 100, 2, 2)

    async def test_stop_on_timeout(self):
        process = Mock(returncode=None, wait=AsyncMock(return_value=0))
        with patch.object(asyncio, "wait", return_value=(set(), {1})):
            await bench.stop(process)
        process.terminate.assert_called_once()
        process.kill.assert_called_once()
        process.wait.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
