## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **4,715.3** | 21.21 | 20.87 | 29.44 | 34.16 | 141,371 / 0 |
| php-rust × glibc (debian-slim) | 4,578.7 | 21.84 | 21.55 | 29.72 | 34.74 | 137,276 / 0 |
| php-rust × musl (busybox-static) | 4,633.5 | 21.59 | 21.28 | 29.54 | 34.56 | 138,920 / 0 |
| buzzs × glibc (debian-slim) | 4,646.7 | 21.52 | 21.28 | 29.16 | 33.87 | 139,327 / 0 |
| buzzs × musl (busybox-static) | 4,286.5 | 23.33 | 23.19 | 31.14 | 35.47 | 128,509 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 819.0 | 122.12 | 60.77 | 250.39 | 265.32 | 24,474 / 0 |
| php-rust × glibc (debian-slim) | **870.8** | 114.89 | 59.44 | 222.60 | 240.14 | 26,028 / 0 |
| php-rust × musl (busybox-static) | 793.0 | 126.13 | 53.90 | 283.88 | 299.65 | 23,691 / 0 |
| buzzs × glibc (debian-slim) | 804.9 | 124.18 | 58.20 | 250.68 | 262.45 | 24,052 / 0 |
| buzzs × musl (busybox-static) | 788.8 | 126.87 | 57.62 | 267.34 | 278.27 | 23,567 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 27.2 MiB | 189.1 MiB | 125.83 s | 11.4 ms |
| php-rust × glibc (debian-slim) | 78.8 MiB | 67.4 MiB | 185.9 MiB | 126.29 s | 15.3 ms |
| php-rust × musl (busybox-static) | 31.9 MiB | 66.7 MiB | 193.3 MiB | 125.95 s | 11.3 ms |
| buzzs × glibc (debian-slim) | 53.7 MiB | 79.1 MiB | 209.1 MiB | 125.71 s | 4.7 ms |
| buzzs × musl (busybox-static) | 27.1 MiB | 77.4 MiB | 205.1 MiB | 126.03 s | 20.3 ms |

