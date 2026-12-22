"""Offline checks for the optional oha per-request timing record."""

import gzip
import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import AsyncMock, patch

import bench
import pace
import request_times
from request_times import LIMIT, MS, NS
from test_pace import sample, server

SIZE = 68_581


def records(db, count):
    """Create oha's relevant columns in reverse completion-report order."""
    rows = [(i + 0.01, i + 0.02, i + 0.11, 0.1, 200, SIZE) for i in range(count)]
    with closing(sqlite3.connect(db)) as conn:
        conn.execute(
            "CREATE TABLE oha(start_latency_correction, start, end, duration, status, len_bytes)"
        )
        conn.executemany("INSERT INTO oha VALUES(?,?,?,?,?,?)", reversed(rows))
        conn.commit()
    data = sample(count)
    data["summary"]["total"] = count
    return json.dumps(data).encode()


class TimingTests(unittest.TestCase):
    def test_schedule_uses_original_order_not_completion_order(self):
        requests = [
            [MS, 2 * MS, 200 * MS, 200, SIZE],
            [130 * MS, 140 * MS, 150 * MS, 200, SIZE],
        ]
        data = request_times.analyze(requests, 100, SIZE, NS)
        self.assertEqual(data["http_p99_ns"], 198 * MS)
        self.assertEqual(data["queue_p99_ns"], 199 * MS)
        self.assertEqual(data["scheduled_p99_ns"], [199 * MS, 200 * MS])
        self.assertEqual(data["late_100ms"], [2, 2])
        self.assertEqual(data["late_before_http_100ms"], [1, 1])
        self.assertIs(data["scheduled_p99_le_100ms"], False)

    def test_threshold_exactly_100ms_and_one_nanosecond_either_way(self):
        for end, verdict in [(LIMIT, True), (LIMIT + 1, None), (LIMIT + 2, False)]:
            rows = [[1, 2, end, 200, SIZE]]
            result = request_times.analyze(rows, 1, SIZE, NS)
            self.assertIs(result["scheduled_p99_le_100ms"], verdict)
            self.assertEqual(result["scheduled_p99_ns"], [end - 1, end])
        rows = [
            [0, 0, MS, 200, SIZE],
            [NS // 3 + 1, NS // 3 + 1, NS // 3 + LIMIT + 1, 200, SIZE],
        ]
        result = request_times.analyze(rows, 3, SIZE, NS)
        self.assertEqual(result["scheduled_p99_ns"], [LIMIT, LIMIT + 1])
        self.assertEqual(result["late_100ms"], [0, 1])

    def test_uses_oha_percentile_index(self):
        rows = [[i * MS, i * MS, (i + 2) * MS, 200, SIZE] for i in range(100)]
        rows[-1][2] += LIMIT
        result = request_times.analyze(rows, 1000, SIZE, NS)
        self.assertEqual(result["queue_p99_ns"], LIMIT + 2 * MS)
        self.assertEqual(result["late_100ms"], [1, 1])

    def test_rejects_missing_correction_and_wrong_duration(self):
        for queue in (None, -1, False, float("inf"), float("nan"), 0.11):
            with self.assertRaises(ValueError):
                request_times.row((queue, 0.12, 0.2, 0.1, 200, SIZE))

    def test_rejects_ambiguous_or_corrupt_samples(self):
        valid = [1, 2, 3, 200, SIZE]
        for key, value in [
            (0, 1),
            (0, 7),
            (1, 7),
            (2, 8),
            (2, 6.0),
            (3, 404),
            (4, SIZE - 1),
        ]:
            row = [4, 5, 6, 200, SIZE]
            row[key] = value
            with self.assertRaises(ValueError):
                request_times.analyze([valid, row], 1, SIZE, 7)

    def test_checks_each_size_even_if_sum_agrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            raw = records(db, 2)
            packed = request_times.pack(raw, db)
        value = json.loads(gzip.decompress(packed))
        first, second = value["requests_ns"]
        self.assertEqual(first[0], 10 * MS)
        self.assertEqual(second[0], NS + 10 * MS)
        first[4] -= 1
        second[4] += 1
        with self.assertRaisesRegex(ValueError, "size"):
            request_times.unpack(gzip.compress(json.dumps(value).encode()), 1, 2, SIZE)
        with self.assertRaisesRegex(ValueError, "Expected 3"):
            request_times.unpack(packed, 1, 3, SIZE)
        value = json.loads(gzip.decompress(packed))
        value["latencyPercentiles"]["p99"] = 0.001
        with self.assertRaisesRegex(ValueError, "p99"):
            request_times.unpack(gzip.compress(json.dumps(value).encode()), 1, 2, SIZE)


class TimingProcessTests(unittest.IsolatedAsyncioTestCase):
    async def test_unknown_oha_version(self):
        process = AsyncMock(returncode=0)
        process.communicate.return_value = (b"oha 1.0.0\n", None)
        with (
            patch.object(bench, "tool", return_value=__file__),
            patch.object(pace.asyncio, "create_subprocess_exec", return_value=process),
            self.assertRaisesRegex(ValueError, "1.17.0"),
        ):
            await pace.timing_version()

    async def test_capture_checkpoint_resume_and_default_mode_mismatch(self):
        async def timed(cpu, port, route, options, timeout):
            self.assertIn("--latency-correction", options)
            db = Path(options[options.index("--db-url") + 1])
            if oha.await_count == 6:
                raise RuntimeError("interrupted")
            return records(db, int(options[options.index("-n") + 1]))

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(bench, "check_build"),
            patch.object(bench, "tool", return_value=__file__),
            patch.object(pace, "timing_version", return_value="oha 1.17.0"),
            patch.object(bench, "fixture"),
            patch.object(bench, "server", server),
            patch.object(bench, "load", AsyncMock()),
            patch.object(bench, "run_oha", AsyncMock(side_effect=timed)) as oha,
            redirect_stdout(io.StringIO()),
        ):
            bins = Path(tmp)
            (bins / "SHA256SUMS").write_text("fixture")
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                await pace.run(bins, [1], False, timings=True)
            (old,) = bins.glob("pace-*")
            self.assertFalse((old / "timings.json").exists())
            with self.assertRaisesRegex(ValueError, "inputs"):
                await pace.run(bins, [1], False, old)
            fresh = await pace.run(bins, [1], False, old, timings=True)
            self.assertEqual(oha.await_count, 6 + 64 - 4)
            self.assertEqual(len(list(fresh.glob("*.json.gz"))), 64)
            self.assertFalse(list(fresh.rglob("*.sqlite")))
            traces = json.loads((fresh / "timings.json").read_bytes())
            self.assertEqual(len(traces), 64)
            self.assertTrue(all(r["scheduled_p99_le_100ms"] is None for r in traces))
            self.assertTrue(all(r["queue_p99_ns"] == LIMIT for r in traces))
            self.assertTrue((fresh / "summary.json").is_file())
            self.assertEqual(
                json.loads((fresh / "checkpoint.json").read_bytes())["reused"], 4
            )
