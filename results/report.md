## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **6,286.1** | 15.91 | 15.67 | 24.34 | 29.86 | 188,499 / 0 |
| php-rust × glibc (distroless/cc) | 2,741.1 | 36.49 | 36.35 | 47.35 | 53.34 | 82,140 / 0 |
| php-rust × musl (distroless/static) | 2,690.8 | 37.18 | 37.08 | 48.13 | 53.63 | 80,633 / 0 |
| buzzs × glibc (distroless/cc) | 3,146.9 | 31.78 | 29.67 | 64.29 | 73.61 | 94,316 / 0 |
| buzzs × musl (distroless/static) | 3,085.9 | 32.41 | 30.31 | 64.99 | 74.38 | 92,486 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **1,750.3** | 57.16 | 56.21 | 63.79 | 73.78 | 52,416 / 0 |
| php-rust × glibc (distroless/cc) | 1,229.2 | 81.45 | 79.78 | 95.99 | 104.91 | 36,781 / 0 |
| php-rust × musl (distroless/static) | 1,192.7 | 83.94 | 82.07 | 100.01 | 108.97 | 35,687 / 0 |
| buzzs × glibc (distroless/cc) | 1,499.9 | 66.72 | 62.33 | 102.17 | 106.52 | 44,904 / 0 |
| buzzs × musl (distroless/static) | 1,490.0 | 67.16 | 63.02 | 102.99 | 106.60 | 44,605 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 24.1 MiB | 48.0 MiB | 116.87 s | 4.1 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 70.4 MiB | 175.6 MiB | 121.20 s | 45.7 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 66.6 MiB | 176.8 MiB | 120.77 s | 17.1 ms |
| buzzs × glibc (distroless/cc) | 35.0 MiB | 81.1 MiB | 120.2 MiB | 124.07 s | 51.4 ms |
| buzzs × musl (distroless/static) | 27.3 MiB | 79.1 MiB | 118.6 MiB | 123.89 s | 24.7 ms |

