## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 8,029.5 | 12.45 | 12.05 | 20.61 | 24.61 | 240,809 / 0 |
| php-rust × glibc (distroless/cc) | 6,992.5 | 14.30 | 14.24 | 17.87 | 20.32 | 209,698 / 0 |
| php-rust × musl (distroless/static) | 6,686.3 | 14.96 | 14.97 | 18.32 | 21.18 | 200,511 / 0 |
| buzzs × glibc (distroless/cc) | 9,684.9 | 10.32 | 10.27 | 13.19 | 15.05 | 290,476 / 0 |
| buzzs × musl (distroless/static) | 9,230.6 | 10.83 | 10.58 | 14.75 | 17.14 | 276,846 / 0 |
| Raddy + buzzs インプロセス × glibc | **11,069.9** | 9.03 | 8.59 | 14.07 | 19.82 | 332,029 / 0 |
| Raddy + buzzs インプロセス × musl | 10,681.2 | 9.36 | 8.86 | 14.58 | 20.10 | 320,354 / 0 |
| Raddy + php-rust インプロセス × glibc | 8,023.0 | 12.46 | 11.97 | 20.89 | 25.69 | 240,616 / 0 |
| Raddy + php-rust インプロセス × musl | 7,576.6 | 13.20 | 12.49 | 22.17 | 26.57 | 227,221 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 2,346.3 | 42.63 | 41.96 | 46.49 | 55.99 | 70,300 / 0 |
| php-rust × glibc (distroless/cc) | 1,888.1 | 53.00 | 52.32 | 57.33 | 68.28 | 56,551 / 0 |
| php-rust × musl (distroless/static) | 1,896.7 | 52.76 | 51.95 | 58.37 | 69.70 | 56,808 / 0 |
| buzzs × glibc (distroless/cc) | 2,437.0 | 41.05 | 40.60 | 43.85 | 52.56 | 73,018 / 0 |
| buzzs × musl (distroless/static) | 2,441.9 | 40.97 | 40.46 | 43.95 | 52.78 | 73,166 / 0 |
| Raddy + buzzs インプロセス × glibc | **2,717.2** | 36.82 | 36.37 | 40.66 | 44.88 | 81,427 / 0 |
| Raddy + buzzs インプロセス × musl | 2,704.7 | 36.98 | 36.49 | 41.27 | 45.64 | 81,053 / 0 |
| Raddy + php-rust インプロセス × glibc | 2,241.7 | 44.63 | 44.01 | 49.68 | 55.45 | 67,159 / 0 |
| Raddy + php-rust インプロセス × musl | 2,230.9 | 44.84 | 44.22 | 49.92 | 55.38 | 66,835 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 23.8 MiB | 52.9 MiB | 115.08 s | 0.0 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 69.0 MiB | 183.1 MiB | 112.56 s | 39.4 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 65.0 MiB | 169.6 MiB | 112.15 s | 33.6 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 80.0 MiB | 110.4 MiB | 112.68 s | 17.2 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 79.4 MiB | 109.5 MiB | 110.50 s | 5.3 ms |
| Raddy + buzzs インプロセス × glibc | 32.7 MiB | 138.4 MiB | 185.9 MiB | 117.55 s | 28.4 ms |
| Raddy + buzzs インプロセス × musl | 24.9 MiB | 136.6 MiB | 183.2 MiB | 116.99 s | 5.1 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 72.8 MiB | 348.4 MiB | 118.56 s | 78.4 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 76.0 MiB | 365.6 MiB | 118.62 s | 49.9 ms |

