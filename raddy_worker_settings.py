"""Keep only explicit pool settings from the mounted Raddy worker config."""

import json
import sys
from pathlib import Path

WORKER_TAGS = ("raddy-ferric-worker-glibc", "raddy-ferric-worker-musl")


def explicit_pool(pool):
    return isinstance(pool, dict) and all(
        type(pool.get(k)) is int and pool[k] > 0 for k in ("threads", "queue")
    )


def read_settings(config):
    """Return a unique Worker pool with explicit thread and queue sizes."""
    try:
        handlers = [
            handler
            for server in config["apps"]["http"]["servers"].values()
            for route in server.get("routes", [])
            for handler in route.get("handle", [])
            if handler.get("handler") == "php_embed"
            and isinstance(handler.get("worker"), str)
            and handler["worker"]
        ]
        if len(handlers) == 1:
            pool = {key: handlers[0][key] for key in ("threads", "queue")}
            if explicit_pool(pool):
                return pool
    except (KeyError, TypeError, AttributeError):
        pass
    return None


def record(host_path, tag, config):
    pool = read_settings(config)
    if tag not in WORKER_TAGS or not pool:
        return False
    info = json.loads(host_path.read_text(encoding="utf-8"))
    info.setdefault("raddy_worker_settings", {})[tag] = pool
    tmp = host_path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    tmp.replace(host_path)
    return True


if __name__ == "__main__":
    try:
        saved = record(Path(sys.argv[1]), sys.argv[2], json.load(sys.stdin))
    except (OSError, ValueError):
        saved = False
    sys.exit(0 if saved else 1)
