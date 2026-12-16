## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 6,286.4 | 15.91 | 15.66 | 24.28 | 29.70 | 188,506 / 0 |
| php-rust × glibc (distroless/cc) | 4,864.6 | 20.55 | 20.28 | 25.74 | 26.83 | 145,854 / 0 |
| php-rust × musl (distroless/static) | 4,769.4 | 20.96 | 20.95 | 24.69 | 27.43 | 142,999 / 0 |
| buzzs × glibc (distroless/cc) | **7,131.1** | 14.02 | 13.94 | 17.17 | 19.23 | 213,853 / 0 |
| buzzs × musl (distroless/static) | 6,730.0 | 14.86 | 14.80 | 17.95 | 20.04 | 201,818 / 0 |
| Raddy + buzzs インプロセス × glibc | 6,563.9 | 15.23 | 14.98 | 23.80 | 28.14 | 196,835 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,734.3 | 57.70 | 56.60 | 65.84 | 74.43 | 51,937 / 0 |
| php-rust × glibc (distroless/cc) | 1,402.7 | 71.35 | 70.08 | 83.00 | 89.98 | 41,987 / 0 |
| php-rust × musl (distroless/static) | 1,380.9 | 72.48 | 71.19 | 86.27 | 91.96 | 41,333 / 0 |
| buzzs × glibc (distroless/cc) | 1,759.3 | 56.88 | 56.13 | 62.30 | 73.63 | 52,684 / 0 |
| buzzs × musl (distroless/static) | 1,778.7 | 56.26 | 55.60 | 60.18 | 72.03 | 53,267 / 0 |
| Raddy + buzzs インプロセス × glibc | **1,939.8** | 51.58 | 51.00 | 57.12 | 62.70 | 58,101 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 23.8 MiB | 48.1 MiB | 116.37 s | 0.4 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 68.9 MiB | 175.6 MiB | 112.03 s | 37.1 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 65.2 MiB | 169.6 MiB | 112.21 s | 26.8 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 80.0 MiB | 109.7 MiB | 113.20 s | 48.6 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 76.2 MiB | 106.8 MiB | 113.47 s | 23.4 ms |
| Raddy + buzzs インプロセス × glibc | 31.6 MiB | 31.6 MiB | 53.1 MiB | 118.34 s | 22.2 ms |

