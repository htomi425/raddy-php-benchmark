"""Train instrumented Worker builds on inputs outside the measured suite."""

import argparse
import asyncio
import base64
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import bench

QUANTITY = 16


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()


def requests():
    nums = sorted((i * i + 5 * i + 71) % 167 for i in range(143))
    yield (
        "/work.php",
        None,
        encode([nums[70], sum(nums), base64.b64encode(b"worker").decode()]),
        7500,
    )
    order = {
        "name": "kit-B",
        "lines": [
            {"price": 12 + i * 3, "quantity": 1 + i % 3} for i in range(QUANTITY)
        ],
    }
    total = sum(v["price"] * v["quantity"] for v in order["lines"])
    yield (
        "/orders.php",
        encode(order),
        encode([order["name"], total, total * 105]),
        7500,
    )
    for n, count in ((8, 4200), (40, 3200), (110, 2400), (153, 2200)):
        rows = [
            {
                "sku": 700 + i,
                "name": ("工具" if i % 3 == 0 else "parts") + "-" + str(i),
                "label": f"inventory_{i} " * 7,
                "prices": [12 * i, 9 * i],
                "in_stock": i % 5 != 0,
            }
            for i in range(n)
        ]
        yield (
            f"/catalog.php?size={n}",
            None,
            encode({"results": rows, "more": True}),
            count,
        )


def signature(data):
    return len(data), hashlib.sha256(data).hexdigest()


async def traffic(cpu, port, path, body, response, count):
    expected = signature(response)
    bench.verify(port, expected, path, body)
    options = ["-c", "32", "-n", str(count)]
    if body is not None:
        options.extend(
            ["-m", "POST", "-H", "Content-Type: application/json", "-d", body.decode()]
        )
    result = json.loads(await bench.run_oha(cpu, port, path, options, 150))
    bench.metrics(result, expected[0], None)
    if result["statusCodeDistribution"]["200"] != count:
        raise RuntimeError(f"Incomplete training at {path}")
    bench.verify(port, expected, path, body)
    return {
        "path": path,
        "requests": count,
        "total_bytes": count * expected[0],
        "sha256": expected[1],
    }


async def train(binary):
    cpu = ",".join(str(i) for i in sorted(os.sched_getaffinity(0))[:2])
    first, _, expected, _ = next(requests())
    with tempfile.TemporaryDirectory(dir=binary.parent) as tmp:
        root = Path(tmp, "train")
        root.mkdir()
        shutil.copyfile(
            Path(__file__).with_name("train-worker.php"), root / "worker.php"
        )
        async with bench.server(binary, cpu, root, signature(expected), first) as port:
            rows = [await traffic(cpu, port, *case) for case in requests()]
    binary.with_suffix(".train.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="ascii"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "binary", type=Path, help="instrumented binary just built by build.sh"
    )
    args = parser.parse_args()
    asyncio.run(train(args.binary.resolve(strict=True)))
