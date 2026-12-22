import asyncio
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import compare


def status(touches=0):
    return compare.parse_status(
        f"1000\t{touches}\nInnodb_rows_updated\t200\nCom_commit\t300\nCom_update\t400\n"
    )


def trial(pair, variant, seconds=15):
    before = status(100)
    increment = variant == "counter"
    after = {
        "Com_commit": 310,
        "Com_update": 410,
        "Innodb_rows_updated": 210 if increment else 202,
        "touches": 110 if increment else 100,
    }
    return {
        "pair": pair,
        "variant": variant,
        "before": before,
        "after": after,
        "oha": {
            "summary": {"total": seconds},
            "latencyPercentiles": {"p99": 0.075},
            "statusCodeDistribution": {"200": 10},
            "errorDistribution": {},
        },
    }


class WritesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.results = self.work / "run"

    def test_only_update_changes(self):
        compare.prepare(self.work)
        sql = (self.work / "init.sql").read_text()
        self.assertEqual(sql.count("ADD touch_count"), 1)
        self.assertTrue(sql.startswith((compare.ROOT / "sql/init.sql").read_text()))
        for f in ("worker.php", "db_rw.php"):
            original = (compare.ROOT / "public" / f).read_bytes()
            self.assertEqual(original, (self.work / "timestamp" / f).read_bytes())
            changed = (self.work / "counter" / f).read_bytes()
            self.assertEqual(1, changed.count(compare.INCREMENT.encode()))
            self.assertEqual(
                original,
                changed.replace(compare.INCREMENT.encode(), compare.UPDATE.encode()),
            )

    def test_bad_status(self):
        for sample in (
            "",
            "999\t0\n",
            "1000\t8\nCom_update\t8\nCom_commit\t8\nCom_commit\t9",
        ):
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                compare.parse_status(sample)

    def test_counters(self):
        v = trial(1, "timestamp", 2)
        row = compare.measured(1, "timestamp", v, 2)
        self.assertEqual(
            (row["http_per_sec"], row["changed_per_sec"], row["p99_ms"]), (5, 1, 75)
        )
        v["after"]["touches"] += 1
        with self.assertRaises(ValueError):
            compare.measured(1, "timestamp", v, 2)
        for key in (*compare.COUNTERS, "touches"):
            for value in (-1, True, "1", 999):
                v = trial(1, "counter")
                v["after"][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    compare.measured(1, "counter", v, 15)

    def test_errors_and_deadlines(self):
        for key, value in (
            ("statusCodeDistribution", {"200": 10, "503": 1}),
            ("errorDistribution", {"aborted due to deadline": 1}),
            ("errorDistribution", {"timeout": 1}),
            ("summary", {"total": 1}),
            ("errorDistribution", {"failed": -1, "timeout": 1}),
            ("statusCodeDistribution", {"200": 10.5}),
            ("latencyPercentiles", {"p99": float("nan")}),
        ):
            v = trial(1, "counter")
            v["oha"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare.measured(1, "counter", v, 15)

    def project(self):
        return Mock(
            project="test-db",
            metadata=Mock(return_value={"images": {"db": "mysql"}}),
            status=Mock(return_value=status()),
            trial=Mock(side_effect=trial),
        )

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_balanced_and_replay(self, _output):
        project = self.project()
        compare.run(project, self.results, 2, 5)
        project.compose.assert_called_with("timestamp", "down", "--timeout", "15")
        rows = compare.summarize(self.results)
        self.assertEqual(
            [v["variant"] for v in rows],
            ["timestamp", "counter", "counter", "timestamp"],
        )
        self.assertEqual([v["changed"] for v in rows], [2, 10, 10, 2])
        self.assertEqual(
            len((self.results / "summary.csv").read_text().splitlines()), 5
        )
        with self.assertRaises(FileExistsError):
            compare.run(project, self.results, 2, 5)
        p = self.results / "01-counter.json"
        change = json.loads(p.read_text())
        change["after"]["touches"] -= 1
        p.write_text(json.dumps(change))
        with self.assertRaises(ValueError):
            compare.summarize(self.results)

    def test_reject_shared_names_and_ports(self):
        project = compare.Project(self.work)
        for extra in ({"ports": ["8080:80"]}, {"container_name": "bench-app"}):
            resolved = {"name": project.project, "services": {"app": extra}}
            with (
                patch.object(project, "compose", return_value=json.dumps(resolved)),
                self.assertRaises(ValueError),
            ):
                project.metadata()

    def test_metadata_records_the_configured_limits(self):
        project = compare.Project(self.work)
        app = {
            "image": "local:app",
            "cpuset": "0",
            "ulimits": {"nofile": {"soft": 16384, "hard": 16384}},
        }
        mysql = {
            "image": "local:mysql",
            "cpuset": "2",
            "tmpfs": ["/var/lib/mysql:rw,size=2g"],
        }
        bench = {"image": "local:bench", "cpuset": "1"}
        config = {
            "name": project.project,
            "services": {"app": app, "mysql": mysql, "bench": bench},
        }
        with (
            patch.object(project, "compose", return_value=json.dumps(config)),
            patch.object(
                compare, "docker", return_value="app-id\nbench-id\nmysql-id\n"
            ),
        ):
            meta = project.metadata()
        self.assertEqual(meta["images"]["local:mysql"], "mysql-id")
        self.assertEqual(meta["cpus"], {"app": "0", "mysql": "2", "bench": "1"})
        self.assertEqual(meta["nofile"], {"soft": 16384, "hard": 16384})
        mysql["tmpfs"] = []
        with (
            patch.object(project, "compose", return_value=json.dumps(config)),
            self.assertRaises(ValueError),
        ):
            project.metadata()

    def test_failed_run_stops_project(self):
        project = self.project()
        project.trial.side_effect = RuntimeError("Failed HTTP measurement")
        with self.assertRaises(RuntimeError):
            compare.run(project, self.results, 2, 5)
        project.compose.assert_called_with("timestamp", "down", "--timeout", "15")
        self.assertFalse((self.results / "summary.csv").exists())
        with self.assertRaises(FileNotFoundError):
            compare.summarize(self.results)

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_docker_free_replay_and_order(self, output):
        compare.run(self.project(), self.results, 2, 5)
        output.seek(0)
        output.truncate()
        with (
            patch("sys.argv", ["compare.py", str(self.results), "--replay"]),
            patch.object(compare, "docker", side_effect=AssertionError),
        ):
            compare.main()
        self.assertIn(
            "counter http_per_sec=2.00 changed_per_sec=2.00", output.getvalue()
        )
        path = self.results / "02-timestamp.json"
        path.write_text((self.results / "01-timestamp.json").read_text())
        with self.assertRaises(ValueError):
            compare.summarize(self.results)

    @patch("sys.stdout", new_callable=io.StringIO)
    def test_image_change_invalidates_run(self, _output):
        project = self.project()
        project.metadata.side_effect = [
            {"images": {"app": name}} for name in ("first", "second")
        ]
        with self.assertRaises(RuntimeError):
            compare.run(project, self.results, 2, 5)
        project.compose.assert_called_with("timestamp", "down", "--timeout", "15")
        self.assertFalse((self.results / "finished.json").exists())

    def test_docker_argument_boundaries(self):
        proc = Mock(returncode=0, communicate=AsyncMock(return_value=(b"ok", None)))
        env = {"WRITE_PUBLIC": str(self.work / "test mount")}
        args = (
            "compose",
            "-f",
            str(self.work / "project with spaces" / "compose.yml"),
            "config",
        )
        with patch("asyncio.create_subprocess_exec", return_value=proc) as launch:
            self.assertEqual(asyncio.run(compare.docker(*args, env=env)), "ok")
            with self.assertRaises(ValueError):
                asyncio.run(compare.docker("--config", "other"))
        launch.assert_awaited_once_with(
            "docker", *args, cwd=compare.ROOT, env=env, stdout=asyncio.subprocess.PIPE
        )

    def test_only_image_names_follow_inspect_options(self):
        proc = Mock(returncode=0, communicate=AsyncMock(return_value=(b"id\n", None)))
        with patch("asyncio.create_subprocess_exec", return_value=proc) as launch:
            self.assertEqual(
                asyncio.run(compare.docker("inspect", "local:app")), "id\n"
            )
            with self.assertRaises(ValueError):
                asyncio.run(compare.docker("image", "other"))
        launch.assert_awaited_once_with(
            "docker",
            "image",
            "inspect",
            "--format",
            "{{.Id}}",
            "--",
            "local:app",
            cwd=compare.ROOT,
            stdout=asyncio.subprocess.PIPE,
        )

    def test_docker_timeout(self):
        proc = Mock(
            returncode=None,
            wait=AsyncMock(),
            communicate=AsyncMock(side_effect=asyncio.TimeoutError),
        )
        with (
            patch("asyncio.create_subprocess_exec", return_value=proc),
            self.assertRaises(asyncio.TimeoutError),
        ):
            asyncio.run(compare.docker("compose", "up"))
        proc.kill.assert_called_once()
        proc.wait.assert_awaited_once()

    def test_settings_and_preexisting_output(self):
        for pairs, seconds in ((1, 5), (0, 5), (3, 3), (4, 0), (2, 91)):
            project = self.project()
            with self.assertRaises(ValueError):
                compare.run(project, self.results, pairs, seconds)
            project.compose.assert_not_called()
