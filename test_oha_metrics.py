import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from oha_metrics import BODY_BYTES, completed, load_case, load_oha
from summarize_bench import BASELINE_TAG, render_oha_table


def sample(ok, non200=0, aborted=0, other=0):
    return {
        "summary": {"requestsPerSec": 99999, "total": 2, "average": 0.01, "totalData": ok * 99},
        "statusCodeDistribution": {"200": ok, "503": non200},
        "errorDistribution": {"aborted due to deadline": aborted, "timeout": other},
        "latencyPercentiles": {"p50": 0.005, "p95": 0.015, "p99": 0.02},
    }


class MetricsTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, tag, data, scenario="cpu"):
        path = self.root / f"{tag}_{scenario}.json"
        path.write_text(json.dumps(data))
        return path

    def test_success_only(self):
        self.assertEqual(
            completed(sample(24, 3, 5, 1)),
            dict(rps=12, ok_200=24, non200=3, aborted=5, other_errors=1, clean=False),
        )

    def test_invalid_seconds(self):
        for seconds in (0, -1, float("inf"), float("nan")):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                data = sample(15)
                data["summary"]["total"] = seconds
                completed(data)

    def test_unmeasured_vs_invalid(self):
        self.assertIsNone(load_oha(self.root / "absent.json"))
        for text in ("", "{", "{}"):
            path = self.root / "broken.json"
            path.write_text(text)
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "broken.json"):
                load_oha(path)

    def test_no_completed_response(self):
        data = {
            "summary": {"total": 0.002, "requestsPerSec": 1500, "average": None},
            "latencyPercentiles": {"p99": None},
            "statusCodeDistribution": {},
            "errorDistribution": {"Connection refused": 3},
        }
        metrics = load_oha(self.write(BASELINE_TAG, data))
        self.assertEqual(metrics["rps"], 0)
        self.assertIsNone(metrics["p99_ms"])
        table = render_oha_table("test", self.root, "cpu")
        self.assertIn("| 0.0 | - | - | - | - | - | 0 / 0 / 3 / 0 |", table)
        self.assertNotIn("1.00×", table)

    def test_dirty_baseline(self):
        self.write(BASELINE_TAG, sample(20, 1))
        self.write("raddy-ferric-worker-glibc", sample(16))
        table = render_oha_table("test", self.root, "cpu")
        self.assertIn("**8.0**", table)
        self.assertNotIn("**10.0**", table)
        self.assertNotIn("1.00×", table)

    def test_ratio_and_rank_require_clean_results(self):
        self.write(BASELINE_TAG, sample(16))
        self.write("raddy-ferric-worker-glibc", sample(24))
        self.write("ferric-worker-glibc", sample(100, aborted=1))
        self.write("php-rust-glibc", sample(150, other=2))
        table = render_oha_table("test", self.root, "cpu")
        self.assertIn("**12.0** | 1.50× | 10.00 | 5.00 | 15.00 | 20.00", table)
        self.assertIn("50.0 | - |", table)
        self.assertIn("75.0 | - |", table)

    def test_fixed_response_sizes(self):
        static = Path(__file__).with_name("public") / "static/app.js"
        self.assertEqual(BODY_BYTES["static"], static.stat().st_size)
        for case, size in (("cpu", 99), ("spike", 99), ("post", 93), ("large", 68581), ("static", 15947)):
            for delta in (-1, 0, 1):
                with self.subTest(case=case, delta=delta):
                    data = sample(10)
                    data["summary"].update(totalData=10 * size + delta, sizePerRequest=size)
                    self.write(BASELINE_TAG, data, case)
                    metrics = load_case(self.root, BASELINE_TAG, case)
                    self.assertEqual(metrics["clean"], delta == 0)
                    self.assertEqual(bool(metrics["body_error"]), delta != 0)

    def test_bad_bytes_never_win_or_define_baseline(self):
        data = sample(100)
        data["summary"]["totalData"] -= 1
        self.write(BASELINE_TAG, data)
        self.write("raddy-ferric-worker-glibc", sample(16))
        table = render_oha_table("test", self.root, "cpu")
        self.assertIn("受信量不一致（9,899 B、期待 9,900 B）・比較対象外", table)
        self.assertIn("**8.0** | - |", table)
        self.assertNotIn("**50.0**", table)
        self.assertNotIn("1.00×", table)

    def test_unknown_bytes_exclude_only_fixed_responses(self):
        data = sample(10)
        del data["summary"]["totalData"]
        self.write(BASELINE_TAG, data)
        self.assertIn("受信量不明", render_oha_table("test", self.root, "cpu"))
        for case in ("db", "db_rw"):
            self.write(BASELINE_TAG, data, case)
            self.assertTrue(load_case(self.root, BASELINE_TAG, case)["clean"])
        for invalid in (None, False, -1, "990", 990.0):
            data["summary"]["totalData"] = invalid
            self.write(BASELINE_TAG, data)
            self.assertFalse(load_case(self.root, BASELINE_TAG, "cpu")["clean"])

    def test_mixed_status_bytes_do_not_trigger_misleading_diagnosis(self):
        data = sample(8, non200=2)
        data["summary"]["totalData"] += 123
        self.write(BASELINE_TAG, data)
        metrics = load_case(self.root, BASELINE_TAG, "cpu")
        self.assertFalse(metrics["clean"])
        self.assertIsNone(metrics["body_error"])

    def test_empty(self):
        self.assertFalse(completed(sample(0))["clean"])


if __name__ == "__main__":
    unittest.main()
