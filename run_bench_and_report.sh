#!/usr/bin/env bash
set -euo pipefail

RESULTS_DIR="./results"
mkdir -p "${RESULTS_DIR}"

ALL_TAGS=(
  "frankenphp-glibc"
  "frankenphp-worker-glibc"
  "php-rust-glibc"
  "php-rust-musl"
  "buzzs-glibc"
  "buzzs-musl"
  "buzzs-worker-glibc"
  "buzzs-worker-musl"
  "raddy-buzzs-glibc"
  "raddy-buzzs-musl"
  "raddy-buzzs-worker-glibc"
  "raddy-buzzs-worker-musl"
  "raddy-php-rust-glibc"
  "raddy-php-rust-musl"
)

if [ -n "${TARGET_TAGS:-}" ]; then
  read -r -a TAGS <<< "${TARGET_TAGS}"
  echo "==> 個別再計測モード: ${TAGS[*]}"
else
  TAGS=("${ALL_TAGS[@]}")
  echo "==> 全パターン計測モード: ${TAGS[*]}"
fi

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

configure_cpuset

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

docker compose up -d mysql
until docker compose exec -T mysql mysqladmin ping -h localhost -ubench -pbenchpass --silent; do
  sleep 2
done

for TAG in "${TAGS[@]}"; do
  export CADDYFILE="./Caddyfile"
  export BUZZS_WORKER=""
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
    buzzs-worker-glibc)
      export IMAGE_TAG="buzzs-glibc"
      export BUZZS_WORKER="/var/www/html/worker.php"
      ;;
    buzzs-worker-musl)
      export IMAGE_TAG="buzzs-musl"
      export BUZZS_WORKER="/var/www/html/worker.php"
      ;;
    raddy-buzzs-worker-glibc)
      export IMAGE_TAG="raddy-buzzs-glibc"
      export RADDY_EMBED_CONFIG="./raddy_embed.worker.json"
      ;;
    raddy-buzzs-worker-musl)
      export IMAGE_TAG="raddy-buzzs-musl"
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

  docker compose run --rm --no-deps bench --no-tui -z 5s -c 50 http://app/index.php > /dev/null || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 30s -c 100 http://app/index.php     > "${RESULTS_DIR}/${TAG}_cpu.json" || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 30s -c 100 http://app/db.php     > "${RESULTS_DIR}/${TAG}_db.json" || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 15s -c 100 \
    -m POST -H "Content-Type: application/json" -d '{"user":"bench","items":[1,2,3,4,5],"note":"benchmark-payload"}' \
    http://app/post.php > "${RESULTS_DIR}/${TAG}_post.json" || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 15s -c 100 http://app/large.php     > "${RESULTS_DIR}/${TAG}_large.json" || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 15s -c 100 http://app/db_rw.php     > "${RESULTS_DIR}/${TAG}_db_rw.json" || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 15s -c 300 http://app/index.php     > "${RESULTS_DIR}/${TAG}_spike.json" || true

  docker compose run --rm --no-deps bench --no-tui --output-format json -z 15s -c 100 http://app/static/app.js   > "${RESULTS_DIR}/${TAG}_static.json" || true

  date +%s%6N > "${RESULTS_DIR}/${TAG}_wall_end_usec.txt"
  read_cgroup_cpu_stat > "${RESULTS_DIR}/${TAG}_cpu_stat_end.txt"
  read_cgroup_mem_peak > "${RESULTS_DIR}/${TAG}_mem_peak_bytes.txt"

  docker image inspect "${REGISTRY_PREFIX:-raddy-php}:${IMAGE_TAG}" --format "{{.Size}}" > "${RESULTS_DIR}/${TAG}_image_size.txt"

  docker compose stop app && docker compose rm -f app
done

python3 summarize_bench.py "${RESULTS_DIR}" | tee "${RESULTS_DIR}/report.md"

if [ -f "./plot_bench_charts.py" ] && python3 -c "import matplotlib, numpy" >/dev/null 2>&1; then
  python3 plot_bench_charts.py "${RESULTS_DIR}" "${RESULTS_DIR}/benchmark_charts.png"
else
  echo "==> [SKIP] plot_bench_charts.py または matplotlib/numpy が未導入のためグラフ生成をスキップしました。"
fi
