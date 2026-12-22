#!/usr/bin/env bash
set -euo pipefail

RESULTS_DIR="./results"
mkdir -p "${RESULTS_DIR}"

ALL_TAGS=(
  "frankenphp-glibc"
  "frankenphp-worker-glibc"
  "php-rust-glibc"
  "php-rust-musl"
  "ferric-glibc"
  "ferric-musl"
  "ferric-worker-glibc"
  "ferric-worker-musl"
  "raddy-ferric-glibc"
  "raddy-ferric-musl"
  "raddy-ferric-worker-glibc"
  "raddy-ferric-worker-musl"
  "raddy-php-rust-glibc"
  "raddy-php-rust-musl"
)

ALL_SCENARIOS=("cpu" "db" "post" "large" "db_rw" "spike" "static")

if [ -n "${TARGET_TAGS:-}" ]; then
  read -r -a TAGS <<< "${TARGET_TAGS}"
  echo "==> 個別再計測モード: ${TAGS[*]}"
else
  TAGS=("${ALL_TAGS[@]}")
  echo "==> 全パターン計測モード: ${TAGS[*]}"
fi

if [ -n "${SCENARIOS:-}" ]; then
  read -r -a SELECTED_SCENARIOS <<< "${SCENARIOS}"
  echo "==> 計測シナリオ指定: ${SELECTED_SCENARIOS[*]}"
else
  SELECTED_SCENARIOS=("${ALL_SCENARIOS[@]}")
fi

should_run_scenario() {
  local target="$1"
  local s
  for s in "${SELECTED_SCENARIOS[@]}"; do
    [ "$s" = "$target" ] && return 0
  done
  return 1
}

configure_cpuset() {
  local cores
  cores=$(nproc 2>/dev/null || echo 1)
  if [ "${cores}" -ge 6 ]; then
    export CPUSET_APP="${CPUSET_APP:-0,1}"
    export CPUSET_MYSQL="${CPUSET_MYSQL:-2,3}"
    export CPUSET_BENCH="${CPUSET_BENCH:-4,5}"
  elif [ "${cores}" -ge 4 ]; then
    export CPUSET_APP="${CPUSET_APP:-0,1}"
    export CPUSET_MYSQL="${CPUSET_MYSQL:-2}"
    export CPUSET_BENCH="${CPUSET_BENCH:-3}"
  else
    local max_idx=$((cores - 1))
    [ "${max_idx}" -lt 0 ] && max_idx=0
    export CPUSET_APP="${CPUSET_APP:-0-${max_idx}}"
    export CPUSET_MYSQL="${CPUSET_MYSQL:-0-${max_idx}}"
    export CPUSET_BENCH="${CPUSET_BENCH:-0-${max_idx}}"
  fi
  echo "==> Host logical cores: ${cores} | Assigned cpuset -> APP:${CPUSET_APP}, MYSQL:${CPUSET_MYSQL}, BENCH:${CPUSET_BENCH}"
}

collect_host_info() {
  local out_file="${RESULTS_DIR}/host_info.json"
  python3 - "$out_file" <<'PY'
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone

out_file = sys.argv[1]

def run_cmd(cmd):
    try:
        return subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""

cpu_model = ""
lscpu_out = run_cmd(["lscpu"])
for line in lscpu_out.splitlines():
    if line.lower().startswith("model name:"):
        cpu_model = line.split(":", 1)[1].strip()
        break
if not cpu_model and os.path.exists("/proc/cpuinfo"):
    with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.lower().startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break

mem_total_gib = 0.0
if os.path.exists("/proc/meminfo"):
    with open("/proc/meminfo", "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if line.startswith("MemTotal:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    mem_total_gib = round(int(parts[1]) / (1024 * 1024), 2)
                break

payload = b"raddy-php-benchmark" * 64
t0 = time.perf_counter()
h = hashlib.sha256()
for _ in range(200_000):
    h.update(payload)
_ = h.digest()
cpu_bench_ms = round((time.perf_counter() - t0) * 1000.0, 2)

info = {
    "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "cpu_model": cpu_model or "unknown",
    "logical_cores": os.cpu_count() or 1,
    "arch": platform.machine(),
    "kernel": platform.release(),
    "mem_total_gib": mem_total_gib,
    "cpuset_app": os.environ.get("CPUSET_APP", ""),
    "cpuset_mysql": os.environ.get("CPUSET_MYSQL", ""),
    "cpuset_bench": os.environ.get("CPUSET_BENCH", ""),
    "cpu_bench_sha256_ms": cpu_bench_ms,
    "runner_name": os.environ.get("RUNNER_NAME", ""),
    "runner_os": os.environ.get("RUNNER_OS", ""),
    "github_run_id": os.environ.get("GITHUB_RUN_ID", ""),
    "github_run_number": os.environ.get("GITHUB_RUN_NUMBER", ""),
    "github_sha": os.environ.get("GITHUB_SHA", "")[:7],
}

with open(out_file, "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=2)
    f.write("\n")

print(
    f"==> Host info: {info['cpu_model']} ({info['logical_cores']} vCPU, {info['mem_total_gib']} GiB RAM, "
    f"sha256-bench {info['cpu_bench_sha256_ms']} ms)"
)
PY
}

configure_cpuset
collect_host_info

read_cgroup_file() {
  local path="$1"
  local out
  if out="$(docker exec bench-app /usr/local/bin/entrypoint --cat "$path" 2>/dev/null)" && [ -n "$out" ]; then
    printf '%s\n' "$out"
    return 0
  fi
  if out="$(docker exec bench-app cat "$path" 2>/dev/null)" && [ -n "$out" ]; then
    printf '%s\n' "$out"
    return 0
  fi
  return 1
}

read_cgroup_mem_peak() {
  read_cgroup_file /sys/fs/cgroup/memory.peak || \
    read_cgroup_file /sys/fs/cgroup/memory/memory.max_usage_in_bytes || \
    echo "0"
}

read_cgroup_cpu_stat() {
  if read_cgroup_file /sys/fs/cgroup/cpu.stat; then
    return 0
  fi
  local ns
  ns="$(read_cgroup_file /sys/fs/cgroup/cpuacct/cpuacct.usage || true)"
  if [ -n "$ns" ]; then
    echo "usage_usec $((ns / 1000))"
  else
    echo "usage_usec 0"
  fi
}

# Capture immutable container image IDs, even if a tag was moved after startup.
record_image() {
  local name="$1" source="$2" ref="$3" details
  if [[ "$source" == container ]]; then
    if ! ref="$(docker container inspect --format '{{.Image}}' "$ref")"; then
      echo "WARNING: Could not read container image ID for $name" >&2
      return 0
    fi
  fi
  local format='{{printf "%s\t%s/%s\t%s" .Id .Os .Architecture (json .RepoDigests)}}'
  if [[ -n "$ref" ]] && details="$(docker image inspect --format "$format" "$ref")" && [[ -n "$details" ]]; then
    printf '%s\t%s\t%s\n' "$name" "$source" "$details" >> "$IMAGE_RECORD"
  else
    echo "WARNING: Could not record image metadata for $name" >&2
  fi
}

# Read outside oha's timed interval. A missing snapshot must not look like zero writes.
snapshot_db_status() {
  local out="$1"
  local query="SHOW GLOBAL STATUS WHERE Variable_name IN (
    'Com_update', 'Com_commit', 'Innodb_rows_updated',
    'Innodb_row_lock_waits', 'Innodb_row_lock_time', 'Innodb_log_waits',
    'Innodb_buffer_pool_wait_free', 'Innodb_data_fsyncs'
  )"
  if ! docker compose exec -T mysql sh -c \
      'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" --batch --skip-column-names -e "$1"' \
      sh "$query" > "$out"; then
    : > "$out"
    echo "WARNING: Could not collect MySQL status for $out" >&2
  fi
}

IMAGE_RECORD="${RESULTS_DIR}/images.tsv"
printf 'name\tsource\timage_id\tplatform\trepo_digests\n' > "$IMAGE_RECORD"

docker compose up -d mysql
until docker compose exec -T mysql mysqladmin ping -h localhost -ubench -pbenchpass --silent; do
  sleep 2
done

# Drain in-flight requests at the deadline. Bound the wait if a server stalls.
OHA=(docker compose run --rm --no-deps bench --no-tui -w -t "${OHA_TIMEOUT:-30s}")

for TAG in "${TAGS[@]}"; do
  export CADDYFILE="./Caddyfile"
  export FERRIC_WORKER=""
  export RADDY_EMBED_CONFIG="./raddy_embed.json"

  case "${TAG}" in
    frankenphp-glibc)
      export IMAGE_TAG="frankenphp-glibc"
      export CADDYFILE="./Caddyfile.frankenphp"
      ;;
    frankenphp-worker-glibc)
      export IMAGE_TAG="frankenphp-glibc"
      export CADDYFILE="./Caddyfile.frankenphp.worker"
      ;;
    ferric-worker-glibc)
      export IMAGE_TAG="ferric-glibc"
      export FERRIC_WORKER="/var/www/html/worker.php"
      ;;
    ferric-worker-musl)
      export IMAGE_TAG="ferric-musl"
      export FERRIC_WORKER="/var/www/html/worker.php"
      ;;
    raddy-ferric-worker-glibc)
      export IMAGE_TAG="raddy-ferric-glibc"
      export RADDY_EMBED_CONFIG="./raddy_embed.worker.json"
      ;;
    raddy-ferric-worker-musl)
      export IMAGE_TAG="raddy-ferric-musl"
      export RADDY_EMBED_CONFIG="./raddy_embed.worker.json"
      ;;
    *)
      export IMAGE_TAG="${TAG}"
      ;;
  esac

  echo "=================================================="
  echo " Benchmarking: ${TAG} (image: ${REGISTRY_PREFIX:-raddy-php}:${IMAGE_TAG})"
  echo "=================================================="

  rm -f "${RESULTS_DIR}/${TAG}_"*.json "${RESULTS_DIR}/${TAG}_"*.txt

  startup_start_ns=$(date +%s%N)
  docker compose up -d --force-recreate app

  ready=0
  startup_end_ns="${startup_start_ns}"
  for _ in $(seq 1 400); do
    if curl -fsS http://localhost:8080/index.php > /dev/null 2>&1; then
      startup_end_ns=$(date +%s%N)
      ready=1
      break
    fi
    sleep 0.05
  done
  if [ "$ready" -ne 1 ]; then
    echo "ERROR: ${TAG} failed healthcheck on http://localhost:8080/index.php"
    docker logs bench-app || true
    exit 1
  fi
  echo "$(( (startup_end_ns - startup_start_ns) / 1000000 ))" > "${RESULTS_DIR}/${TAG}_startup_ms.txt"

  docker inspect bench-app bench-mysql --format '{{.Name}}: {{.HostConfig.CpusetCpus}}' > "${RESULTS_DIR}/${TAG}_cpuset.txt"
  (read_cgroup_file /sys/fs/cgroup/memory.current || read_cgroup_file /sys/fs/cgroup/memory/memory.usage_in_bytes || echo "0") > "${RESULTS_DIR}/${TAG}_mem_idle_bytes.txt"
  read_cgroup_cpu_stat > "${RESULTS_DIR}/${TAG}_cpu_stat_start.txt"
  date +%s%6N > "${RESULTS_DIR}/${TAG}_wall_start_usec.txt"

  "${OHA[@]}" -z 5s -c 50 http://app/index.php > /dev/null

  if should_run_scenario "cpu"; then
    "${OHA[@]}" --output-format json -z 30s -c 100 http://app/index.php     > "${RESULTS_DIR}/${TAG}_cpu.json"
  fi

  if should_run_scenario "db"; then
    "${OHA[@]}" --output-format json -z 30s -c 100 http://app/db.php     > "${RESULTS_DIR}/${TAG}_db.json"
  fi

  if should_run_scenario "post"; then
    "${OHA[@]}" --output-format json -z 15s -c 100 \
      -m POST -H "Content-Type: application/json" -d '{"user":"bench","items":[1,2,3,4,5],"note":"benchmark-payload"}' \
      http://app/post.php > "${RESULTS_DIR}/${TAG}_post.json"
  fi

  if should_run_scenario "large"; then
    "${OHA[@]}" --output-format json -z 15s -c 100 http://app/large.php     > "${RESULTS_DIR}/${TAG}_large.json"
  fi

  if should_run_scenario "db_rw"; then
    snapshot_db_status "${RESULTS_DIR}/${TAG}_db_rw_before.txt"
    "${OHA[@]}" --output-format json -z 15s -c 100 http://app/db_rw.php     > "${RESULTS_DIR}/${TAG}_db_rw.json"
    snapshot_db_status "${RESULTS_DIR}/${TAG}_db_rw_after.txt"
  fi

  if should_run_scenario "spike"; then
    "${OHA[@]}" --output-format json -z 15s -c 300 http://app/index.php     > "${RESULTS_DIR}/${TAG}_spike.json"
  fi

  if should_run_scenario "static"; then
    "${OHA[@]}" --output-format json -z 15s -c 100 http://app/static/app.js   > "${RESULTS_DIR}/${TAG}_static.json"
  fi

  date +%s%6N > "${RESULTS_DIR}/${TAG}_wall_end_usec.txt"
  read_cgroup_cpu_stat > "${RESULTS_DIR}/${TAG}_cpu_stat_end.txt"
  read_cgroup_mem_peak > "${RESULTS_DIR}/${TAG}_mem_peak_bytes.txt"

  docker image inspect "${REGISTRY_PREFIX:-raddy-php}:${IMAGE_TAG}" --format "{{.Size}}" > "${RESULTS_DIR}/${TAG}_image_size.txt"

  # Capture the actual mounted settings after all timings and cgroup snapshots.
  case "${TAG}" in
    raddy-ferric-worker-glibc|raddy-ferric-worker-musl)
      if ! docker exec bench-app /usr/local/bin/entrypoint --cat /etc/caddy/raddy.json | \
           python3 raddy_worker_settings.py "${RESULTS_DIR}/host_info.json" "${TAG}"; then
        echo "WARNING: Could not record worker settings for ${TAG}" >&2
      fi
      ;;
  esac

  record_image "$TAG" container bench-app
  docker compose stop app && docker compose rm -f app
done

# Read the running container after all timings. Do not infer the backing
# filesystem from a Compose file or from the number of fsync calls.
if ! storage="$(docker compose exec -T mysql sh -ec '
    MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" --batch --skip-column-names \
      -e "SELECT @@GLOBAL.datadir, @@GLOBAL.innodb_flush_log_at_trx_commit, @@GLOBAL.sync_binlog, @@GLOBAL.log_bin"
    stat -f -c "%T %S %b" /var/lib/mysql
  ')" || ! python3 -B mysql_storage.py "${RESULTS_DIR}/host_info.json" <<< "$storage"; then
  echo "WARNING: Could not record MySQL storage settings" >&2
fi

record_image mysql container bench-mysql
# oha is run with --rm. Record the local image reference separately from observed container IDs.
if bench_image="$(docker compose --profile bench config --format json | \
    python3 -c 'import json, sys; print(json.load(sys.stdin)["services"]["bench"]["image"])')"; then
  record_image oha reference "$bench_image"
else
  echo "WARNING: Could not resolve the oha image reference" >&2
fi

python3 summarize_bench.py "${RESULTS_DIR}" | tee "${RESULTS_DIR}/report.md"

if [ -f "./plot_bench_charts.py" ] && python3 -c "import matplotlib, numpy" >/dev/null 2>&1; then
  python3 plot_bench_charts.py "${RESULTS_DIR}" "${RESULTS_DIR}/benchmark_charts.png"
else
  echo "==> [SKIP] plot_bench_charts.py または matplotlib/numpy が未導入のためグラフ生成をスキップしました。"
fi
