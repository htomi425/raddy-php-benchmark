"""Local glibc Worker comparison. Results go to a new directory for each run."""

import argparse
import asyncio
import hashlib
import http.client
import json
import os
import shutil
import socket
import sys
import tempfile
from contextlib import asynccontextmanager
from itertools import permutations
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from oha_metrics import completed

VARIANTS = ("stock", "tuned", "blocks")
BOUNDARY = ("stock", "blocks", "bound")
PGO = ("stock", "optimized", "blocks", "optimizedblocks")
# Byte length and SHA-256 of the complete compact response, including checksums.
EXPECTED = {
    (73, "ascii"): (
        16325,
        "b240bdaa6a7a784b729f829b07889c379ca1ff379625af719f4dfbb6c5b32abd",
    ),
    (73, "ja"): (
        16325,
        "61c7eddcea6fd7df529b0495b6bd6335a45f37408336617a9f93099a8ebe18cf",
    ),
    (74, "ascii"): (
        16549,
        "30ebb5adf78ad8651ec7da6f0e08afdd8d6a58ed28a97f064dd2c0531a1e32dc",
    ),
    (74, "ja"): (
        16549,
        "ca84bae3c6b617c13ecaed487587194bf107702997f4e7968a2e68621b4a2d03",
    ),
    (300, "ascii"): (
        68581,
        "f5f8908c1ae3a49d2ef72e0b39b8b452cf68283c5aa732369bcc104750ddc476",
    ),
    (300, "ja"): (
        68581,
        "33b152406e5a687cd632a0ed64098d61cfffb02b6ad01c3eea8227ad774bb2f6",
    ),
}


def file_hash(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file at {path}")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest_names(count, boundary, pgo):
    if boundary and pgo:
        raise ValueError("Select only one of --boundary and --pgo")
    if pgo:
        return ("Cargo.lock", *PGO)
    names = ("Cargo.lock", *VARIANTS)
    if boundary or count == len(names) + 1:
        return (*names, "bound")
    return names


def check_build(directory, boundary, pgo=False):
    """Reject incomplete, mixed or modified outputs from a trusted local build."""
    manifest = directory / "SHA256SUMS"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Expected a regular SHA256SUMS file from build.sh")
    lines = manifest.read_text(encoding="ascii").splitlines()
    names = manifest_names(len(lines), boundary, pgo)
    if len(lines) != len(names):
        raise ValueError("Expected SHA256SUMS from build.sh for the selected suite")
    for name, line in zip(names, lines, strict=True):
        if line != f"{file_hash(directory / name)}  {name}":
            raise ValueError(f"Build checksum mismatch for {name}")


def tool(name):
    path = shutil.which(name)
    if path is None:
        raise FileNotFoundError(f"Install {name} before running the benchmark")
    return str(Path(path).resolve(strict=True))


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


def verify(port, expected, path="/large.php", body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        if body is None:
            c.request("GET", path)
        else:
            c.request("POST", path, body, {"Content-Type": "application/json"})
        response = c.getresponse()
        body = response.read()
        if (
            response.status != 200
            or (len(body), hashlib.sha256(body).hexdigest()) != expected
        ):
            raise RuntimeError(f"Unexpected status or body for {path}")
    finally:
        c.close()


def server_config(directory, port):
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
    return path


async def stop(process):
    if process.returncode is None:
        process.terminate()
        waiter = asyncio.create_task(process.wait())
        _, pending = await asyncio.wait({waiter}, timeout=8)
        if pending:
            process.kill()
        await waiter


@asynccontextmanager
async def server(binary, cpu, directory, expected, probe="/large.php"):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    path = server_config(directory, port)
    with (directory.parent / "server.log").open("ab") as log:
        process = await asyncio.create_subprocess_exec(
            tool("taskset"),
            "-c",
            str(cpu),
            str(binary),
            "run",
            "--config",
            str(path),
            stdout=log,
            stderr=log,
        )
        try:
            for _ in range(150):
                if process.returncode is not None:
                    raise RuntimeError(f"{binary} exited. See {log.name}")
                try:
                    verify(port, expected, probe)
                    break
                except ConnectionRefusedError:
                    await asyncio.sleep(0.05)
            else:
                raise RuntimeError(f"{binary} did not become ready")
            yield port
            verify(port, expected, probe)
        finally:
            await stop(process)


def metrics(result, size, dest):
    m = completed(result)
    if not m["clean"] or result["summary"]["totalData"] != m["ok_200"] * size:
        raise RuntimeError(
            f"Check status, errors and total bytes in {dest or 'warmup'}"
        )
    return m["rps"], result["latencyPercentiles"]["p99"] * 1000


async def run_oha(cpu, port, path, options, timeout):
    process = await asyncio.create_subprocess_exec(
        tool("taskset"),
        "-c",
        str(cpu),
        tool("oha"),
        "--no-tui",
        "-w",
        "-t",
        "15s",
        *options,
        "--output-format",
        "json",
        f"http://127.0.0.1:{port}{path}",
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        data, _ = await asyncio.wait_for(process.communicate(), timeout=timeout)
    finally:
        await stop(process)
    if process.returncode:
        raise RuntimeError(f"oha exited with status {process.returncode}")
    return data


async def load(cpu, port, concurrency, seconds, size, dest=None):
    options = ["-c", str(concurrency), "-z", f"{seconds}s"]
    data = await run_oha(cpu, port, "/large.php", options, seconds + 30)
    if dest:
        dest.write_bytes(data)
    return metrics(json.loads(data), size, dest)


def comparisons(variants):
    if variants == PGO:
        return (
            ("stock", "optimized"),
            ("blocks", "optimizedblocks"),
            ("stock", "blocks"),
            ("optimized", "optimizedblocks"),
            ("stock", "optimizedblocks"),
        )
    return [("blocks" if mode == "bound" else "stock", mode) for mode in variants[1:]]


def summarize(results, cases, variants):
    for n, lang in cases:
        for base, mode in comparisons(variants):
            pairs = list(
                zip(results[n, lang, base], results[n, lang, mode], strict=True)
            )
            rates = [b[0] / a[0] - 1 for a, b in pairs]
            tails = [b[1] / a[1] - 1 for a, b in pairs]
            print(
                f"{n} {lang} {mode} vs {base}  HTTP 200/s {median(rates):+.1%}  "
                f"faster {sum(r > 0 for r in rates)}/{len(rates)}  p99 {median(tails):+.1%}"
            )


def orders(variants):
    if variants != PGO:
        yield from permutations(variants)
        return
    # Two Williams squares. Each ordered adjacent pair occurs twice.
    for indices in ((0, 1, 3, 2), (0, 3, 1, 2)):
        for shift in range(4):
            yield tuple(variants[(index + shift) % 4] for index in indices)


def schedule(variants, cases, smoke):
    for i, order in enumerate(orders(variants), 1):
        for n, lang in cases if i % 2 else reversed(cases):
            for mode in order:
                yield i, n, lang, mode
        if smoke:
            break


async def trial(binary, folder, app, client, n, expected, dest, smoke):
    async with server(binary, app, folder, expected) as port:
        await load(client, port, 30, 1 if smoke else 2, expected[0])
        seconds = 7 if n == 300 else 5
        return await load(client, port, 100, 1 if smoke else seconds, expected[0], dest)


async def run(bins, smoke, boundary, pgo=False):
    check_build(bins, boundary, pgo)
    cpus = sorted(os.sched_getaffinity(0))
    app, client = cpus[0], cpus[min(1, len(cpus) - 1)]
    out = Path(tempfile.mkdtemp(prefix="results-", dir=bins))
    print(f"app CPU {app}, client CPU {client}, results {out}", flush=True)
    if app == client:
        print("Only one CPU available. Client and server will contend for it.")
    cases = [case for case in EXPECTED if boundary or case[0] != 74]
    for n, lang in cases:
        fixture(out / f"{n}_{lang}", n, lang)

    variants = PGO if pgo else (BOUNDARY if boundary else VARIANTS)
    results = {}
    for i, n, lang, mode in schedule(variants, cases, smoke):
        dest = out / f"{i}_{n}_{lang}_{mode}.json"
        expected = EXPECTED[n, lang]
        folder = out / f"{n}_{lang}"
        rps, p99 = await trial(
            bins / mode, folder, app, client, n, expected, dest, smoke
        )
        print(f"{dest.stem}  {rps:,.1f} HTTP 200/s  p99 {p99:.2f} ms", flush=True)
        results.setdefault((n, lang, mode), []).append((rps, p99))
    if not smoke:
        summarize(results, cases, variants)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", type=Path, help="output directory from build.sh")
    parser.add_argument(
        "--smoke", action="store_true", help="short functional check only"
    )
    suite = parser.add_mutually_exclusive_group()
    suite.add_argument(
        "--pgo",
        action="store_true",
        help="compare PGO with and without the JSON patches",
    )
    suite.add_argument(
        "--boundary",
        action="store_true",
        help="compare stock, blocks and bound around 16 KiB",
    )
    args = parser.parse_args()
    asyncio.run(
        run(args.binaries.resolve(strict=True), args.smoke, args.boundary, args.pgo)
    )
