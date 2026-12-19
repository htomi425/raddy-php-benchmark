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

Example using the GitHub CLI (where `$RUN_ID` is the number after `/runs/` in the Actions URL):

```bash
gh run download "$RUN_ID" --name benchmark-results --dir "bench-$RUN_ID"
```

Benchmark jobs do not push directly to any branch. The `results/` directory in this repository holds a past snapshot. To update it, verify the run number and target settings, then submit the downloaded `report.md` and `benchmark_charts.png` via a pull request.
