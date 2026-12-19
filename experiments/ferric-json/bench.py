"""Local glibc Worker comparison. Results go to a new directory for each run."""

import argparse
import hashlib
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from itertools import permutations
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from oha_metrics import completed

VARIANTS = ("stock", "tuned", "blocks")
CASES = [(n, lang) for n in (73, 300) for lang in ("ascii", "ja")]


def fixture(path, n, lang):
    prefix = "商品説明--" if lang == "ja" else "payload-chunk-"
    worker = path / "worker.php"
    shutil.copytree(ROOT / "public", path)
    source = worker.read_text(encoding="utf-8")
    if source.count("$i <= 300;") != 1 or source.count("payload-chunk-") != 1:
        raise RuntimeError("Review the upstream /large.php fixture before rerunning")
    source = source.replace("$i <= 300;", f"$i <= {n};").replace(
        "payload-chunk-", prefix
    )
    worker.write_text(source, encoding="utf-8")
    items = [
        {
            "id": i,
            "slug": f"benchmark-item-{i}",
            "summary": f"{prefix}{i}-" * 5,
            "tags": ["rust", "php", "raddy", "distroless"],
            "checksum": hashlib.md5(str(i).encode()).hexdigest(),
        }
        for i in range(1, n + 1)
    ]
    return json.dumps(
        {"status": "ok", "count": n, "items": items},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode()


def verify(port, expected):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        c.request("GET", "/large.php")
        response = c.getresponse()
        if response.status != 200 or response.read() != expected:
            raise RuntimeError("Unexpected status or body for /large.php")
    finally:
        c.close()


@contextmanager
def server(binary, cpu, directory, expected):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    config = json.loads((ROOT / "raddy_embed.worker.json").read_text())
    srv = config["apps"]["http"]["servers"]["srv0"]
    srv["listen"] = [f"127.0.0.1:{port}"]
    for route in srv["routes"]:
        for handler in route["handle"]:
            handler["root"] = str(directory)
            if handler["handler"] == "php_embed":
                handler["worker"] = str(directory / "worker.php")
    path = directory.parent / "config.json"
    path.write_text(json.dumps(config))
    cmd = ["taskset", "-c", str(cpu), str(binary), "run", "--config", str(path)]
    with (directory.parent / "server.log").open("ab") as log:
        p = subprocess.Popen(cmd, stdout=log, stderr=log)
        try:
            for _ in range(150):
                if p.poll() is not None:
                    raise RuntimeError(f"{binary} exited. See {log.name}")
                try:
                    verify(port, expected)
                    break
                except ConnectionRefusedError:
                    time.sleep(0.05)
            else:
                raise RuntimeError(f"{binary} did not become ready")
            yield port
            verify(port, expected)
        finally:
            p.terminate()
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()


def load(cpu, port, concurrency, seconds, expected, dest=None):
    cmd = [
        "taskset",
        "-c",
        str(cpu),
        "oha",
        "--no-tui",
        "-w",
        "-t",
        "15s",
        "-c",
        str(concurrency),
        "-z",
        f"{seconds}s",
        "--output-format",
        "json",
        f"http://127.0.0.1:{port}/large.php",
    ]
    data = subprocess.check_output(cmd, timeout=seconds + 30)
    if dest:
        dest.write_bytes(data)
    result = json.loads(data)
    m = completed(result)
    if not m["clean"] or result["summary"]["totalData"] != m["ok_200"] * len(expected):
        raise RuntimeError(
            f"Check status, errors and total bytes in {dest or 'warmup'}"
        )
    return m["rps"], result["latencyPercentiles"]["p99"] * 1000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", type=Path, help="output directory from build.sh")
    parser.add_argument(
        "--smoke", action="store_true", help="short functional check only"
    )
    args = parser.parse_args()
    bins = args.binaries.resolve()
    cpus = sorted(os.sched_getaffinity(0))
    app, client = cpus[0], cpus[min(1, len(cpus) - 1)]
    out = Path(tempfile.mkdtemp(prefix="results-", dir=bins))
    print(f"app CPU {app}, client CPU {client}, results {out}", flush=True)
    if app == client:
        print("Only one CPU available. Client and server will contend for it.")
    fixtures = {}
    for n, lang in CASES:
        folder = out / f"{n}_{lang}"
        fixtures[n, lang] = folder, fixture(folder, n, lang)

    results = {}
    orders = list(permutations(VARIANTS))
    for i, order in enumerate(orders[:1] if args.smoke else orders, 1):
        for n, lang in CASES if i % 2 else reversed(CASES):
            folder, expected = fixtures[n, lang]
            for mode in order:
                dest = out / f"{i}_{n}_{lang}_{mode}.json"
                with server(bins / mode, app, folder, expected) as port:
                    load(client, port, 30, 1 if args.smoke else 2, expected)
                    seconds = 5 if n == 73 else 7
                    rps, p99 = load(
                        client, port, 100, 1 if args.smoke else seconds, expected, dest
                    )
                print(
                    f"{dest.stem}  {rps:,.1f} HTTP 200/s  p99 {p99:.2f} ms", flush=True
                )
                results.setdefault((n, lang, mode), []).append((rps, p99))

    if args.smoke:
        print("Smoke check passed. Use a full run to compare performance.")
        return
    for n, lang in CASES:
        stock = results[n, lang, "stock"]
        for mode in VARIANTS[1:]:
            trial = results[n, lang, mode]
            rates = [b[0] / a[0] - 1 for a, b in zip(stock, trial)]
            tails = [b[1] / a[1] - 1 for a, b in zip(stock, trial)]
            print(
                f"{n} {lang} {mode} vs stock  HTTP 200/s {median(rates):+.1%}  "
                f"faster {sum(r > 0 for r in rates)}/{len(rates)}  p99 {median(tails):+.1%}"
            )


if __name__ == "__main__":
    main()
