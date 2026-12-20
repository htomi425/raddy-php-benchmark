# raddy-php-benchmark

[日本語](README.md)

Benchmarks Raddy embedded with Rust PHP runtimes against standalone servers and FrankenPHP. By default, 14 configurations are started from 9 container images and measured across 7 scenarios.

## Comparison Targets

| Stack | Tags | Count |
| --- | --- | ---: |
| FrankenPHP (official PHP) | `frankenphp-glibc`, `frankenphp-worker-glibc` | 2 |
| php-rust (standalone) | `php-rust-{glibc,musl}` | 2 |
| FerricPHP (standalone) | `buzzs-{glibc,musl}`, `buzzs-worker-{glibc,musl}` | 4 |
| Raddy + FerricPHP | `raddy-buzzs-{glibc,musl}`, `raddy-buzzs-worker-{glibc,musl}` | 4 |
| Raddy + php-rust | `raddy-php-rust-{glibc,musl}` | 2 |

`{glibc,musl}` represents two tags each. Worker mode is toggled via startup configuration on the same image. See the [benchmark script](run_bench_and_report.sh) for exact constraints and scenarios.

## Viewing Benchmark Results

1. After [image builds](.github/workflows/build-and-push.yml) succeed, the [benchmark workflow](.github/workflows/benchmark.yml) runs automatically. Manual dispatches can filter tags and scenarios.
2. Open a run in the [Actions run list](https://github.com/htomi425/raddy-php-benchmark/actions/workflows/benchmark.yml) to view the report in the job Summary. The `benchmark-results` artifact contains the report, charts, raw `oha` JSON, and cgroup/MySQL metrics.
3. To compare images across runs, check `platform` and `image_id` in the artifact’s `images.tsv`. App and MySQL rows identify the images of the actual containers. The oha row identifies the local image referenced by Compose at the end of the run. Missing metadata produces a warning and the row is omitted. Local builds may have no `repo_digests`.

Example using the GitHub CLI (where `$RUN_ID` is the number after `/runs/` in the Actions URL):

```bash
gh run download "$RUN_ID" --name benchmark-results --dir "bench-$RUN_ID"
```

Benchmark jobs do not push directly to any branch. The `results/` directory in this repository holds a past snapshot. To update it, verify the run number and target settings, then submit the downloaded `report.md` and `benchmark_charts.png` via a pull request.

### Which HTTP 200 results count toward comparisons?

HTTP 200/s is the number of HTTP 200 responses divided by elapsed seconds. Runs with no successful responses, non-200 statuses, errors or deadline cancellations are excluded from ranking, baseline ratios and the HTTP 200/s and p99 charts. A table has no ratios when its baseline is excluded.

For fixed-size responses, even a run with all HTTP 200 statuses must have an oha `summary.totalData` equal to the response count multiplied by the expected body size. The table flags missing or mismatched byte totals and excludes these rows from comparisons. The expected sizes are 99 bytes for CPU and spike, 93 for POST, 68,581 for large and 15,947 for static. Review the [expected sizes](oha_metrics.py) whenever you change the response or POST input.

This aggregate check cannot detect an incorrect body of the same length or discrepancies that cancel each other out. DB read and mixed read/write responses vary in length, so this check skips them.
