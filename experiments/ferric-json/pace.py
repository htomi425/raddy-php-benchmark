"""Compare the four local glibc PGO builds at the same oha rate limits."""

import argparse
import asyncio
import json
import math
import os
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import median

import bench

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
        raw = await bench.run_oha(client, port, "/large.php", options, seconds + 60)
        dest.write_bytes(raw)
        return measurement(json.loads(raw), expected[0], count, dest)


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


def prepare(bins, cases, cpus, seconds, smoke):
    bench.check_build(bins, boundary=False, pgo=True)
    plan = {
        "cpus": cpus,
        "seconds": seconds,
        "smoke": smoke,
        "connections": CONNECTIONS,
        "oha_sha256": bench.file_hash(Path(bench.tool("oha"))),
        "build": (bins / "SHA256SUMS").read_text().splitlines(),
        "schedule": list(bench.schedule(bench.PGO, cases, smoke)),
    }
    out = Path(tempfile.mkdtemp(prefix="pace-", dir=bins))
    (out / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    for lang in LANGUAGES:
        bench.fixture(out / lang, 300, lang)
    return out, plan["schedule"]


async def run(bins, values, smoke):
    allowed = sorted(os.sched_getaffinity(0))
    cpus = allowed[0], allowed[min(1, len(allowed) - 1)]
    seconds = 1 if smoke else SECONDS
    out, schedule = prepare(bins, rates(values), cpus, seconds, smoke)
    print(f"app CPU {cpus[0]}, client CPU {cpus[1]}, results {out}", flush=True)
    if cpus[0] == cpus[1]:
        print("Only one CPU available. Client and server will contend for it.")
    results = defaultdict(list)
    for i, rate, lang, mode in schedule:
        dest = out / f"{i}_{rate}_{lang}_{mode}.json"
        expected = bench.EXPECTED[300, lang]
        sample = await trial(
            bins / mode, out / lang, cpus, expected, rate, seconds, dest
        )
        results[rate, lang, mode].append(sample)
        print(
            f"{dest.stem}  {sample[0]:,.1f} HTTP 200/s  p99 {sample[1]:.2f} ms",
            flush=True,
        )
    if not smoke:
        report = json.dumps(summary(results), indent=2)
        (out / "summary.json").write_text(report + "\n")
        print(report)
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
    args = parser.parse_args()
    try:
        rates(args.rates)
    except ValueError as error:
        parser.error(str(error))
    asyncio.run(run(args.binaries.resolve(strict=True), args.rates, args.smoke))
