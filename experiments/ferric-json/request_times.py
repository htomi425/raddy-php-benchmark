"""Post-process oha 1.17.0's successful HTTP/1 requests from -q -n."""

import gzip
import json
import math
from contextlib import closing

NS = 1_000_000_000
MS = 1_000_000
LIMIT = 100 * MS


def nanoseconds(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Invalid oha time")
    return round(value * NS)


def row(values):
    queue, start, end, duration, status, size = values
    queued, sent, done = map(nanoseconds, (queue, start, end))
    if nanoseconds(duration) != done - queued:
        raise ValueError("Expected latency correction from queue time")
    return queued, sent, done, status, size


def pack(raw, database):
    # Keep SQLite optional for the default run. oha writes this DB after timing.
    import sqlite3

    query = """
        SELECT start_latency_correction, start, end, duration, status, len_bytes
        FROM oha ORDER BY start_latency_correction
    """
    data = json.loads(raw)
    uri = database.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        data["requests_ns"] = [row(values) for values in conn.execute(query)]
    content = json.dumps(data, separators=(",", ":")).encode()
    return gzip.compress(content, compresslevel=1, mtime=0)


def unpack(raw, rate, count, size):
    data = json.loads(gzip.decompress(raw))
    requests = data.pop("requests_ns")
    if len(requests) != count:
        raise ValueError(f"Expected {count} recorded requests")
    stats = analyze(requests, rate, size, nanoseconds(data["summary"]["total"]))
    if stats["queue_p99_ns"] != nanoseconds(data["latencyPercentiles"]["p99"]):
        raise ValueError("Recorded requests disagree with oha p99")
    return data, stats


def check(values, previous, elapsed, size):
    queue, start, end, status, length = values
    if not all(type(value) is int for value in values):
        raise ValueError("Expected integer nanoseconds, status and size")
    if status != 200 or length != size:
        raise ValueError("Unexpected status or size in request trace")
    if not previous < queue <= start <= end <= elapsed:
        raise ValueError("Invalid times or ambiguous queue order")


def scheduled(requests, rate, index, *, latest):
    # Round nominal i/r outwards (to integer ns) at each end of the interval.
    origin = requests[0][0] if latest else 0
    bias = rate - 1 if latest else 0
    durations = []
    late = before = 0
    for i, (_, start, end, _, _) in enumerate(requests):
        target = origin + (i * NS + bias) // rate
        durations.append(max(0, end - target))
        before += start - target > LIMIT
        late += end - target > LIMIT
    return sorted(durations)[index], late, before


def analyze(requests, rate, size, elapsed):
    """Bound the unrecorded scheduler origin between oha start and first enqueue."""
    previous = -1
    http, queued = [], []
    for values in requests:
        check(values, previous, elapsed, size)
        queue, start, end, _, _ = values
        previous = queue
        http.append(end - start)
        queued.append(end - queue)

    # Match oha's zero-based index, including when N is divisible by 100.
    index = int(0.99 * len(requests))
    low, late_min, before_min = scheduled(requests, rate, index, latest=True)
    high, late_max, before_max = scheduled(requests, rate, index, latest=False)
    passed = None if low <= LIMIT < high else high <= LIMIT
    return {
        "first_queue_ns": requests[0][0],
        "http_p99_ns": sorted(http)[index],
        "queue_p99_ns": sorted(queued)[index],
        "scheduled_p99_ns": [low, high],
        "late_100ms": [late_min, late_max],
        "late_before_http_100ms": [before_min, before_max],
        "scheduled_p99_le_100ms": passed,
    }
