## 1. CPU & JSON 処理性能 (`/index.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 13,861.1 | 7.21 | 6.64 | 10.37 | 12.07 | 0 / 415,782 |
| php-rust × glibc (debian-slim) | 3,915.8 | 25.54 | 25.34 | 33.86 | 38.44 | 117,386 / 0 |
| php-rust × musl (busybox-static) | 3,756.9 | 26.62 | 26.43 | 35.17 | 39.83 | 112,617 / 0 |
| buzzs × glibc (debian-slim) | **6,050.7** | 16.53 | 15.37 | 28.75 | 37.09 | 79,777 / 101,656 |
| buzzs × musl (busybox-static) | 5,863.5 | 17.06 | 15.76 | 30.23 | 39.03 | 78,058 / 97,765 |

## 2. MySQL I/O 並行処理性能 (`/db.php`)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 13,995.7 | 7.14 | 6.64 | 9.94 | 11.70 | 0 / 419,815 |
| php-rust × glibc (debian-slim) | 941.8 | 106.24 | 70.40 | 163.39 | 169.47 | 28,156 / 0 |
| php-rust × musl (busybox-static) | 945.4 | 105.86 | 73.09 | 157.81 | 164.05 | 28,265 / 0 |
| buzzs × glibc (debian-slim) | **4,064.7** | 24.60 | 21.91 | 52.21 | 69.39 | 22,715 / 99,137 |
| buzzs × musl (busybox-static) | 3,935.0 | 25.42 | 22.61 | 55.14 | 75.59 | 21,495 / 96,467 |

## 3. リソース効率比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 0.0 MiB | 0.0 MiB | 89.06 s | 0.0 ms |
| php-rust × glibc (debian-slim) | 54.6 MiB | 70.5 MiB | 174.5 MiB | 126.64 s | 23.3 ms |
| php-rust × musl (busybox-static) | 28.0 MiB | 66.8 MiB | 173.8 MiB | 126.76 s | 34.4 ms |
| buzzs × glibc (debian-slim) | 35.0 MiB | 81.1 MiB | 116.7 MiB | 129.32 s | 37.6 ms |
| buzzs × musl (busybox-static) | 27.1 MiB | 78.8 MiB | 110.3 MiB | 129.38 s | 48.5 ms |

