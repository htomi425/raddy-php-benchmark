"""Offline checks for the optional rate-limited PGO comparison."""

import io
import json
import tempfile
import unittest
from collections import Counter
from contextlib import asynccontextmanager, redirect_stdout
from pathlib import Path
from unittest.mock import AsyncMock, patch

import bench
import pace


def sample(count, size=68581):
    return {
        "summary": {"total": 4.0, "totalData": size * count},
        "statusCodeDistribution": {"200": count},
        "errorDistribution": {},
        "latencyPercentiles": {"p99": 0.100},
    }


@asynccontextmanager
async def server(binary, app, folder, expected):
    yield 8123


async def recorded_trial(binary, folder, cpus, expected, rate, seconds, dest):
    data = sample(rate * seconds)
    dest.write_text(json.dumps(data))
    return pace.measurement(data, expected[0], rate * seconds, dest), None


class PaceTests(unittest.TestCase):
    def test_rates_and_repeats(self):
        for invalid in ([], [-2], [42, 0], [1, 1]):
            with self.assertRaises(ValueError):
                pace.rates(invalid)
        pairs = pace.rates([2000, 3000])
        self.assertEqual(
            set(pairs), {(q, l) for q in (2000, 3000) for l in ("ascii", "ja")}
        )
        for smoke, repeats in ((True, 1), (False, 8)):
            plan = list(bench.schedule(bench.PGO, pairs, smoke))
            expected = {(q, l, v): repeats for q, l in pairs for v in bench.PGO}
            self.assertEqual(Counter(row[1:] for row in plan), expected)

    def test_measurement_checks_count_body_and_errors(self):
        self.assertEqual(pace.measurement(sample(9000), 68581, 9000, "ok"), (2250, 100))
        bad = [sample(8999), sample(9000, size=1), sample(9000), sample(9000)]
        bad[2]["statusCodeDistribution"]["500"] = 1
        bad[3]["errorDistribution"]["timeout"] = 1
        for data in bad:
            with self.assertRaises(RuntimeError):
                pace.measurement(data, 68581, 9000, "bad")

    def test_invalid_p99(self):
        for v in (-1, float("inf"), float("nan")):
            data = sample(1)
            data["latencyPercentiles"]["p99"] = v
            with self.assertRaises(RuntimeError):
                pace.measurement(data, 68581, 1, "bad")

    def test_count_at_threshold_uses_unrounded_value(self):
        results = {(2400, "ja", "stock"): [(2400, 100), (2200, 100.001)]}
        (row,) = pace.summary(results)
        self.assertEqual(row["median_http_200_s"], 2300)
        self.assertEqual(row["p99_le_100ms"], 1)
        self.assertEqual(row["max_p99_ms"], 100.001)


class PaceProcessTests(unittest.IsolatedAsyncioTestCase):
    async def test_request_count_and_options(self):
        body = json.dumps(sample(75000)).encode()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(bench, "server", server),
            patch.object(bench, "load", AsyncMock()) as warm,
            patch.object(bench, "run_oha", AsyncMock(return_value=body)) as oha,
        ):
            dest = Path(tmp) / "trial.json"
            await pace.trial("app", "dir", (2, 3), (68581, "digest"), 2500, 30, dest)
            warm.assert_awaited_once_with(3, 8123, 30, 2, 68581)
            options = ["-c", "100", "-n", "75000", "-q", "2500", "--latency-correction"]
            oha.assert_awaited_once_with(3, 8123, "/large.php", options, 90)
            self.assertEqual(dest.read_bytes(), body)

    async def test_summary_only_after_a_complete_run(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(bench, "check_build") as check,
            patch.object(bench, "tool", return_value=__file__),
            patch.object(bench, "fixture"),
            patch.object(pace, "trial", AsyncMock(side_effect=recorded_trial)) as trial,
            redirect_stdout(io.StringIO()),
        ):
            bins = Path(tmp)
            (bins / "SHA256SUMS").write_text("fixture")
            smoke = await pace.run(bins, [2000], True)
            self.assertTrue((smoke / "plan.json").is_file())
            self.assertFalse((smoke / "summary.json").exists())
            self.assertEqual(trial.await_count, 8)
            full = await pace.run(bins, [2000], False)
            rows = json.loads((full / "summary.json").read_text())
            self.assertEqual(len(rows), 8)
            self.assertTrue(all(r["trials"] == 8 for r in rows))
            check.assert_called_with(bins, boundary=False, pgo=True)
            trial.side_effect = RuntimeError("bad probe")
            with self.assertRaises(RuntimeError):
                await pace.run(bins, [2000], False)
            self.assertEqual(
                list(bins.glob("pace-*/summary.json")), [full / "summary.json"]
            )

    async def test_restart_only_after_all_four_post_probes(self):
        probes = 0

        @asynccontextmanager
        async def fail_eighth_probe(*args):
            nonlocal probes
            yield 8123
            probes += 1
            if probes == 8:
                raise RuntimeError("bad post-probe")

        raw = json.dumps(sample(60000)).encode()
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(bench, "check_build"),
            patch.object(bench, "tool", return_value=__file__),
            patch.object(bench, "server", fail_eighth_probe),
            patch.object(bench, "load", AsyncMock()),
            patch.object(bench, "run_oha", AsyncMock(return_value=raw)) as oha,
            redirect_stdout(io.StringIO()),
        ):
            bins = Path(tmp)
            (bins / "SHA256SUMS").write_text("fixture")
            with self.assertRaisesRegex(RuntimeError, "bad post-probe"):
                await pace.run(bins, [2000], False)
            (old,) = bins.glob("pace-*")
            self.assertFalse((old / "summary.json").exists())
            state = json.loads((old / "checkpoint.json").read_bytes())
            self.assertEqual(len(state["verified"]), 4)
            # Even a valid oha result is insufficient proof the final probe ran.
            self.assertEqual(len(list(old.glob("1_*.json"))), 8)
            unchecked = old / "1_2000_ja_stock.json"
            unchecked.write_text("incomplete")
            oha.reset_mock()
            fresh = await pace.run(bins, [2000], False, old)
            self.assertNotEqual(old, fresh)
            self.assertEqual(oha.await_count, 64 - 4)
            self.assertEqual(unchecked.read_text(), "incomplete")
            self.assertEqual((fresh / unchecked.name).read_bytes(), raw)
            state = json.loads((fresh / "checkpoint.json").read_bytes())
            self.assertEqual(state["reused"], 4)
            self.assertEqual(len(state["verified"]), 64)
            summary = json.loads((fresh / "summary.json").read_bytes())
            self.assertEqual(len(summary), 8)
            self.assertTrue(all(row["trials"] == 8 for row in summary))
            with self.assertRaisesRegex(ValueError, "already has a summary"):
                await pace.run(bins, [2000], False, fresh)

    async def test_resume_rechecks_plan_hashes_counts_and_group_size(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(bench, "check_build"),
            patch.object(bench, "tool", return_value=__file__),
            patch.object(pace, "trial", AsyncMock(side_effect=recorded_trial)) as trial,
            redirect_stdout(io.StringIO()),
        ):
            bins = Path(tmp)
            (bins / "SHA256SUMS").write_text("fixture")
            prev = await pace.run(bins, [2000], True)
            trial.reset_mock()
            for rates, smoke in (([2200], True), ([2000], False)):
                with self.assertRaisesRegex(ValueError, "schedule changed"):
                    await pace.run(bins, rates, smoke, prev)
            with (
                patch.object(pace, "input_hashes", return_value={}),
                self.assertRaisesRegex(ValueError, "inputs"),
            ):
                await pace.run(bins, [2000], True, prev)
            marker = prev / "checkpoint.json"
            checkpoint = json.loads(marker.read_bytes())
            changed = prev / "1_2000_ascii_stock.json"
            changed.write_text(json.dumps(sample(1999)))
            with self.assertRaisesRegex(ValueError, "Modified measurement"):
                await pace.run(bins, [2000], True, prev)
            checkpoint["verified"][0] = bench.file_hash(changed)
            pace.write_json(marker, checkpoint)
            with self.assertRaisesRegex(RuntimeError, "Expected 2000"):
                await pace.run(bins, [2000], True, prev)
            checkpoint["verified"].pop()
            pace.write_json(marker, checkpoint)
            with self.assertRaisesRegex(ValueError, "checkpoint length"):
                await pace.run(bins, [2000], True, prev)
            marker.unlink()
            with self.assertRaisesRegex(ValueError, "No verified group"):
                await pace.run(bins, [2000], True, prev)
            trial.assert_not_awaited()
