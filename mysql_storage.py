"""Record only the MySQL filesystem and flush settings seen after the benchmark."""

import json
import re
import sys
from pathlib import Path

LIMITS = {"innodb_flush_log_at_trx_commit": 2, "sync_binlog": 2**32 - 1, "log_bin": 1}


def valid(storage):
    if not isinstance(storage, dict):
        return False
    fs = storage.get("filesystem")
    if not isinstance(fs, str) or not re.fullmatch(
        r"[a-zA-Z][a-zA-Z0-9_./+-]{0,31}", fs
    ):
        return False
    for key, maximum in LIMITS.items():
        value = storage.get(key)
        if type(value) is not int or not 0 <= value <= maximum:
            return False
    size = storage.get("tmpfs_bytes")
    return (type(size) is int and 0 < size < 2**64) if fs == "tmpfs" else size is None


def parse(text):
    settings, stats = text.splitlines()
    datadir, flush, sync, log_bin = settings.split("\t")
    if datadir.rstrip("/") != "/var/lib/mysql":
        raise ValueError(
            "The filesystem probe does not cover this MySQL data directory"
        )
    fs, size, blocks = stats.split()
    if not all(s.isdecimal() for s in (flush, sync, log_bin, size, blocks)):
        raise ValueError("Invalid MySQL storage counters")
    storage = {
        "filesystem": fs,
        "innodb_flush_log_at_trx_commit": int(flush),
        "sync_binlog": int(sync),
        "log_bin": int(log_bin),
    }
    if int(size) <= 0 or int(blocks) <= 0:
        raise ValueError("Invalid stat output")
    if fs == "tmpfs":
        storage["tmpfs_bytes"] = int(size) * int(blocks)
    if not valid(storage):
        raise ValueError("Invalid MySQL storage metadata")
    return storage


def record(path, text):
    storage = parse(text)
    info = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(info, dict):
        raise TypeError("Expected host information")
    info["mysql_storage"] = storage
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(path)


def report_rows(storage):
    if not valid(storage):
        return []
    fs = storage["filesystem"]
    size = (
        f"（上限 {storage['tmpfs_bytes'] / 2**20:,.1f} MiB）" if fs == "tmpfs" else ""
    )
    settings = " / ".join(f"`{key}={storage[key]}`" for key in LIMITS)
    return [
        f"| MySQL データ領域（計測後） | `/var/lib/mysql` のファイルシステム `{fs}`{size} |",
        f"| MySQL 同期設定（計測後） | {settings} |",
    ]


if __name__ == "__main__":
    try:
        record(Path(sys.argv[1]), sys.stdin.read())
    except (OSError, TypeError, ValueError):
        sys.exit(1)
