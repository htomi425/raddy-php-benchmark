# raddy-php-benchmark

[日本語](README.md)

Benchmarks Raddy embedded with Rust PHP runtimes against standalone servers and FrankenPHP. By default, 14 configurations are started from 9 container images and measured across 7 scenarios.

## Comparison Targets

| Stack | Tags | Count |
| --- | --- | ---: |
| FrankenPHP (official PHP) | `frankenphp-glibc`, `frankenphp-worker-glibc` | 2 |
| php-rust (standalone) | `php-rust-{glibc,musl}` | 2 |
| FerricPHP (standalone) | `ferric-{glibc,musl}`, `ferric-worker-{glibc,musl}` | 4 |
| Raddy + FerricPHP | `raddy-ferric-{glibc,musl}`, `raddy-ferric-worker-{glibc,musl}` | 4 |
| Raddy + php-rust | `raddy-php-rust-{glibc,musl}` | 2 |

`{glibc,musl}` represents two tags each. Worker mode is toggled via startup configuration on the same image. See the [benchmark script](run_bench_and_report.sh) for exact constraints and scenarios.

### Published Container Images

Prebuilt images are published to the following registries:

- GHCR: `ghcr.io/htomi425/raddy-php:<tag>` ([GitHub Container Registry](https://github.com/htomi425/raddy-php-benchmark/pkgs/container/raddy-php))
- Docker Hub: `htomi425/raddy-php:<tag>` ([Docker Hub](https://hub.docker.com/r/htomi425/raddy-php))

## Viewing Benchmark Results

The latest full-suite results are kept as a single set in **`results/`** and can be viewed directly without signing in. Raw data and previous runs are available in GitHub Actions **Artifacts**.

- [results/report.md](results/report.md) — Latest full-suite benchmark report
- [results/benchmark_charts.png](results/benchmark_charts.png) — Comparison charts
- [results/images.tsv](results/images.tsv) — Runtime image identifiers (`platform`, `image_id`, `repo_digests`)
- [results/host_info.json](results/host_info.json) — Host environment and Raddy Worker settings

### Automated Updates & Raw Data (Artifacts)

1. After [image builds](.github/workflows/build-and-push.yml) succeed, the [benchmark workflow](.github/workflows/benchmark.yml) runs automatically. Manual dispatches can filter tags and scenarios.
2. When a full-suite run on `main` succeeds, the `publish-results` job updates the rolling branch (`chore/update-benchmark-results`) with the four files above and opens/updates a PR to `main`. Jobs never push directly to `main`.
3. For detailed raw data (`oha` JSON, cgroup stats, MySQL metrics) or past/filtered runs, open the run in the [Actions run list](https://github.com/htomi425/raddy-php-benchmark/actions/workflows/benchmark.yml) and check the job Summary or download the `benchmark-results` artifact.
4. To compare images across runs, check `platform` and `image_id` in `images.tsv`. App and MySQL rows identify the images of the actual containers. The oha row identifies the local image referenced by Compose at the end of the run. Missing metadata produces a warning and the row is omitted. Local builds may have no `repo_digests`.

Example using the GitHub CLI (where `$RUN_ID` is the number after `/runs/` in the Actions URL):

```bash
gh run download "$RUN_ID" --name benchmark-results --dir "bench-$RUN_ID"
```

### Which HTTP 200 results count toward comparisons?

HTTP 200/s is the number of HTTP 200 responses divided by elapsed seconds. Runs with no successful responses, non-200 statuses, errors or deadline cancellations are excluded from ranking, baseline ratios and the HTTP 200/s and p99 charts. A table has no ratios when its baseline is excluded.

For fixed-size responses, even a run with all HTTP 200 statuses must have an oha `summary.totalData` equal to the response count multiplied by the expected body size. The table flags missing or mismatched byte totals and excludes these rows from comparisons. The expected sizes are 99 bytes for CPU and spike, 93 for POST, 68,581 for large and 15,947 for static. Review the [expected sizes](oha_metrics.py) whenever you change the response or POST input.

This aggregate check cannot detect an incorrect body of the same length or discrepancies that cancel each other out. DB read and mixed read/write responses vary in length, so this check skips them.
