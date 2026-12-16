#!/usr/bin/env python3
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TAGS = [
    ("frankenphp-glibc",    "FrankenPHP\n(glibc)"),
    ("php-rust-glibc",      "php-rust\n(glibc)"),
    ("php-rust-musl",       "php-rust\n(musl)"),
    ("buzzs-glibc",         "buzzs\n(glibc)"),
    ("buzzs-musl",          "buzzs\n(musl)"),
    ("raddy-buzzs-glibc",   "Raddy+buzzs\n(glibc)"),
    ("raddy-buzzs-musl",    "Raddy+buzzs\n(musl)"),
    ("raddy-php-rust-glibc", "Raddy+phpr\n(glibc)"),
    ("raddy-php-rust-musl",  "Raddy+phpr\n(musl)"),
]

def load_oha(path: Path):
    if not path.exists() or path.stat().st_size == 0:
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}

def read_int(path: Path) -> int:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except Exception:
        return 0

def get_rps(d: dict) -> float:
    return d.get("summary", {}).get("requestsPerSec", 0.0) or 0.0

def get_p99(d: dict) -> float:
    return (d.get("latencyPercentiles", {}).get("p99", 0.0) or 0.0) * 1000.0

def main():
    results_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "./results")
    out_path = Path(sys.argv[2] if len(sys.argv) > 2 else results_dir / "benchmark_charts.png")

    labels = [lbl for _, lbl in TAGS]
    x = np.arange(len(labels))

    cpu_rps, spike_rps, post_rps = [], [], []
    db_rps, db_rw_rps, large_rps = [], [], []
    cpu_p99, spike_p99, post_p99 = [], [], []
    db_p99, db_rw_p99, large_p99 = [], [], []
    mem_peak, startup_ms = [], []

    for tag, _ in TAGS:
        c = load_oha(results_dir / f"{tag}_cpu.json")
        sp = load_oha(results_dir / f"{tag}_spike.json")
        po = load_oha(results_dir / f"{tag}_post.json")
        d = load_oha(results_dir / f"{tag}_db.json")
        drw = load_oha(results_dir / f"{tag}_db_rw.json")
        lg = load_oha(results_dir / f"{tag}_large.json")

        cpu_rps.append(get_rps(c))
        spike_rps.append(get_rps(sp))
        post_rps.append(get_rps(po))
        db_rps.append(get_rps(d))
        db_rw_rps.append(get_rps(drw))
        large_rps.append(get_rps(lg))

        cpu_p99.append(get_p99(c))
        spike_p99.append(get_p99(sp))
        post_p99.append(get_p99(po))
        db_p99.append(get_p99(d))
        db_rw_p99.append(get_p99(drw))
        large_p99.append(get_p99(lg))

        mem_peak.append(read_int(results_dir / f"{tag}_mem_peak_bytes.txt") / (1024 * 1024))
        startup_ms.append(read_int(results_dir / f"{tag}_startup_ms.txt"))

    fig, axes = plt.subplots(3, 2, figsize=(16, 14), dpi=200)
    w = 0.26

    ax = axes[0, 0]
    ax.bar(x - w, cpu_rps, w, label="/index.php (c=100)", color="#2563eb")
    ax.bar(x, spike_rps, w, label="/index.php Spike (c=300)", color="#1d4ed8", alpha=0.65)
    ax.bar(x + w, post_rps, w, label="/post.php (POST JSON)", color="#0ea5e9")
    ax.set_title("HTTP/JSON Throughput (Requests/sec - Higher is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[0, 1]
    ax.bar(x - w, db_rps, w, label="/db.php (1-row Read)", color="#10b981")
    ax.bar(x, db_rw_rps, w, label="/db_rw.php (20-row R+W)", color="#059669")
    ax.bar(x + w, large_rps, w, label="/large.php (Large JSON)", color="#6366f1")
    ax.set_title("DB & Large Payload Throughput (Requests/sec - Higher is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[1, 0]
    ax.bar(x - w, cpu_p99, w, label="/index.php (c=100)", color="#f59e0b")
    ax.bar(x, spike_p99, w, label="/index.php Spike (c=300)", color="#d97706")
    ax.bar(x + w, post_p99, w, label="/post.php (POST JSON)", color="#fbbf24")
    ax.set_title("HTTP/JSON p99 Latency (ms - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[1, 1]
    ax.bar(x - w, db_p99, w, label="/db.php (1-row Read)", color="#ef4444")
    ax.bar(x, db_rw_p99, w, label="/db_rw.php (20-row R+W)", color="#b91c1c")
    ax.bar(x + w, large_p99, w, label="/large.php (Large JSON)", color="#ec4899")
    ax.set_title("DB & Large Payload p99 Latency (ms - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.legend(fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[2, 0]
    ax.bar(x, mem_peak, width=0.5, color="#8b5cf6")
    ax.set_title("cgroup v2 Peak Memory (MiB - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[2, 1]
    ax.bar(x, startup_ms, width=0.5, color="#14b8a6")
    ax.set_title("Cold Start Time to HTTP 200 (ms - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle("Raddy + Rust PHP (Proxy vs In-Process) vs FrankenPHP Benchmark", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0.02, 1, 0.96])
    fig.savefig(out_path)
    print(f"Saved chart to {out_path}")

if __name__ == "__main__":
    main()
