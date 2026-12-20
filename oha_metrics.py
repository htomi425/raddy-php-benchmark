"""Shared completion and latency metrics for the Markdown and chart reports."""

import json
from math import isfinite
from pathlib import Path

# Response bodies for public/ with the exact POST payload in run_bench_and_report.sh.
# Database responses vary with the rows selected and are deliberately omitted.
BODY_BYTES = {"cpu": 99, "spike": 99, "post": 93, "large": 68_581, "static": 15_947}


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


def _body_error(summary, scenario, count):
    """Only compare totalData when every request completed with HTTP 200."""
    if scenario not in BODY_BYTES:
        return None
    expected = count * BODY_BYTES[scenario]
    received = summary.get("totalData")
    if not isinstance(received, int) or isinstance(received, bool) or received < 0:
        return f"受信量不明（期待 {expected:,} B）"
    if received != expected:
        return f"受信量不一致（{received:,} B、期待 {expected:,} B）"
    return None


def load_oha(path: Path, *, scenario=None):
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        lat = data.get("latencyPercentiles") or {}
        metrics = completed(data)
        error = _body_error(data["summary"], scenario, metrics["ok_200"]) if metrics["clean"] else None
        if error:
            metrics["clean"] = False
        return {
            **metrics,
            "body_error": error,
            "avg_ms": _ms(data["summary"].get("average")),
            "p50_ms": _ms(lat.get("p50")),
            "p95_ms": _ms(lat.get("p95")),
            "p99_ms": _ms(lat.get("p99")),
        }
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid oha result in {path}: {exc}") from exc


def load_case(results_dir: Path, tag: str, scenario: str):
    return load_oha(results_dir / f"{tag}_{scenario}.json", scenario=scenario)
