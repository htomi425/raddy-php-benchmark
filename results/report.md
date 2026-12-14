## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 3,906.4 | 25.61 | 25.43 | 34.01 | 38.79 | 117,105 / 0 |
| php-rust × glibc (debian-slim) | **3,943.2** | 25.37 | 25.22 | 33.49 | 37.63 | 118,205 / 0 |
| php-rust × musl (busybox-static) | 3,902.6 | 25.63 | 25.48 | 33.88 | 38.22 | 116,988 / 0 |
| buzzs × glibc (debian-slim) | 3,902.3 | 25.63 | 25.49 | 33.75 | 38.11 | 116,982 / 0 |
| buzzs × musl (busybox-static) | 3,932.3 | 25.44 | 25.29 | 33.74 | 38.28 | 117,881 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 917.1 | 109.14 | 63.61 | 175.98 | 183.64 | 27,414 / 0 |
| php-rust × glibc (debian-slim) | 935.2 | 106.99 | 66.58 | 163.22 | 171.34 | 27,959 / 0 |
| php-rust × musl (busybox-static) | 937.7 | 106.70 | 72.21 | 163.06 | 171.35 | 28,035 / 0 |
| buzzs × glibc (debian-slim) | 934.3 | 107.12 | 68.05 | 170.01 | 177.44 | 27,932 / 0 |
| buzzs × musl (busybox-static) | **944.8** | 105.92 | 73.41 | 162.06 | 168.93 | 28,248 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 26.6 MiB | 196.9 MiB | 126.44 s | 21.6 ms |
| php-rust × glibc (debian-slim) | 78.8 MiB | 67.6 MiB | 181.6 MiB | 126.53 s | 30.5 ms |
| php-rust × musl (busybox-static) | 31.9 MiB | 66.6 MiB | 227.0 MiB | 126.61 s | 39.4 ms |
| buzzs × glibc (debian-slim) | 53.7 MiB | 79.1 MiB | 201.0 MiB | 126.70 s | 32.5 ms |
| buzzs × musl (busybox-static) | 27.1 MiB | 78.7 MiB | 194.9 MiB | 126.56 s | 32.2 ms |

