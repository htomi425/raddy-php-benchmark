## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **14,155.5** | 7.06 | 6.89 | 12.80 | 15.31 | 424,585 / 0 |
| php-rust × glibc (distroless/cc) | 5,318.3 | 18.80 | 18.50 | 25.67 | 30.19 | 159,463 / 0 |
| php-rust × musl (distroless/static) | 5,168.4 | 19.35 | 18.92 | 26.48 | 30.81 | 154,962 / 0 |
| buzzs × glibc (distroless/cc) | 8,634.2 | 11.58 | 11.06 | 17.68 | 22.66 | 106,454 / 152,496 |
| buzzs × musl (distroless/static) | 8,973.0 | 11.14 | 10.64 | 17.08 | 21.20 | 104,544 / 164,566 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,109.7 | 90.10 | 111.23 | 202.52 | 210.06 | 28,688 / 4,507 |
| php-rust × glibc (distroless/cc) | 1,000.8 | 99.90 | 133.57 | 156.42 | 208.02 | 28,625 / 1,301 |
| php-rust × musl (distroless/static) | 990.1 | 100.93 | 134.92 | 160.17 | 210.76 | 28,661 / 943 |
| buzzs × glibc (distroless/cc) | **6,167.7** | 16.21 | 14.40 | 34.35 | 49.38 | 24,702 / 160,239 |
| buzzs × musl (distroless/static) | 6,003.2 | 16.66 | 14.77 | 35.50 | 50.10 | 24,553 / 155,455 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 24.1 MiB | 49.5 MiB | 120.80 s | 4.9 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 70.7 MiB | 185.1 MiB | 124.57 s | 10.0 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 66.8 MiB | 178.8 MiB | 124.97 s | 19.8 ms |
| buzzs × glibc (distroless/cc) | 35.0 MiB | 81.1 MiB | 116.1 MiB | 128.78 s | 13.6 ms |
| buzzs × musl (distroless/static) | 27.3 MiB | 76.8 MiB | 113.2 MiB | 128.94 s | 18.5 ms |

