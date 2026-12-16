## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **10,040.9** | 9.96 | 9.75 | 17.89 | 21.72 | 301,148 / 0 |
| php-rust × glibc (distroless/cc) | 3,859.6 | 25.92 | 25.57 | 34.14 | 38.45 | 115,695 / 0 |
| php-rust × musl (distroless/static) | 3,695.5 | 27.07 | 26.97 | 35.48 | 39.62 | 110,772 / 0 |
| buzzs × glibc (distroless/cc) | 6,636.2 | 15.07 | 14.52 | 22.79 | 28.39 | 81,727 / 117,272 |
| buzzs × musl (distroless/static) | 6,536.9 | 15.30 | 14.63 | 23.52 | 29.85 | 78,610 / 117,408 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,028.7 | 97.17 | 129.12 | 211.03 | 219.01 | 28,588 / 2,174 |
| php-rust × glibc (distroless/cc) | 902.9 | 110.83 | 66.05 | 170.93 | 174.80 | 26,990 / 0 |
| php-rust × musl (distroless/static) | 895.1 | 111.79 | 66.67 | 172.43 | 178.26 | 26,755 / 0 |
| buzzs × glibc (distroless/cc) | **4,554.0** | 21.96 | 19.89 | 45.78 | 61.16 | 22,351 / 114,178 |
| buzzs × musl (distroless/static) | 4,517.4 | 22.14 | 20.04 | 45.76 | 60.57 | 22,223 / 113,207 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 24.1 MiB | 50.9 MiB | 118.49 s | 1.7 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 70.5 MiB | 169.2 MiB | 124.69 s | 13.9 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 66.8 MiB | 175.3 MiB | 124.84 s | 16.9 ms |
| buzzs × glibc (distroless/cc) | 35.0 MiB | 81.4 MiB | 114.8 MiB | 129.27 s | 58.7 ms |
| buzzs × musl (distroless/static) | 27.1 MiB | 79.3 MiB | 112.5 MiB | 129.23 s | 58.7 ms |

