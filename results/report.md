## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 19,021.3 | 5.25 | 5.24 | 7.01 | 7.74 | 0 / 570,616 |
| php-rust × glibc (debian-slim) | 18,709.8 | 5.34 | 5.36 | 7.13 | 7.66 | 0 / 561,258 |
| php-rust × musl (busybox-static) | 18,964.0 | 5.27 | 5.28 | 7.01 | 7.59 | 0 / 568,890 |
| buzzs × glibc (debian-slim) | 19,045.2 | 5.25 | 5.24 | 7.01 | 7.81 | 0 / 571,313 |
| buzzs × musl (busybox-static) | 18,811.7 | 5.31 | 5.31 | 7.10 | 7.71 | 0 / 564,309 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 18,927.4 | 5.28 | 5.30 | 7.01 | 7.55 | 0 / 567,798 |
| php-rust × glibc (debian-slim) | 18,729.9 | 5.34 | 5.34 | 7.11 | 7.75 | 0 / 561,871 |
| php-rust × musl (busybox-static) | 18,936.8 | 5.28 | 5.26 | 7.08 | 8.00 | 0 / 568,080 |
| buzzs × glibc (debian-slim) | 18,941.5 | 5.28 | 5.29 | 7.02 | 7.59 | 0 / 568,217 |
| buzzs × musl (busybox-static) | 18,815.9 | 5.31 | 5.32 | 7.04 | 7.63 | 0 / 564,439 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 0.0 MiB | 8.1 MiB | 127.43 s | 48.3 ms |
| php-rust × glibc (debian-slim) | 54.6 MiB | 2.7 MiB | 7.4 MiB | 127.64 s | 38.8 ms |
| php-rust × musl (busybox-static) | 28.0 MiB | 66.3 MiB | 7.4 MiB | 127.03 s | 55.5 ms |
| buzzs × glibc (debian-slim) | 33.1 MiB | 80.8 MiB | 7.3 MiB | 127.43 s | 46.7 ms |
| buzzs × musl (busybox-static) | 27.1 MiB | 78.8 MiB | 7.4 MiB | 127.35 s | 42.1 ms |

