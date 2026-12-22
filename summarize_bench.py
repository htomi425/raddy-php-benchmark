#!/usr/bin/env python3
import json
import sys
from pathlib import Path

from mysql_storage import report_rows
from oha_metrics import load_case
from raddy_worker_settings import WORKER_TAGS, explicit_pool

BASELINE_TAG = "frankenphp-worker-glibc"

TAGS = [
    ("frankenphp-glibc",         "FrankenPHP 公式 (Go + C / glibc)"),
    ("frankenphp-worker-glibc",  "FrankenPHP 公式 Worker (Go + C / glibc)"),
    ("php-rust-glibc",           "php-rust × glibc (distroless/cc)"),
    ("php-rust-musl",            "php-rust × musl (distroless/static)"),
    ("ferric-glibc",              "FerricPHP × glibc (distroless/cc)"),
    ("ferric-musl",               "FerricPHP × musl (distroless/static)"),
    ("ferric-worker-glibc",       "FerricPHP Worker × glibc (distroless/cc)"),
    ("ferric-worker-musl",        "FerricPHP Worker × musl (distroless/static)"),
    ("raddy-ferric-glibc",        "Raddy + FerricPHP インプロセス × glibc"),
    ("raddy-ferric-musl",         "Raddy + FerricPHP インプロセス × musl"),
    ("raddy-ferric-worker-glibc", "Raddy + FerricPHP Worker × glibc"),
    ("raddy-ferric-worker-musl",  "Raddy + FerricPHP Worker × musl"),
    ("raddy-php-rust-glibc",     "Raddy + php-rust インプロセス × glibc"),
    ("raddy-php-rust-musl",      "Raddy + php-rust インプロセス × musl"),
]

def read_int(path: Path) -> int:
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except Exception:
        return 0

def parse_counters(path: Path) -> dict:
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) == 2 and parts[1].isdigit():
            out[parts[0]] = int(parts[1])
    return out

def render_host_info(results_dir: Path) -> str:
    host_path = results_dir / "host_info.json"
    if not host_path.exists():
        return ""
    try:
        info = json.loads(host_path.read_text(encoding="utf-8"))
    except Exception:
        return ""
    run_label = ""
    if info.get("github_run_number"):
        run_label = f"#{info['github_run_number']}"
        if info.get("github_sha"):
            run_label += f" (`{info['github_sha']}`)"
    lines = [
        "## 0. 計測環境（ランナー情報）",
        "",
        "| 項目 | 値 |",
        "| :--- | :--- |",
        f"| 計測時刻 (UTC) | {info.get('timestamp_utc', '-')} |",
        f"| CPU モデル | {info.get('cpu_model', '-')} ({info.get('arch', '-')}) |",
        f"| 論理コア / メモリ | {info.get('logical_cores', '-')} vCPU / {info.get('mem_total_gib', '-')} GiB |",
        f"| カーネル | {info.get('kernel', '-')} |",
        f"| cpuset 割り当て | APP: `{info.get('cpuset_app', '-')}` / MYSQL: `{info.get('cpuset_mysql', '-')}` / BENCH: `{info.get('cpuset_bench', '-')}` |",
        f"| 単一コア基準 (SHA-256) | {info.get('cpu_bench_sha256_ms', '-')} ms |",
    ]
    lines.extend(report_rows(info.get("mysql_storage")))
    pools = info.get("raddy_worker_settings")
    if isinstance(pools, dict):
        for tag, label in TAGS:
            pool = pools.get(tag)
            if tag in WORKER_TAGS and explicit_pool(pool):
                lines.append(f"| {label} の設定 | `threads={pool['threads']}` / `queue={pool['queue']}` |")
    if run_label:
        lines.append(f"| CI Run | {run_label} |")
    lines.append("")
    lines.append("実行時のイメージ識別子・`platform`・`repo_digests` は [images.tsv](images.tsv) を参照してください。")
    lines.append("")
    return "\n".join(lines)

def _format_rps(metrics, best):
    value = f"{metrics['rps']:,.1f}"
    if metrics["body_error"]:
        return f"{value} ※{metrics['body_error']}・比較対象外"
    if metrics["clean"] and metrics["rps"] == best:
        return f"**{value}**"
    return value


def _format_ratio(tag, comparable):
    if tag not in comparable or BASELINE_TAG not in comparable:
        return "-"
    if tag == BASELINE_TAG:
        return "1.00× (基準)"
    ratio = comparable[tag] / comparable[BASELINE_TAG]
    return f"{ratio:.2f}×"


def render_oha_table(title: str, results_dir: Path, suffix: str) -> str:
    rows = [(tag, label, load_case(results_dir, tag, suffix)) for tag, label in TAGS]
    comparable = {tag: m["rps"] for tag, _, m in rows if m and m["clean"]}
    best = max(comparable.values(), default=None)
    lines = [
        f"## {title}",
        "",
        "| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tag, label, m in rows:
        if not m:
            lines.append(f"| {label} | - | - | - | - | - | - | - / - / - / - |")
            continue
        rps_str = _format_rps(m, best)
        ratio_str = _format_ratio(tag, comparable)
        latency = " | ".join(
            f"{m[key]:.2f}" if m[key] is not None else "-"
            for key in ("avg_ms", "p50_ms", "p95_ms", "p99_ms")
        )
        lines.append(
            f"| {label} | {rps_str} | {ratio_str} | {latency} | "
            f"{m['ok_200']:,} / {m['non200']:,} / {m['other_errors']:,} / {m['aborted']:,} |"
        )
    lines.append("")
    return "\n".join(lines)

def _change_rates(metrics, updates, commits, changed):
    # db_rw issues one single-row UPDATE and one COMMIT per success.
    if metrics["clean"] and updates == commits == metrics["ok_200"] and changed <= updates:
        fraction = changed / updates
        return f"{metrics['rps'] * fraction:,.1f}", f"{fraction:.1%}"
    return "-", "-"


def _valid_counters(keys, before, after):
    return all(k in before and k in after and after[k] >= before[k] for k in keys)


def _render_db_waits(snapshots):
    keys = (
        "Innodb_row_lock_waits", "Innodb_row_lock_time", "Innodb_log_waits",
        "Innodb_buffer_pool_wait_free", "Innodb_data_fsyncs",
    )
    if not any(k in before or k in after for _, before, after in snapshots for k in keys):
        return ""  # Older artifacts only recorded write counts.
    rows = []
    for label, before, after in snapshots:
        values = [
            f"{after[k] - before[k]:,}" if _valid_counters((k,), before, after) else "-"
            for k in keys
        ]
        rows.append(f"| {label} | {' | '.join(values)} |")
    return "\n".join([
        "",
        "### DB 読み書き中の InnoDB の待ちと同期",
        "",
        "| 構成パターン | 行ロック待ち (回) | 行ロック待ち合計 (ms) | ログバッファ待ち (回) | 空きページ待ち (回) | fsync (回) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
        *rows,
        "",
        (
            "専用 MySQL の計測前後の差です。取得できない値や減少したカウンターは `-` で示します。"
            "行ロック待ち時間は全処理の合計です。fsync はバックグラウンド処理を含む回数です。"
            "これらの集計だけでは個々のリクエストの遅延原因を特定できません。"
        ),
        "",
    ])


def render_db_changes(results_dir: Path) -> str:
    keys = ("Com_update", "Com_commit", "Innodb_rows_updated")
    rows = []
    snapshots = []
    for tag, label in TAGS:
        start = results_dir / f"{tag}_db_rw_before.txt"
        end = results_dir / f"{tag}_db_rw_after.txt"
        if not (start.exists() or end.exists()):
            continue  # Older artifacts and runs without db_rw.
        m = load_case(results_dir, tag, "db_rw")
        if not m:
            continue
        before, after = parse_counters(start), parse_counters(end)
        snapshots.append((label, before, after))
        ok = m["ok_200"]
        if not _valid_counters(keys, before, after):
            rows.append(f"| {label} | {ok:,} | - | - | - | - | - |")
            continue
        updates, commits, changed = (after[k] - before[k] for k in keys)
        rate, share = _change_rates(m, updates, commits, changed)
        rows.append(f"| {label} | {ok:,} | {updates:,} | {commits:,} | {changed:,} | {rate} | {share} |")

    if not rows:
        return ""
    return "\n".join([
        "### MySQL の更新状況",
        "",
        "| 構成パターン | HTTP 200 | UPDATE | COMMIT | 変更行数 | 変更行/s | 変更行数 / UPDATE |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        *rows,
        "",
        (
            "専用 MySQL の `Com_update`、`Com_commit`、`Innodb_rows_updated` の計測前後の差です。"
            "同じ行を同じ秒に再更新すると `updated_at` が変わらない場合があります。"
        ),
        (
            "他に書き込みがない前提で、全件成功し、HTTP 200・UPDATE・COMMIT が同数で、"
            "変更行数が UPDATE 数以下のときだけ、変更行数を oha の実測秒数と UPDATE 数でそれぞれ割って表示します。"
        ),
        "",
    ]) + _render_db_waits(snapshots)

def render_resource_table(results_dir: Path) -> str:
    lines = [
        "## 8. リソース効率・起動速度比較（cgroup v2 計測）",
        "",
        "| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間（7シナリオ合計） | スロットリング |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tag, label in TAGS:
        if not (results_dir / f"{tag}_image_size.txt").exists():
            continue
        img_mb = read_int(results_dir / f"{tag}_image_size.txt") / (1024 * 1024)
        startup_ms = read_int(results_dir / f"{tag}_startup_ms.txt")
        idle_mb = read_int(results_dir / f"{tag}_mem_idle_bytes.txt") / (1024 * 1024)
        peak_mb = read_int(results_dir / f"{tag}_mem_peak_bytes.txt") / (1024 * 1024)
        c_start = parse_counters(results_dir / f"{tag}_cpu_stat_start.txt")
        c_end = parse_counters(results_dir / f"{tag}_cpu_stat_end.txt")
        cpu_sec = max(0, c_end.get("usage_usec", 0) - c_start.get("usage_usec", 0)) / 1_000_000
        throt_ms = max(0, c_end.get("throttled_usec", 0) - c_start.get("throttled_usec", 0)) / 1_000
        lines.append(
            f"| {label} | {img_mb:.1f} MiB | {startup_ms:,} ms | {idle_mb:.1f} MiB | {peak_mb:.1f} MiB | {cpu_sec:.2f} s | {throt_ms:.1f} ms |"
        )
    lines.append("")
    return "\n".join(lines)

def main():
    results_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "./results")
    host_section = render_host_info(results_dir)
    if host_section:
        print(host_section)
    print("HTTP 200/s は HTTP 200 件数 ÷ 実測秒数。非200・エラー・打切がある行は順位と比率から除外。遅延は oha の全応答集計。\n")
    print(render_oha_table("1. CPU & JSON 処理性能 (`/index.php`, c=100)", results_dir, "cpu"))
    print(render_oha_table("2. MySQL I/O 並行処理性能 (`/db.php`, c=100)", results_dir, "db"))
    print(render_oha_table("3. POST JSON リクエスト処理 (`/post.php`, c=100)", results_dir, "post"))
    print(render_oha_table("4. 大容量 JSON レスポンス (`/large.php`, c=100)", results_dir, "large"))
    print(render_oha_table("5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)", results_dir, "db_rw"))
    db_changes = render_db_changes(results_dir)
    if db_changes:
        print(db_changes)
    print(render_oha_table("6. 高並列スパイク負荷 (`/index.php`, c=300)", results_dir, "spike"))
    print(render_oha_table("7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)", results_dir, "static"))
    print(render_resource_table(results_dir))

if __name__ == "__main__":
    main()
