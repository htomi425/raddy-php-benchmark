## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 13,808.5 | 7.24 | 6.95 | 13.14 | 15.47 | 414,189 / 0 |
| php-rust × glibc (distroless/cc) | 11,221.6 | 8.91 | 8.81 | 11.48 | 14.76 | 336,577 / 0 |
| php-rust × musl (distroless/static) | 10,672.7 | 9.37 | 9.25 | 11.94 | 15.20 | 320,110 / 0 |
| buzzs × glibc (distroless/cc) | 17,709.7 | 5.65 | 5.78 | 8.28 | 9.90 | 531,249 / 0 |
| buzzs × musl (distroless/static) | 16,984.0 | 5.89 | 5.97 | 8.36 | 10.07 | 509,477 / 0 |
| Raddy + buzzs インプロセス × glibc | **18,029.6** | 5.55 | 5.67 | 7.87 | 9.53 | 540,845 / 0 |
| Raddy + buzzs インプロセス × musl | 17,386.4 | 5.75 | 5.80 | 8.08 | 9.91 | 521,539 / 0 |
| Raddy + php-rust インプロセス × glibc | 12,697.9 | 7.87 | 7.86 | 9.82 | 12.34 | 380,870 / 0 |
| Raddy + php-rust インプロセス × musl | 12,011.8 | 8.32 | 8.38 | 10.08 | 12.73 | 360,289 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 3,072.1 | 32.56 | 32.03 | 35.45 | 45.03 | 92,072 / 0 |
| php-rust × glibc (distroless/cc) | 2,489.5 | 40.18 | 39.68 | 42.85 | 53.32 | 74,596 / 0 |
| php-rust × musl (distroless/static) | 2,435.0 | 41.08 | 40.60 | 43.88 | 54.71 | 72,961 / 0 |
| buzzs × glibc (distroless/cc) | 3,120.4 | 32.06 | 31.65 | 34.86 | 43.32 | 93,521 / 0 |
| buzzs × musl (distroless/static) | 3,118.3 | 32.08 | 31.65 | 34.68 | 43.37 | 93,462 / 0 |
| Raddy + buzzs インプロセス × glibc | 3,120.7 | 32.05 | 31.68 | 34.83 | 43.21 | 93,529 / 0 |
| Raddy + buzzs インプロセス × musl | **3,142.6** | 31.83 | 31.48 | 34.37 | 43.29 | 94,187 / 0 |
| Raddy + php-rust インプロセス × glibc | 2,629.9 | 38.04 | 37.63 | 40.68 | 50.63 | 78,805 / 0 |
| Raddy + php-rust インプロセス × musl | 2,605.4 | 38.40 | 37.96 | 41.01 | 52.23 | 78,070 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 24.5 MiB | 50.3 MiB | 98.54 s | 0.0 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 68.9 MiB | 175.6 MiB | 112.31 s | 33.9 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 64.9 MiB | 163.8 MiB | 112.47 s | 17.2 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 79.9 MiB | 106.6 MiB | 111.45 s | 6.8 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 79.5 MiB | 107.5 MiB | 110.87 s | 11.7 ms |
| Raddy + buzzs インプロセス × glibc | 32.7 MiB | 76.5 MiB | 110.8 MiB | 111.74 s | 8.0 ms |
| Raddy + buzzs インプロセス × musl | 24.9 MiB | 76.6 MiB | 109.7 MiB | 111.28 s | 13.0 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 68.8 MiB | 173.1 MiB | 112.74 s | 39.5 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 67.7 MiB | 178.5 MiB | 113.07 s | 33.3 ms |

