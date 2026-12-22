#!/usr/bin/env python3
import sys
from pathlib import Path

from oha_metrics import load_case

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

TAGS = [
    ("frankenphp-glibc",         "FrankenPHP\n(glibc)"),
    ("frankenphp-worker-glibc",  "FrankenPHP\nWorker"),
    ("php-rust-glibc",           "php-rust\n(glibc)"),
    ("php-rust-musl",            "php-rust\n(musl)"),
    ("ferric-glibc",              "FerricPHP\n(glibc)"),
    ("ferric-musl",               "FerricPHP\n(musl)"),
    ("ferric-worker-glibc",       "FerricPHP Wkr\n(glibc)"),
    ("ferric-worker-musl",        "FerricPHP Wkr\n(musl)"),
    ("raddy-ferric-glibc",        "Raddy+FerricPHP\n(glibc)"),
    ("raddy-ferric-musl",         "Raddy+FerricPHP\n(musl)"),
    ("raddy-ferric-worker-glibc", "Raddy+FerricPHP\nWkr(glibc)"),
    ("raddy-ferric-worker-musl",  "Raddy+FerricPHP\nWkr(musl)"),
    ("raddy-php-rust-glibc",     "Raddy+phpr\n(glibc)"),
    ("raddy-php-rust-musl",      "Raddy+phpr\n(musl)"),
]

def read_int(path: Path) -> float:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except Exception:
        return np.nan

def get_rps(metrics) -> float:
    return metrics["rps"] if metrics and metrics["clean"] else np.nan

def get_p99(metrics) -> float:
    return metrics["p99_ms"] if metrics and metrics["clean"] and metrics["p99_ms"] is not None else np.nan

def set_xticks_labels(ax, x, labels):
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5, rotation=18, ha="right")

def main():
    results_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "./results")
    out_path = Path(sys.argv[2] if len(sys.argv) > 2 else results_dir / "benchmark_charts.png")

    labels = [lbl for _, lbl in TAGS]
    x = np.arange(len(labels))

    cpu_rps, spike_rps, post_rps, static_rps = [], [], [], []
    db_rps, db_rw_rps, large_rps = [], [], []
    cpu_p99, spike_p99, post_p99, static_p99 = [], [], [], []
    db_p99, db_rw_p99, large_p99 = [], [], []
    mem_idle, mem_peak, startup_ms, img_size = [], [], [], []

    for tag, _ in TAGS:
        c = load_case(results_dir, tag, "cpu")
        sp = load_case(results_dir, tag, "spike")
        po = load_case(results_dir, tag, "post")
        st = load_case(results_dir, tag, "static")
        d = load_case(results_dir, tag, "db")
        drw = load_case(results_dir, tag, "db_rw")
        lg = load_case(results_dir, tag, "large")

        cpu_rps.append(get_rps(c))
        spike_rps.append(get_rps(sp))
        post_rps.append(get_rps(po))
        static_rps.append(get_rps(st))
        db_rps.append(get_rps(d))
        db_rw_rps.append(get_rps(drw))
        large_rps.append(get_rps(lg))

        cpu_p99.append(get_p99(c))
        spike_p99.append(get_p99(sp))
        post_p99.append(get_p99(po))
        static_p99.append(get_p99(st))
        db_p99.append(get_p99(d))
        db_rw_p99.append(get_p99(drw))
        large_p99.append(get_p99(lg))

        mem_idle.append(read_int(results_dir / f"{tag}_mem_idle_bytes.txt") / (1024 * 1024))
        mem_peak.append(read_int(results_dir / f"{tag}_mem_peak_bytes.txt") / (1024 * 1024))
        startup_ms.append(read_int(results_dir / f"{tag}_startup_ms.txt"))
        img_size.append(read_int(results_dir / f"{tag}_image_size.txt") / (1024 * 1024))

    fig, axes = plt.subplots(3, 2, figsize=(19, 14), dpi=200)
    kw = dict(linewidth=2.2, markersize=6.5)

    ax = axes[0, 0]
    ax.plot(x, cpu_rps, marker="o", label="/index.php (c=100)", color="#2563eb", **kw)
    ax.plot(x, spike_rps, marker="s", linestyle="--", label="/index.php Spike (c=300)", color="#1d4ed8", **kw)
    ax.plot(x, post_rps, marker="^", label="/post.php (POST JSON)", color="#0ea5e9", **kw)
    ax.plot(x, static_rps, marker="D", label="/static/app.js (16KB)", color="#14b8a6", **kw)
    ax.set_title("HTTP / JSON / Static Throughput (HTTP 200/sec - Higher is Better)")
    set_xticks_labels(ax, x, labels)
    ax.legend(fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.35)

    ax = axes[0, 1]
    ax.plot(x, db_rps, marker="o", label="/db.php (1-row Read)", color="#10b981", **kw)
    ax.plot(x, db_rw_rps, marker="s", label="/db_rw.php (20-row R+W)", color="#059669", **kw)
    ax.plot(x, large_rps, marker="^", label="/large.php (Large JSON)", color="#6366f1", **kw)
    ax.set_title("DB & Large Payload Throughput (HTTP 200/sec - Higher is Better)")
    set_xticks_labels(ax, x, labels)
    ax.legend(fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.35)

    ax = axes[1, 0]
    ax.plot(x, cpu_p99, marker="o", label="/index.php (c=100)", color="#f59e0b", **kw)
    ax.plot(x, spike_p99, marker="s", linestyle="--", label="/index.php Spike (c=300)", color="#d97706", **kw)
    ax.plot(x, post_p99, marker="^", label="/post.php (POST JSON)", color="#eab308", **kw)
    ax.plot(x, static_p99, marker="D", label="/static/app.js (16KB)", color="#14b8a6", **kw)
    ax.set_title("HTTP / JSON / Static p99 Latency (ms - Lower is Better)")
    set_xticks_labels(ax, x, labels)
    ax.legend(fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.35)

    ax = axes[1, 1]
    ax.plot(x, db_p99, marker="o", label="/db.php (1-row Read)", color="#ef4444", **kw)
    ax.plot(x, db_rw_p99, marker="s", label="/db_rw.php (20-row R+W)", color="#b91c1c", **kw)
    ax.plot(x, large_p99, marker="^", label="/large.php (Large JSON)", color="#ec4899", **kw)
    ax.set_title("DB & Large Payload p99 Latency (ms - Lower is Better)")
    set_xticks_labels(ax, x, labels)
    ax.legend(fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.35)

    ax = axes[2, 0]
    ax.plot(x, mem_peak, marker="s", label="Peak Memory (MiB)", color="#8b5cf6", **kw)
    ax.plot(x, mem_idle, marker="o", linestyle="--", label="Idle Memory (MiB)", color="#a78bfa", **kw)
    ax.fill_between(x, mem_idle, mem_peak, color="#8b5cf6", alpha=0.12)
    ax.set_title("cgroup v2 Memory Profile: Idle vs Peak (MiB - Lower is Better)")
    set_xticks_labels(ax, x, labels)
    ax.legend(fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.35)

    ax = axes[2, 1]
    l1 = ax.plot(x, startup_ms, marker="o", label="Cold Start (ms)", color="#14b8a6", **kw)
    ax.set_ylabel("Cold Start (ms)", color="#0f766e", fontsize=9)
    set_xticks_labels(ax, x, labels)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax2 = ax.twinx()
    l2 = ax2.plot(x, img_size, marker="^", linestyle="--", label="Image Size (MiB)", color="#0ea5e9", **kw)
    ax2.set_ylabel("Image Size (MiB)", color="#0369a1", fontsize=9)
    lines = l1 + l2
    ax.legend(lines, [l.get_label() for l in lines], fontsize=8, loc="upper right")
    ax.set_title("Cold Start Time (ms) & Docker Image Size (MiB - Lower is Better)")

    fig.suptitle("Raddy + Rust PHP (Classic vs Worker / Standalone vs In-Process) vs FrankenPHP", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0.02, 1, 0.96])
    fig.savefig(out_path)
    print(f"Saved chart to {out_path}")

if __name__ == "__main__":
    main()
