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

def main():
    results_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "./results")
    out_path = Path(sys.argv[2] if len(sys.argv) > 2 else results_dir / "benchmark_charts.png")

    labels = [lbl for _, lbl in TAGS]
    x = np.arange(len(labels))
    cpu_rps, db_rps = [], []
    cpu_p99, db_p99 = [], []
    mem_peak, img_size = [], []

    for tag, _ in TAGS:
        c = load_oha(results_dir / f"{tag}_cpu.json")
        d = load_oha(results_dir / f"{tag}_db.json")
        cpu_rps.append(c.get("summary", {}).get("requestsPerSec", 0.0) or 0.0)
        db_rps.append(d.get("summary", {}).get("requestsPerSec", 0.0) or 0.0)
        cpu_p99.append((c.get("latencyPercentiles", {}).get("p99", 0.0) or 0.0) * 1000.0)
        db_p99.append((d.get("latencyPercentiles", {}).get("p99", 0.0) or 0.0) * 1000.0)
        mem_peak.append(read_int(results_dir / f"{tag}_mem_peak_bytes.txt") / (1024 * 1024))
        img_size.append(read_int(results_dir / f"{tag}_image_size.txt") / (1024 * 1024))

    fig, axes = plt.subplots(2, 2, figsize=(16, 10), dpi=200)
    w = 0.36

    ax = axes[0, 0]
    ax.bar(x - w / 2, cpu_rps, w, label="/index.php (CPU)", color="#2563eb")
    ax.bar(x + w / 2, db_rps, w, label="/db.php (MySQL)", color="#10b981")
    ax.set_title("Throughput (Requests/sec - Higher is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[0, 1]
    ax.bar(x - w / 2, cpu_p99, w, label="/index.php (CPU)", color="#f59e0b")
    ax.bar(x + w / 2, db_p99, w, label="/db.php (MySQL)", color="#ef4444")
    ax.set_title("p99 Tail Latency (ms - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[1, 0]
    ax.bar(x, mem_peak, width=0.5, color="#8b5cf6")
    ax.set_title("cgroup v2 Peak Memory (MiB - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    ax = axes[1, 1]
    ax.bar(x, img_size, width=0.5, color="#0ea5e9")
    ax.set_title("Docker Image Size (MiB - Lower is Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle("Raddy + Rust PHP (Proxy vs In-Process) vs FrankenPHP Benchmark", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0.02, 1, 0.96])
    fig.savefig(out_path)
    print(f"Saved chart to {out_path}")

if __name__ == "__main__":
    main()
