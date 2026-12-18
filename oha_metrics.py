"""Shared completion and latency metrics for the Markdown and chart reports."""

import json
from math import isfinite
from pathlib import Path


def completed(data: dict) -> dict:
    """Use HTTP 200 completions only. oha's requestsPerSec includes failed attempts."""
    elapsed = float(data["summary"]["total"])
    if not isfinite(elapsed) or elapsed <= 0:
        raise ValueError("oha summary.total must be positive seconds")
    statuses = data["statusCodeDistribution"]
    errors = data.get("errorDistribution", {})
    ok = int(statuses.get("200", 0))
    non200 = sum(map(int, statuses.values())) - ok
    aborted = int(errors.get("aborted due to deadline", 0))
    other_errors = sum(map(int, errors.values())) - aborted
    return {
        "rps": ok / elapsed,
        "ok_200": ok,
        "non200": non200,
        "aborted": aborted,
        "other_errors": other_errors,
        "clean": ok > 0 and not (non200 or other_errors or aborted),
    }


def _ms(seconds):
    # oha writes null if no response completed.
    return seconds * 1000.0 if seconds is not None else None


def load_oha(path: Path):
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        lat = data.get("latencyPercentiles") or {}
        return {
            **completed(data),
            "avg_ms": _ms(data["summary"].get("average")),
            "p50_ms": _ms(lat.get("p50")),
            "p95_ms": _ms(lat.get("p95")),
            "p99_ms": _ms(lat.get("p99")),
        }
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid oha result in {path}: {exc}") from exc
