## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 13,731.6 | 7.28 | 6.99 | 13.20 | 15.64 | 411,880 / 0 |
| php-rust × glibc (distroless/cc) | 11,130.5 | 8.98 | 8.86 | 11.53 | 14.83 | 333,841 / 0 |
| php-rust × musl (distroless/static) | 10,592.1 | 9.44 | 9.33 | 12.23 | 15.33 | 317,699 / 0 |
| buzzs × glibc (distroless/cc) | **17,329.6** | 5.77 | 5.87 | 8.32 | 9.97 | 519,826 / 0 |
| buzzs × musl (distroless/static) | 17,249.5 | 5.80 | 5.91 | 8.23 | 9.86 | 517,441 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 3,027.7 | 33.04 | 32.50 | 36.09 | 44.89 | 90,739 / 0 |
| php-rust × glibc (distroless/cc) | 2,447.4 | 40.88 | 40.42 | 43.88 | 54.59 | 73,330 / 0 |
| php-rust × musl (distroless/static) | 2,387.0 | 41.91 | 41.45 | 44.78 | 55.77 | 71,519 / 0 |
| buzzs × glibc (distroless/cc) | **3,120.7** | 32.05 | 31.72 | 34.43 | 42.84 | 93,529 / 0 |
| buzzs × musl (distroless/static) | 3,118.6 | 32.07 | 31.67 | 34.56 | 43.76 | 93,465 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 23.9 MiB | 53.4 MiB | 98.64 s | 0.0 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 68.8 MiB | 179.5 MiB | 112.44 s | 29.2 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 65.5 MiB | 173.6 MiB | 112.47 s | 39.1 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 79.7 MiB | 106.8 MiB | 111.71 s | 6.0 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 79.2 MiB | 107.4 MiB | 111.14 s | 8.4 ms |

