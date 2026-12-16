## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 6,115.4 | 16.35 | 16.10 | 25.08 | 30.27 | 183,385 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,160.9 | 13.96 | 13.41 | 22.81 | 27.76 | 214,745 / 0 |
| php-rust × glibc (distroless/cc) | 5,188.0 | 19.27 | 19.17 | 23.26 | 26.58 | 155,561 / 0 |
| php-rust × musl (distroless/static) | 5,095.0 | 19.63 | 19.60 | 23.33 | 26.03 | 152,765 / 0 |
| buzzs × glibc (distroless/cc) | 7,386.8 | 13.54 | 13.42 | 16.82 | 19.06 | 221,532 / 0 |
| buzzs × musl (distroless/static) | 7,049.1 | 14.19 | 14.09 | 17.31 | 19.39 | 211,391 / 0 |
| buzzs Worker × glibc (distroless/cc) | 12,573.9 | 7.95 | 7.69 | 11.01 | 13.77 | 377,159 / 0 |
| buzzs Worker × musl (distroless/static) | 12,651.0 | 7.90 | 7.62 | 11.02 | 13.45 | 379,472 / 0 |
| Raddy + buzzs インプロセス × glibc | 7,583.2 | 13.19 | 13.26 | 16.15 | 19.12 | 227,418 / 0 |
| Raddy + buzzs インプロセス × musl | 7,085.1 | 14.11 | 14.60 | 16.92 | 20.55 | 212,468 / 0 |
| Raddy + buzzs Worker × glibc | **14,022.8** | 7.13 | 7.05 | 9.07 | 11.26 | 420,623 / 0 |
| Raddy + buzzs Worker × musl | 13,777.4 | 7.26 | 7.14 | 9.10 | 10.93 | 413,269 / 0 |
| Raddy + php-rust インプロセス × glibc | 5,765.1 | 17.35 | 17.41 | 18.08 | 19.37 | 172,864 / 0 |
| Raddy + php-rust インプロセス × musl | 5,685.0 | 17.59 | 17.64 | 18.30 | 19.70 | 170,466 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,819.7 | 54.99 | 54.12 | 60.98 | 70.89 | 54,499 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 5,940.2 | 16.83 | 16.51 | 26.80 | 32.45 | 178,128 / 0 |
| php-rust × glibc (distroless/cc) | 1,439.6 | 69.52 | 68.37 | 80.90 | 90.54 | 43,094 / 0 |
| php-rust × musl (distroless/static) | 1,466.5 | 68.24 | 67.37 | 75.14 | 86.98 | 43,904 / 0 |
| buzzs × glibc (distroless/cc) | 1,848.3 | 54.14 | 53.18 | 61.22 | 73.32 | 55,359 / 0 |
| buzzs × musl (distroless/static) | 1,834.2 | 54.56 | 53.90 | 59.62 | 70.75 | 54,934 / 0 |
| buzzs Worker × glibc (distroless/cc) | 15,585.1 | 6.41 | 6.31 | 8.13 | 9.98 | 467,515 / 0 |
| buzzs Worker × musl (distroless/static) | 15,525.5 | 6.44 | 6.34 | 7.53 | 9.46 | 465,724 / 0 |
| Raddy + buzzs インプロセス × glibc | 1,890.6 | 52.93 | 52.20 | 57.18 | 69.54 | 56,627 / 0 |
| Raddy + buzzs インプロセス × musl | 1,877.2 | 53.30 | 52.56 | 59.25 | 68.48 | 56,225 / 0 |
| Raddy + buzzs Worker × glibc | **16,521.8** | 6.05 | 5.95 | 7.08 | 9.18 | 495,605 / 0 |
| Raddy + buzzs Worker × musl | 16,247.3 | 6.15 | 6.05 | 7.12 | 9.30 | 487,371 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,672.8 | 59.82 | 59.04 | 63.76 | 77.53 | 50,089 / 0 |
| Raddy + php-rust インプロセス × musl | 1,656.8 | 60.40 | 59.38 | 69.11 | 78.12 | 49,612 / 0 |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 7,227.0 | 13.84 | 13.50 | 20.57 | 26.16 | 108,330 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 8,933.5 | 11.19 | 10.87 | 17.51 | 22.78 | 133,933 / 0 |
| php-rust × glibc (distroless/cc) | 9,223.6 | 10.84 | 10.74 | 17.18 | 21.37 | 138,291 / 0 |
| php-rust × musl (distroless/static) | 9,023.7 | 11.08 | 11.01 | 17.35 | 21.50 | 135,294 / 0 |
| buzzs × glibc (distroless/cc) | 9,923.4 | 10.08 | 9.87 | 13.95 | 16.54 | 148,777 / 0 |
| buzzs × musl (distroless/static) | 9,560.6 | 10.46 | 10.27 | 14.31 | 16.61 | 143,345 / 0 |
| buzzs Worker × glibc (distroless/cc) | 27,754.6 | 3.60 | 3.49 | 5.76 | 7.30 | 416,306 / 0 |
| buzzs Worker × musl (distroless/static) | 27,214.0 | 3.67 | 3.57 | 5.90 | 7.44 | 408,196 / 0 |
| Raddy + buzzs インプロセス × glibc | 10,728.9 | 9.32 | 9.25 | 12.77 | 15.11 | 160,866 / 0 |
| Raddy + buzzs インプロセス × musl | 10,094.4 | 9.91 | 9.77 | 13.82 | 16.31 | 151,349 / 0 |
| Raddy + buzzs Worker × glibc | **29,168.3** | 3.43 | 3.34 | 5.31 | 6.67 | 437,499 / 0 |
| Raddy + buzzs Worker × musl | 28,460.9 | 3.51 | 3.41 | 5.52 | 6.87 | 426,886 / 0 |
| Raddy + php-rust インプロセス × glibc | 13,353.1 | 7.49 | 7.46 | 10.22 | 13.41 | 200,223 / 0 |
| Raddy + php-rust インプロセス × musl | 12,980.0 | 7.70 | 7.62 | 10.89 | 13.14 | 194,641 / 0 |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 3,000.8 | 33.34 | 33.05 | 42.72 | 48.81 | 44,924 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | **3,252.2** | 30.77 | 30.48 | 40.22 | 45.00 | 48,692 / 0 |
| php-rust × glibc (distroless/cc) | 1,323.1 | 75.73 | 75.27 | 80.29 | 91.35 | 19,751 / 0 |
| php-rust × musl (distroless/static) | 1,263.5 | 79.32 | 78.72 | 84.17 | 98.19 | 18,857 / 0 |
| buzzs × glibc (distroless/cc) | 2,573.1 | 38.89 | 38.53 | 43.89 | 46.78 | 38,507 / 0 |
| buzzs × musl (distroless/static) | 2,437.0 | 41.07 | 40.75 | 45.87 | 47.95 | 36,466 / 0 |
| buzzs Worker × glibc (distroless/cc) | 2,742.3 | 36.50 | 36.12 | 40.25 | 44.66 | 41,043 / 0 |
| buzzs Worker × musl (distroless/static) | 2,661.0 | 37.61 | 37.39 | 40.62 | 43.27 | 39,826 / 0 |
| Raddy + buzzs インプロセス × glibc | 2,708.5 | 36.95 | 36.75 | 42.17 | 43.50 | 40,538 / 0 |
| Raddy + buzzs インプロセス × musl | 2,471.7 | 40.49 | 40.39 | 46.01 | 47.84 | 36,984 / 0 |
| Raddy + buzzs Worker × glibc | 3,121.5 | 32.05 | 31.75 | 34.20 | 36.34 | 46,731 / 0 |
| Raddy + buzzs Worker × musl | 2,843.5 | 35.19 | 34.87 | 37.97 | 39.96 | 42,561 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,463.6 | 68.46 | 68.39 | 70.97 | 72.30 | 21,859 / 0 |
| Raddy + php-rust インプロセス × musl | 1,365.3 | 73.39 | 73.06 | 76.19 | 82.58 | 20,384 / 0 |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,042.6 | 96.17 | 94.55 | 111.54 | 133.61 | 15,543 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 3,416.9 | 29.28 | 27.88 | 39.66 | 44.78 | 51,175 / 0 |
| php-rust × glibc (distroless/cc) | 856.2 | 117.23 | 114.90 | 139.89 | 177.28 | 12,747 / 0 |
| php-rust × musl (distroless/static) | 887.2 | 113.08 | 111.68 | 126.47 | 146.97 | 13,212 / 0 |
| buzzs × glibc (distroless/cc) | 1,026.2 | 97.73 | 96.16 | 113.53 | 133.40 | 15,298 / 0 |
| buzzs × musl (distroless/static) | 1,048.8 | 95.50 | 94.87 | 105.99 | 120.13 | 15,638 / 0 |
| buzzs Worker × glibc (distroless/cc) | 3,725.4 | 26.86 | 24.84 | 37.50 | 47.79 | 0 / 55,796 |
| buzzs Worker × musl (distroless/static) | 3,687.5 | 27.12 | 25.32 | 37.51 | 40.94 | 0 / 55,224 |
| Raddy + buzzs インプロセス × glibc | 1,074.3 | 93.35 | 92.01 | 109.44 | 138.37 | 16,019 / 0 |
| Raddy + buzzs インプロセス × musl | 1,084.1 | 92.48 | 91.30 | 106.20 | 125.90 | 16,166 / 0 |
| Raddy + buzzs Worker × glibc | 3,724.7 | 26.86 | 24.98 | 37.26 | 42.48 | 55,787 / 0 |
| Raddy + buzzs Worker × musl | **3,791.7** | 26.37 | 24.19 | 37.39 | 45.65 | 56,791 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,005.9 | 99.69 | 98.02 | 115.34 | 135.21 | 14,993 / 0 |
| Raddy + php-rust インプロセス × musl | 985.3 | 101.80 | 100.42 | 118.45 | 132.08 | 14,683 / 0 |

## 6. 高並列スパイク負荷 (`/index.php`, c=300)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 5,908.9 | 50.80 | 50.42 | 71.17 | 82.51 | 88,376 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,276.9 | 41.23 | 40.88 | 58.93 | 67.38 | 108,914 / 0 |
| php-rust × glibc (distroless/cc) | 4,967.7 | 60.45 | 60.19 | 66.30 | 72.94 | 74,255 / 0 |
| php-rust × musl (distroless/static) | 4,762.4 | 63.06 | 63.08 | 69.67 | 80.86 | 71,170 / 0 |
| buzzs × glibc (distroless/cc) | 7,189.2 | 41.75 | 41.72 | 46.00 | 48.96 | 107,587 / 0 |
| buzzs × musl (distroless/static) | 6,973.0 | 43.04 | 42.86 | 47.41 | 50.13 | 104,351 / 0 |
| buzzs Worker × glibc (distroless/cc) | 12,614.5 | 23.78 | 23.66 | 26.97 | 29.65 | 0 / 189,000 |
| buzzs Worker × musl (distroless/static) | 12,480.3 | 24.03 | 23.95 | 27.21 | 29.85 | 0 / 187,006 |
| Raddy + buzzs インプロセス × glibc | 7,531.9 | 39.85 | 39.44 | 45.78 | 47.89 | 112,736 / 0 |
| Raddy + buzzs インプロセス × musl | 7,079.4 | 42.39 | 42.06 | 47.92 | 50.41 | 105,951 / 0 |
| Raddy + buzzs Worker × glibc | **14,058.6** | 21.33 | 21.16 | 23.63 | 25.70 | 210,691 / 0 |
| Raddy + buzzs Worker × musl | 13,861.7 | 21.64 | 21.61 | 23.57 | 25.46 | 207,719 / 0 |
| Raddy + php-rust インプロセス × glibc | 5,745.9 | 52.26 | 52.38 | 54.56 | 56.52 | 85,927 / 0 |
| Raddy + php-rust インプロセス × musl | 5,611.9 | 53.51 | 53.50 | 55.91 | 57.81 | 83,916 / 0 |

## 7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 8,806.3 | 11.35 | 10.81 | 27.72 | 33.67 | 132,025 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 10,960.6 | 9.12 | 7.38 | 25.64 | 30.53 | 164,340 / 0 |
| php-rust × glibc (distroless/cc) | 19,261.6 | 5.19 | 5.06 | 7.93 | 10.59 | 288,881 / 0 |
| php-rust × musl (distroless/static) | 19,286.1 | 5.18 | 5.14 | 7.67 | 9.07 | 289,248 / 0 |
| buzzs × glibc (distroless/cc) | 63,711.9 | 1.57 | 1.42 | 3.80 | 4.10 | 955,862 / 0 |
| buzzs × musl (distroless/static) | 60,872.2 | 1.64 | 1.59 | 2.24 | 4.14 | 913,198 / 0 |
| buzzs Worker × glibc (distroless/cc) | 64,859.7 | 1.54 | 1.50 | 1.91 | 3.88 | 973,030 / 0 |
| buzzs Worker × musl (distroless/static) | 62,259.8 | 1.60 | 1.58 | 1.79 | 3.75 | 934,002 / 0 |
| Raddy + buzzs インプロセス × glibc | 60,840.0 | 1.64 | 1.63 | 2.40 | 3.97 | 912,685 / 0 |
| Raddy + buzzs インプロセス × musl | 63,214.0 | 1.58 | 1.57 | 2.29 | 3.78 | 948,289 / 0 |
| Raddy + buzzs Worker × glibc | 62,558.4 | 1.60 | 1.58 | 2.35 | 3.99 | 938,468 / 0 |
| Raddy + buzzs Worker × musl | 62,870.7 | 1.59 | 1.59 | 2.30 | 3.74 | 943,135 / 0 |
| Raddy + php-rust インプロセス × glibc | **68,015.4** | 1.47 | 0.86 | 3.89 | 4.36 | 1,020,284 / 0 |
| Raddy + php-rust インプロセス × musl | 64,180.9 | 1.56 | 1.54 | 2.26 | 3.81 | 962,838 / 0 |

## 8. リソース効率・起動速度比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 5,459 ms | 23.4 MiB | 64.8 MiB | 249.25 s | 11.0 ms |
| FrankenPHP 公式 Worker (Go + C / glibc) | 202.1 MiB | 974 ms | 26.1 MiB | 57.2 MiB | 249.98 s | 10.8 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 1,381 ms | 69.2 MiB | 251.4 MiB | 244.96 s | 32.4 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 881 ms | 65.1 MiB | 238.3 MiB | 246.30 s | 138.1 ms |
| buzzs × glibc (distroless/cc) | 35.1 MiB | 1,238 ms | 80.1 MiB | 116.5 MiB | 245.45 s | 78.2 ms |
| buzzs × musl (distroless/static) | 27.4 MiB | 905 ms | 77.5 MiB | 113.8 MiB | 246.84 s | 67.2 ms |
| buzzs Worker × glibc (distroless/cc) | 35.1 MiB | 857 ms | 88.1 MiB | 111.2 MiB | 263.67 s | 165.5 ms |
| buzzs Worker × musl (distroless/static) | 27.4 MiB | 825 ms | 87.8 MiB | 109.6 MiB | 263.60 s | 189.4 ms |
| Raddy + buzzs インプロセス × glibc | 32.8 MiB | 845 ms | 78.4 MiB | 116.0 MiB | 246.32 s | 159.2 ms |
| Raddy + buzzs インプロセス × musl | 24.9 MiB | 836 ms | 78.4 MiB | 117.4 MiB | 247.29 s | 55.2 ms |
| Raddy + buzzs Worker × glibc | 32.8 MiB | 896 ms | 86.8 MiB | 114.4 MiB | 262.97 s | 138.6 ms |
| Raddy + buzzs Worker × musl | 24.9 MiB | 827 ms | 86.3 MiB | 112.0 MiB | 263.48 s | 70.3 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 848 ms | 68.6 MiB | 259.6 MiB | 249.65 s | 102.1 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 845 ms | 67.7 MiB | 243.2 MiB | 249.97 s | 158.3 ms |

