"""Offline checks for isolated PGO training and balanced evaluation."""

import json
import tempfile
import unittest
from collections import Counter
from itertools import pairwise, permutations
from pathlib import Path
from unittest.mock import AsyncMock, patch

import bench
import train


class PgoTests(unittest.TestCase):
    def test_training_is_separate_and_deterministic(self):
        samples = list(train.requests())
        self.assertEqual(samples, list(train.requests()))
        self.assertEqual(sum(x[3] for x in samples), 27000)
        self.assertEqual(
            [len(x[2]) for x in samples], [21, 21, 1283, 6623, 18456, 26088]
        )
        self.assertEqual(len({x[0] for x in samples}), len(samples))
        for path, _, data, _ in samples:
            self.assertNotIn(
                path.split("?")[0],
                ("/large.php", "/index.php", "/post.php", "/db.php", "/db_rw.php"),
            )
            self.assertNotIn(train.signature(data), bench.EXPECTED.values())

    def test_schedule(self):
        orders = list(bench.orders(bench.PGO))
        self.assertEqual(len(set(orders)), 8)
        for column in zip(*orders, strict=True):
            self.assertEqual(Counter(column), Counter({k: 2 for k in bench.PGO}))
        pairs = Counter((a, b) for seq in orders for a, b in pairwise(seq))
        self.assertEqual(pairs, Counter({k: 2 for k in permutations(bench.PGO, 2)}))
        cases = [key for key in bench.EXPECTED if key[0] != 74]
        rows = list(bench.schedule(bench.PGO, cases, False))
        self.assertEqual(len(rows), 128)
        self.assertEqual(rows[:16], list(bench.schedule(bench.PGO, cases, True)))
        self.assertIn(("stock", "optimized"), bench.comparisons(bench.PGO))
        self.assertIn(("blocks", "optimizedblocks"), bench.comparisons(bench.PGO))

    def test_manifest_cannot_mix_pgo_and_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            names = ("Cargo.lock", *bench.PGO)
            for name in names:
                (path / name).write_text(name)
            lines = [f"{bench.file_hash(path / name)}  {name}\n" for name in names]
            (path / "SHA256SUMS").write_text("".join(lines))
            bench.check_build(path, False, True)
            with self.assertRaises(ValueError):
                bench.check_build(path, True, True)
            for boundary in (False, True):
                with self.assertRaises(ValueError):
                    bench.check_build(path, boundary)
            (path / "optimizedblocks").write_bytes(b"")
            with self.assertRaises(ValueError):
                bench.check_build(path, False, True)


class TrainingTests(unittest.IsolatedAsyncioTestCase):
    @patch.object(bench, "verify")
    @patch.object(bench, "run_oha", new_callable=AsyncMock)
    async def test_count_and_bytes_checked_before_accepting_training(self, run, verify):
        path, body, expected, count = list(train.requests())[1]

        def result(n, size):
            return json.dumps(
                {
                    "summary": {"total": 1, "totalData": n * size},
                    "statusCodeDistribution": {"200": n},
                    "latencyPercentiles": {"p99": 0.001},
                }
            )

        for n, size in ((count - 1, len(expected)), (count, len(expected) + 1)):
            run.return_value = result(n, size)
            with self.assertRaises(RuntimeError):
                await train.traffic("0,1", 8040, path, body, expected, count)
        verify.reset_mock()
        run.return_value = result(count, len(expected))
        row = await train.traffic("0,1", 8040, path, body, expected, count)
        self.assertEqual(row["requests"], count)
        self.assertEqual(row["total_bytes"], count * len(expected))
        self.assertEqual(verify.call_count, 2)
        self.assertIn(body.decode(), run.call_args.args[3])
        self.assertIn("POST", run.call_args.args[3])


if __name__ == "__main__":
    unittest.main()
