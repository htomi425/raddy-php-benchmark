## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **6,191.5** | 16.15 | 15.90 | 24.70 | 30.06 | 185,659 / 0 |
| php-rust × glibc (distroless/cc) | 2,657.6 | 37.65 | 37.55 | 48.74 | 54.81 | 79,634 / 0 |
| php-rust × musl (distroless/static) | 2,630.7 | 38.02 | 37.96 | 49.01 | 54.54 | 78,829 / 0 |
| buzzs × glibc (distroless/cc) | 3,046.1 | 32.84 | 30.79 | 64.63 | 74.55 | 91,289 / 0 |
| buzzs × musl (distroless/static) | 3,030.5 | 33.01 | 30.80 | 66.10 | 75.12 | 90,825 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **1,726.5** | 57.96 | 57.16 | 62.97 | 73.89 | 51,703 / 0 |
| php-rust × glibc (distroless/cc) | 1,217.0 | 82.26 | 81.41 | 88.37 | 100.53 | 36,414 / 0 |
| php-rust × musl (distroless/static) | 1,201.5 | 83.31 | 81.71 | 98.77 | 107.60 | 35,951 / 0 |
| buzzs × glibc (distroless/cc) | 1,471.1 | 68.03 | 63.47 | 103.82 | 108.46 | 44,040 / 0 |
| buzzs × musl (distroless/static) | 1,451.7 | 68.94 | 64.59 | 104.43 | 109.10 | 43,459 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 23.7 MiB | 48.4 MiB | 116.73 s | 5.7 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 70.1 MiB | 182.6 MiB | 121.11 s | 52.4 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 66.8 MiB | 175.8 MiB | 121.61 s | 19.6 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 81.1 MiB | 119.4 MiB | 123.68 s | 38.4 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 81.1 MiB | 120.5 MiB | 123.38 s | 38.5 ms |

