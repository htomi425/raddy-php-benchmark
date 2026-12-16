## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 12,204.2 | 8.19 | 8.07 | 14.77 | 17.54 | 366,055 / 0 |
| php-rust × glibc (distroless/cc) | 9,444.5 | 10.59 | 10.45 | 14.11 | 16.91 | 283,257 / 0 |
| php-rust × musl (distroless/static) | 8,960.6 | 11.16 | 11.03 | 14.77 | 17.56 | 268,737 / 0 |
| buzzs × glibc (distroless/cc) | 14,528.4 | 6.88 | 6.86 | 9.75 | 11.53 | 435,794 / 0 |
| buzzs × musl (distroless/static) | 13,944.1 | 7.17 | 7.14 | 10.07 | 12.04 | 418,256 / 0 |
| Raddy + buzzs インプロセス × glibc | **16,027.8** | 6.24 | 6.08 | 9.72 | 13.92 | 480,780 / 0 |
| Raddy + buzzs インプロセス × musl | 15,154.2 | 6.60 | 6.50 | 10.33 | 14.77 | 454,566 / 0 |
| Raddy + php-rust インプロセス × glibc | 11,826.6 | 8.45 | 8.00 | 13.60 | 20.10 | 354,727 / 0 |
| Raddy + php-rust インプロセス × musl | 11,212.1 | 8.92 | 8.43 | 14.51 | 20.85 | 336,290 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 3,090.4 | 32.37 | 31.85 | 35.58 | 44.49 | 92,620 / 0 |
| php-rust × glibc (distroless/cc) | 2,427.6 | 41.21 | 40.87 | 44.91 | 55.02 | 72,740 / 0 |
| php-rust × musl (distroless/static) | 2,476.6 | 40.40 | 39.79 | 45.69 | 54.09 | 74,209 / 0 |
| buzzs × glibc (distroless/cc) | 3,360.7 | 29.76 | 29.37 | 32.36 | 39.01 | 100,732 / 0 |
| buzzs × musl (distroless/static) | 3,465.7 | 28.86 | 28.44 | 31.29 | 38.47 | 103,880 / 0 |
| Raddy + buzzs インプロセス × glibc | 3,853.0 | 25.96 | 25.65 | 28.87 | 32.44 | 115,503 / 0 |
| Raddy + buzzs インプロセス × musl | **3,913.7** | 25.56 | 25.25 | 28.07 | 31.34 | 117,321 / 0 |
| Raddy + php-rust インプロセス × glibc | 3,299.1 | 30.32 | 29.87 | 33.20 | 38.90 | 98,888 / 0 |
| Raddy + php-rust インプロセス × musl | 3,293.0 | 30.38 | 29.94 | 33.13 | 38.28 | 98,701 / 0 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 24.1 MiB | 50.5 MiB | 110.08 s | 0.0 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 69.0 MiB | 181.6 MiB | 112.15 s | 27.8 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 65.4 MiB | 161.8 MiB | 111.13 s | 50.8 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 82.1 MiB | 110.6 MiB | 111.69 s | 3.6 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 77.8 MiB | 108.4 MiB | 110.77 s | 8.3 ms |
| Raddy + buzzs インプロセス × glibc | 32.7 MiB | 137.1 MiB | 184.0 MiB | 116.10 s | 15.9 ms |
| Raddy + buzzs インプロセス × musl | 24.9 MiB | 136.6 MiB | 186.6 MiB | 117.13 s | 10.7 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 77.1 MiB | 352.6 MiB | 116.48 s | 78.6 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 76.3 MiB | 345.7 MiB | 116.52 s | 72.3 ms |

