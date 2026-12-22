"""Compare db_rw updates with and without guaranteed row changes on a private MySQL."""

import argparse
import asyncio
import csv
import json
import math
import os
import secrets
import sys
import tempfile
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from oha_metrics import completed

UPDATE = "UPDATE items SET updated_at = CURRENT_TIMESTAMP WHERE id = ?"
INCREMENT = UPDATE.replace(" WHERE", ", touch_count = touch_count + 1 WHERE")
VARIANTS = ("timestamp", "counter")
COUNTERS = ("Com_update", "Com_commit", "Innodb_rows_updated")
SQL = """
SELECT COUNT(*), SUM(touch_count) FROM items;
SHOW GLOBAL STATUS WHERE Variable_name IN ('Com_update','Com_commit','Innodb_rows_updated');
"""


def prepare(directory):
    """Keep the table layout identical, even for the original timestamp UPDATE."""
    schema = (ROOT / "sql/init.sql").read_text(encoding="utf-8")
    (directory / "init.sql").write_text(
        schema
        + "\nALTER TABLE items ADD touch_count BIGINT UNSIGNED NOT NULL DEFAULT 0;\n",
        encoding="utf-8",
    )
    # TemporaryDirectory is private. The bind mounts must also work for a
    # non-root PHP or MySQL user when the host umask is restrictive.
    (directory / "init.sql").chmod(0o644)
    for variant in VARIANTS:
        public = directory / variant
        public.mkdir()
        public.chmod(0o755)
        for filename in ("worker.php", "db_rw.php"):
            source = (ROOT / "public" / filename).read_text(encoding="utf-8")
            if source.count(UPDATE) != 1:
                raise ValueError(f"Review the UPDATE in {filename} before running")
            if variant == "counter":
                source = source.replace(UPDATE, INCREMENT)
            (public / filename).write_text(source, encoding="utf-8")
            (public / filename).chmod(0o644)


def schedule(pairs):
    if type(pairs) is not int or pairs < 2 or pairs % 2:
        raise ValueError("Expected a positive even number of pairs")
    return (
        (i + 1, variant)
        for i in range(pairs)
        for variant in (VARIANTS if i % 2 == 0 else VARIANTS[::-1])
    )


def parse_status(output):
    first, *lines = output.splitlines()
    rows, touches = first.split()
    values = dict(line.split() for line in lines)
    if int(rows) != 1000 or len(lines) != len(COUNTERS) or set(values) != set(COUNTERS):
        raise ValueError("Missing DB counters or unexpected fixture")
    return {"touches": int(touches), **{k: int(values[k]) for k in COUNTERS}}


def delta(before, after):
    keys = ("touches", *COUNTERS)
    for key in keys:
        a, b = before[key], after[key]
        if type(a) is not int or type(b) is not int or not 0 <= a <= b:
            raise ValueError(f"Invalid counter: {key}")
    return tuple(after[k] - before[k] for k in keys)


def http_result(data, seconds):
    for group in ("statusCodeDistribution", "errorDistribution"):
        if any(type(n) is not int or n < 0 for n in data.get(group, {}).values()):
            raise ValueError("Invalid HTTP count")
    metrics = completed(data)
    # oha -w drains in-flight responses after the scheduled load interval.
    if float(data["summary"]["total"]) < seconds * 0.99:
        raise ValueError("Load stopped before the scheduled duration")
    p99 = float(data["latencyPercentiles"]["p99"]) * 1000
    if not metrics["clean"] or not math.isfinite(p99) or p99 < 0:
        raise ValueError("Incomplete HTTP measurement")
    return metrics, p99


def measured(pair, variant, trial, seconds):
    if variant not in VARIANTS or (trial["pair"], trial["variant"]) != (pair, variant):
        raise ValueError("Trial order does not match the plan")
    data = trial["oha"]
    metrics, p99 = http_result(data, seconds)
    count = metrics["ok_200"]
    touched, updates, commits, changed = delta(trial["before"], trial["after"])
    if updates != count or commits != count or changed > count:
        raise ValueError("HTTP 200, UPDATE, COMMIT or changed-row mismatch")
    if variant == "counter" and not count == changed == touched:
        raise ValueError("Expected exactly one changed row per request")
    if variant == "timestamp" and touched:
        raise ValueError("Unexpected increment in timestamp trial")
    return {
        "pair": pair,
        "variant": variant,
        "http_200": count,
        "changed": changed,
        "touches": touched,
        "http_per_sec": metrics["rps"],
        "changed_per_sec": changed / float(data["summary"]["total"]),
        "p99_ms": p99,
    }


def save(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def summarize(out):
    meta = json.loads((out / "plan.json").read_text(encoding="utf-8"))
    final = json.loads((out / "finished.json").read_text(encoding="utf-8"))
    if (
        final != meta
        or type(meta["seconds"]) is not int
        or not 1 <= meta["seconds"] <= 90
    ):
        raise ValueError("Mismatched starting and ending configuration")
    rows = []
    for pair, variant in schedule(meta["pairs"]):
        data = json.loads(
            (out / f"{pair:02}-{variant}.json").read_text(encoding="utf-8")
        )
        rows.append(measured(pair, variant, data, meta["seconds"]))
    for variant in VARIANTS:
        group = [r for r in rows if r["variant"] == variant]
        print(
            variant,
            *(
                f"{k}={median(r[k] for r in group):.2f}"
                for k in ("http_per_sec", "changed_per_sec", "p99_ms")
            ),
        )
    return rows


async def docker(command, *args, env=None):
    if command == "compose":
        proc = await asyncio.create_subprocess_exec(
            "docker",
            "compose",
            *args,
            cwd=ROOT,
            env=env,
            stdout=asyncio.subprocess.PIPE,
        )
    elif command == "inspect":
        proc = await asyncio.create_subprocess_exec(
            "docker",
            "image",
            "inspect",
            "--format",
            "{{.Id}}",
            "--",
            *args,
            cwd=ROOT,
            stdout=asyncio.subprocess.PIPE,
        )
    else:
        raise ValueError("Unexpected Docker subcommand")
    try:
        output, _ = await asyncio.wait_for(proc.communicate(), timeout=180)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()
    if proc.returncode:
        raise RuntimeError(f"Docker {command} failed with status {proc.returncode}")
    return output.decode("utf-8")


class Project:
    def __init__(self, directory):
        self.directory = directory
        self.project = "db-writes-" + secrets.token_hex(8)

    def compose(self, variant, *args):
        env = dict(
            os.environ,
            IMAGE_TAG="raddy-ferric-glibc",
            RADDY_EMBED_CONFIG="./raddy_embed.worker.json",
            REGISTRY_PREFIX=os.environ.get("REGISTRY_PREFIX")
            or "ghcr.io/htomi425/raddy-php",
            WRITE_PUBLIC=str(self.directory / variant),
            WRITE_SCHEMA=str(self.directory / "init.sql"),
        )
        for name, default in (("APP", "0,1"), ("MYSQL", "2"), ("BENCH", "3")):
            env.setdefault("CPUSET_" + name, default)
        return asyncio.run(
            docker(
                "compose",
                "-p",
                self.project,
                "-f",
                ROOT / "docker-compose.yml",
                "-f",
                HERE / "compose.yml",
                "--profile",
                "bench",
                *args,
                env=env,
            )
        )

    def metadata(self):
        config = json.loads(self.compose("timestamp", "config", "--format", "json"))
        services = config["services"]
        if config["name"] != self.project or any(
            s.get("container_name") or s.get("ports") for s in services.values()
        ):
            raise ValueError("The isolated Compose override was not applied")
        if "/var/lib/mysql:rw,size=2g" not in services["mysql"].get("tmpfs", []):
            raise ValueError("Expected a temporary MySQL data directory")
        images = {s["image"] for s in services.values()}
        ids = asyncio.run(docker("inspect", *sorted(images))).splitlines()
        return {
            "images": dict(zip(sorted(images), ids, strict=True)),
            "cpus": {k: v["cpuset"] for k, v in services.items()},
            "nofile": services["app"]["ulimits"]["nofile"],
        }

    def status(self):
        output = self.compose(
            "timestamp",
            "exec",
            "-T",
            "mysql",
            "sh",
            "-ec",
            'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" --batch --skip-column-names "$MYSQL_DATABASE" -e "$1"',
            "sh",
            SQL,
        )
        return parse_status(output)

    def load(self, variant, seconds):
        output = self.compose(
            variant,
            "run",
            "-T",
            "--rm",
            "--no-deps",
            "--pull",
            "never",
            "bench",
            "--no-tui",
            "-w",
            "-t",
            "30s",
            "--output-format",
            "json",
            "-c",
            "100",
            "-z",
            f"{seconds}s",
            "http://app/db_rw.php",
        )
        return json.loads(output)

    def trial(self, pair, variant, seconds):
        self.compose(
            variant,
            "up",
            "-d",
            "--no-deps",
            "--force-recreate",
            "--pull",
            "never",
            "app",
        )
        http_result(self.load(variant, 2), 2)
        before = self.status()
        data = self.load(variant, seconds)
        after = self.status()
        return {
            "pair": pair,
            "variant": variant,
            "before": before,
            "oha": data,
            "after": after,
        }


def run(project, out, pairs, seconds):
    order = schedule(pairs)
    if type(seconds) is not int or not 1 <= seconds <= 90:
        raise ValueError("Use 1 to 90 seconds per measurement")
    meta = project.metadata()
    out.mkdir()
    plan = dict(meta, pairs=pairs, seconds=seconds, project=project.project)
    save(out / "plan.json", plan)
    try:
        project.compose(
            "timestamp",
            "up",
            "-d",
            "--pull",
            "never",
            "--wait",
            "--wait-timeout",
            "120",
            "mysql",
        )
        if project.status()["touches"] != 0:
            raise RuntimeError("Expected a fresh database")
        for pair, variant in order:
            trial = project.trial(pair, variant, seconds)
            save(out / f"{pair:02}-{variant}.json", trial)
            print(measured(pair, variant, trial, seconds), flush=True)
        final = project.metadata()
        if final != meta:
            raise RuntimeError(
                "Image IDs or resource limits changed during the comparison"
            )
    finally:
        project.compose("timestamp", "down", "--timeout", "15")
    save(out / "finished.json", dict(plan, **final))
    rows = summarize(out)
    with (out / "summary.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pairs", type=int, default=4)
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument(
        "--replay", action="store_true", help="Read existing data without Docker"
    )
    args = parser.parse_args()
    if args.replay:
        summarize(args.output)
        return
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        prepare(root)
        run(Project(root), args.output, args.pairs, args.seconds)


if __name__ == "__main__":
    main()
