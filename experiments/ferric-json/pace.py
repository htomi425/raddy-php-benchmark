"""Compare the four local glibc PGO builds at the same oha rate limits."""

import argparse
import asyncio
import hashlib
import json
import math
import os
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import median

import bench
import request_times

LANGUAGES = ("ascii", "ja")
SECONDS = 30
CONNECTIONS = 100


def rates(values):
    if len(set(values)) != len(values) or not values or min(values) < 1:
        raise ValueError("Provide distinct positive rates in requests per second")
    return [(rate, lang) for rate in values for lang in LANGUAGES]


def measurement(data, size, count, dest):
    # A clean response stream can still be short of the requested work.
    rps, p99 = bench.metrics(data, size, dest)
    if data["statusCodeDistribution"]["200"] != count:
        raise RuntimeError(f"Expected {count} HTTP 200 completions in {dest}")
    if not math.isfinite(p99) or p99 < 0:
        raise RuntimeError(f"Invalid p99 in {dest}")
    return rps, p99


def read_trial(raw, dest, size, rate, seconds):
    count = rate * seconds
    if dest.suffix == ".gz":
        data, times = request_times.unpack(raw, rate, count, size)
    else:
        data, times = json.loads(raw), None
    return measurement(data, size, count, dest), times


async def trial(binary, folder, cpus, expected, rate, seconds, dest):
    app, client = cpus
    count = rate * seconds
    options = [
        "-c",
        str(CONNECTIONS),
        "-n",
        str(count),
        "-q",
        str(rate),
        "--latency-correction",
    ]
    async with bench.server(binary, app, folder, expected) as port:
        await bench.load(client, port, 30, min(2, seconds), expected[0])
        if dest.suffix == ".gz":
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                db = Path(tmp) / "oha.sqlite"
                options.extend(["--db-url", str(db)])
                raw = await bench.run_oha(
                    client, port, "/large.php", options, seconds + 60
                )
                raw = request_times.pack(raw, db)
        else:
            raw = await bench.run_oha(client, port, "/large.php", options, seconds + 60)
        dest.write_bytes(raw)
        return read_trial(raw, dest, expected[0], rate, seconds)


def summary(results):
    rows = []
    for (rate, lang, mode), samples in sorted(results.items()):
        throughput, tails = zip(*samples, strict=True)
        rows.append(
            {
                "rate": rate,
                "language": lang,
                "variant": mode,
                "trials": len(tails),
                "median_http_200_s": median(throughput),
                "median_p99_ms": median(tails),
                "max_p99_ms": max(tails),
                "p99_le_100ms": sum(t <= 100 for t in tails),
            }
        )
    return rows


def input_hashes():
    paths = [
        Path(__file__).resolve(),
        Path(bench.__file__).resolve(),
        bench.ROOT / "oha_metrics.py",
        bench.ROOT / "raddy_embed.worker.json",
        *(p for p in sorted((bench.ROOT / "public").rglob("*")) if p.is_file()),
    ]
    return {str(p.relative_to(bench.ROOT)): bench.file_hash(p) for p in paths}


def write_json(path, obj):
    # A killed process must leave either the old checkpoint or the new one.
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2) + "\n")
    tmp.replace(path)


def verified_hashes(previous, plan_hash, count):
    if (previous / "summary.json").exists():
        raise ValueError("This run already has a summary")
    marker = previous / "checkpoint.json"
    if not marker.is_file():
        raise ValueError("No verified group to resume from")
    saved = json.loads(marker.read_bytes())
    if (
        saved["plan_sha256"] != plan_hash
        or bench.file_hash(previous / "plan.json") != plan_hash
    ):
        raise ValueError("Build, inputs, client, CPUs or schedule changed")
    hashes = saved["verified"]
    if (
        not isinstance(hashes, list)
        or not 0 < len(hashes) <= count
        or len(hashes) % len(bench.PGO)
    ):
        raise ValueError("Invalid checkpoint length")
    return hashes


def restore(previous, out, schedule, seconds, timings=False):
    """Copy only whole groups confirmed after all four final body probes."""
    if previous is None:
        return []
    hashes = verified_hashes(
        previous, bench.file_hash(out / "plan.json"), len(schedule)
    )
    results = []
    for step, digest in zip(schedule[: len(hashes)], hashes, strict=True):
        _, rate, lang, _ = step
        dest = out / filename(step, timings)
        src = previous / dest.name
        if src.is_symlink() or not src.is_file():
            raise ValueError(f"Expected a regular measurement file at {src}")
        raw = src.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Modified measurement: {src}")
        size = bench.EXPECTED[300, lang][0]
        results.append(read_trial(raw, src, size, rate, seconds))
        dest.write_bytes(raw)
    return results


def filename(step, timings=False):
    i, rate, lang, mode = step
    return f"{i}_{rate}_{lang}_{mode}.json" + (".gz" if timings else "")


async def timing_version():
    process = await asyncio.create_subprocess_exec(
        bench.tool("oha"), "--version", stdout=asyncio.subprocess.PIPE
    )
    try:
        raw, _ = await asyncio.wait_for(process.communicate(), timeout=5)
    finally:
        await bench.stop(process)
    if process.returncode or raw.strip() != b"oha 1.17.0":
        raise ValueError("--timings expects oha 1.17.0")
    return raw.decode().strip()


async def prepare(bins, cases, cpus, seconds, smoke, timings=False):
    bench.check_build(bins, boundary=False, pgo=True)
    plan = {
        "cpus": cpus,
        "seconds": seconds,
        "smoke": smoke,
        "connections": CONNECTIONS,
        "oha_sha256": bench.file_hash(Path(bench.tool("oha"))),
        "inputs": input_hashes(),
        "build": (bins / "SHA256SUMS").read_text().splitlines(),
        "schedule": list(bench.schedule(bench.PGO, cases, smoke)),
    }
    if timings:
        plan["timings"] = await timing_version()
        module = Path(request_times.__file__).resolve()
        plan["inputs"][str(module.relative_to(bench.ROOT))] = bench.file_hash(module)
    out = Path(tempfile.mkdtemp(prefix="pace-", dir=bins))
    write_json(out / "plan.json", plan)
    for lang in LANGUAGES:
        bench.fixture(out / lang, 300, lang)
    return out, plan["schedule"]


def finish(out, results, traces, smoke):
    if traces:
        write_json(out / "timings.json", traces)
    if not smoke:
        report = summary(results)
        write_json(out / "summary.json", report)
        print(json.dumps(report, indent=2))


async def run(bins, values, smoke, resume=None, timings=False):
    allowed = sorted(os.sched_getaffinity(0))
    cpus = allowed[0], allowed[min(1, len(allowed) - 1)]
    seconds = 1 if smoke else SECONDS
    out, schedule = await prepare(bins, rates(values), cpus, seconds, smoke, timings)
    print(f"app CPU {cpus[0]}, client CPU {cpus[1]}, results {out}", flush=True)
    if cpus[0] == cpus[1]:
        print("Only one CPU available. Client and server will contend for it.")
    reused = restore(resume, out, schedule, seconds, timings)
    traces = []
    checkpoint = {
        "plan_sha256": bench.file_hash(out / "plan.json"),
        "verified": [],
        "reused": len(reused),
        "previous": resume.name if resume else None,
    }
    if reused:
        print(f"Restored {len(reused)} verified trials from {resume}", flush=True)
    results = defaultdict(list)
    for index, step in enumerate(schedule):
        turn, rate, lang, mode = step
        dest = out / filename(step, timings)
        if index < len(reused):
            sample, times = reused[index]
        else:
            expected = bench.EXPECTED[300, lang]
            sample, times = await trial(
                bins / mode, out / lang, cpus, expected, rate, seconds, dest
            )
        if timings:
            traces.append(
                dict(round=turn, rate=rate, language=lang, variant=mode, **times)
            )
        results[rate, lang, mode].append(sample)
        checkpoint["verified"].append(bench.file_hash(dest))
        if index + 1 >= len(reused) and (index + 1) % len(bench.PGO) == 0:
            write_json(out / "checkpoint.json", checkpoint)
        print(
            f"{dest.stem}  {sample[0]:,.1f} HTTP 200/s  p99 {sample[1]:.2f} ms",
            flush=True,
        )
    finish(out, results, traces, smoke)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", type=Path, help="output of build.sh --pgo")
    parser.add_argument(
        "--rates",
        type=int,
        action="extend",
        nargs="+",
        required=True,
        help="distinct target requests per second",
    )
    parser.add_argument(
        "--smoke", action="store_true", help="short functional check only"
    )
    parser.add_argument(
        "--resume",
        type=Path,
        help="reuse verified groups from an interrupted pace directory",
    )
    parser.add_argument(
        "--timings",
        action="store_true",
        help="record per-request oha times and bound scheduled p99",
    )
    args = parser.parse_args()
    try:
        rates(args.rates)
    except ValueError as error:
        parser.error(str(error))
    asyncio.run(
        run(
            args.binaries.resolve(strict=True),
            args.rates,
            args.smoke,
            args.resume,
            args.timings,
        )
    )
