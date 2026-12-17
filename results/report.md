## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 8,176.7 | 12.23 | 11.86 | 20.37 | 24.00 | 245,228 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 9,763.4 | 10.24 | 10.05 | 18.84 | 22.51 | 292,833 / 0 |
| php-rust × glibc (distroless/cc) | 6,758.7 | 14.80 | 14.70 | 18.20 | 20.97 | 202,682 / 0 |
| php-rust × musl (distroless/static) | 6,388.3 | 15.65 | 15.54 | 19.40 | 22.01 | 191,570 / 0 |
| buzzs × glibc (distroless/cc) | 10,101.2 | 9.90 | 9.75 | 13.23 | 15.37 | 302,961 / 0 |
| buzzs × musl (distroless/static) | 9,623.4 | 10.39 | 10.32 | 13.48 | 15.70 | 288,633 / 0 |
| buzzs Worker × glibc (distroless/cc) | 17,746.8 | 5.63 | 5.65 | 8.00 | 10.61 | 532,354 / 0 |
| buzzs Worker × musl (distroless/static) | 17,326.0 | 5.77 | 5.83 | 8.18 | 10.65 | 519,737 / 0 |
| Raddy + buzzs インプロセス × glibc | 10,284.3 | 9.72 | 9.90 | 12.45 | 14.98 | 308,451 / 0 |
| Raddy + buzzs インプロセス × musl | 9,601.3 | 10.41 | 10.58 | 13.17 | 15.93 | 287,964 / 0 |
| Raddy + buzzs Worker × glibc | **19,447.6** | 5.14 | 5.05 | 6.88 | 8.51 | 583,382 / 0 |
| Raddy + buzzs Worker × musl | 18,906.4 | 5.29 | 5.14 | 7.00 | 8.96 | 567,154 / 0 |
| Raddy + php-rust インプロセス × glibc | 7,474.5 | 13.38 | 13.39 | 13.89 | 14.84 | 224,157 / 0 |
| Raddy + php-rust インプロセス × musl | 7,331.1 | 13.64 | 13.66 | 14.12 | 14.68 | 219,853 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 2,373.1 | 42.16 | 41.55 | 45.73 | 56.00 | 71,101 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,943.9 | 12.59 | 12.18 | 21.09 | 25.88 | 238,241 / 0 |
| php-rust × glibc (distroless/cc) | 1,893.0 | 52.86 | 52.14 | 57.55 | 70.82 | 56,695 / 0 |
| php-rust × musl (distroless/static) | 1,750.1 | 57.18 | 56.54 | 63.20 | 74.86 | 52,410 / 0 |
| buzzs × glibc (distroless/cc) | 2,412.6 | 41.46 | 40.66 | 46.75 | 54.25 | 72,290 / 0 |
| buzzs × musl (distroless/static) | 2,477.2 | 40.39 | 39.82 | 44.12 | 52.88 | 74,226 / 0 |
| buzzs Worker × glibc (distroless/cc) | 20,621.1 | 4.85 | 4.79 | 5.55 | 6.86 | 618,609 / 0 |
| buzzs Worker × musl (distroless/static) | 20,633.5 | 4.84 | 4.78 | 5.73 | 7.05 | 618,963 / 0 |
| Raddy + buzzs インプロセス × glibc | 2,444.7 | 40.92 | 40.30 | 44.53 | 54.02 | 73,256 / 0 |
| Raddy + buzzs インプロセス × musl | 2,369.4 | 42.22 | 41.03 | 47.82 | 55.62 | 70,993 / 0 |
| Raddy + buzzs Worker × glibc | **21,403.7** | 4.67 | 4.53 | 5.64 | 8.05 | 642,071 / 0 |
| Raddy + buzzs Worker × musl | 20,542.3 | 4.87 | 4.69 | 6.39 | 8.66 | 616,248 / 0 |
| Raddy + php-rust インプロセス × glibc | 2,122.1 | 47.15 | 46.41 | 52.06 | 62.45 | 63,570 / 0 |
| Raddy + php-rust インプロセス × musl | 2,130.9 | 46.94 | 46.35 | 49.78 | 62.53 | 63,834 / 0 |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 9,587.6 | 10.43 | 10.21 | 16.12 | 21.02 | 143,738 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 12,195.3 | 8.20 | 7.95 | 12.90 | 17.61 | 182,870 / 0 |
| php-rust × glibc (distroless/cc) | 12,050.1 | 8.30 | 8.43 | 13.06 | 17.22 | 180,693 / 0 |
| php-rust × musl (distroless/static) | 11,339.6 | 8.82 | 8.66 | 14.14 | 17.42 | 170,034 / 0 |
| buzzs × glibc (distroless/cc) | 13,676.5 | 7.31 | 7.11 | 10.80 | 12.84 | 205,077 / 0 |
| buzzs × musl (distroless/static) | 13,117.8 | 7.62 | 7.36 | 11.11 | 13.39 | 196,702 / 0 |
| buzzs Worker × glibc (distroless/cc) | 37,053.1 | 2.70 | 2.63 | 4.27 | 5.41 | 555,812 / 0 |
| buzzs Worker × musl (distroless/static) | 36,386.0 | 2.75 | 2.65 | 4.63 | 5.99 | 545,771 / 0 |
| Raddy + buzzs インプロセス × glibc | 14,316.9 | 6.98 | 6.86 | 10.05 | 11.85 | 214,692 / 0 |
| Raddy + buzzs インプロセス × musl | 12,298.1 | 8.13 | 8.01 | 11.38 | 13.57 | 184,410 / 0 |
| Raddy + buzzs Worker × glibc | **38,319.9** | 2.61 | 2.49 | 4.44 | 5.57 | 574,837 / 0 |
| Raddy + buzzs Worker × musl | 35,191.9 | 2.84 | 2.71 | 4.79 | 6.60 | 527,890 / 0 |
| Raddy + php-rust インプロセス × glibc | 17,562.9 | 5.69 | 5.68 | 8.22 | 11.28 | 263,390 / 0 |
| Raddy + php-rust インプロセス × musl | 16,424.1 | 6.09 | 6.08 | 8.65 | 11.69 | 246,299 / 0 |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 4,003.2 | 24.99 | 24.81 | 33.21 | 37.51 | 59,961 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | **4,269.6** | 23.43 | 23.18 | 32.59 | 37.37 | 63,955 / 0 |
| php-rust × glibc (distroless/cc) | 1,678.6 | 59.67 | 59.33 | 64.16 | 68.87 | 25,085 / 0 |
| php-rust × musl (distroless/static) | 1,615.7 | 62.00 | 61.70 | 65.73 | 73.51 | 24,140 / 0 |
| buzzs × glibc (distroless/cc) | 3,573.3 | 28.00 | 27.80 | 32.12 | 34.89 | 53,510 / 0 |
| buzzs × musl (distroless/static) | 3,343.3 | 29.93 | 29.74 | 34.44 | 37.02 | 50,059 / 0 |
| buzzs Worker × glibc (distroless/cc) | 3,934.3 | 25.43 | 25.22 | 28.23 | 30.69 | 58,924 / 0 |
| buzzs Worker × musl (distroless/static) | 3,757.0 | 26.63 | 26.37 | 30.37 | 32.66 | 56,263 / 0 |
| Raddy + buzzs インプロセス × glibc | 3,590.4 | 27.87 | 27.79 | 32.81 | 34.23 | 53,764 / 0 |
| Raddy + buzzs インプロセス × musl | 3,184.0 | 31.43 | 31.30 | 36.30 | 37.99 | 47,667 / 0 |
| Raddy + buzzs Worker × glibc | 4,154.7 | 24.08 | 23.83 | 26.22 | 28.47 | 62,232 / 0 |
| Raddy + buzzs Worker × musl | 3,642.0 | 27.47 | 27.09 | 30.47 | 33.07 | 54,540 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,904.3 | 52.59 | 52.52 | 54.68 | 57.33 | 28,469 / 0 |
| Raddy + php-rust インプロセス × musl | 1,769.7 | 56.60 | 56.51 | 58.95 | 60.39 | 26,451 / 0 |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 923.0 | 107.46 | 84.13 | 241.79 | 366.41 | 13,748 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | **2,572.4** | 38.88 | 25.53 | 116.81 | 217.01 | 38,496 / 0 |
| php-rust × glibc (distroless/cc) | 617.2 | 163.06 | 131.23 | 364.44 | 508.99 | 9,160 / 0 |
| php-rust × musl (distroless/static) | 990.0 | 101.35 | 90.68 | 164.50 | 240.78 | 14,755 / 0 |
| buzzs × glibc (distroless/cc) | 759.7 | 132.27 | 97.60 | 325.07 | 402.72 | 11,299 / 0 |
| buzzs × musl (distroless/static) | 897.9 | 111.53 | 85.43 | 253.75 | 417.25 | 13,372 / 0 |
| buzzs Worker × glibc (distroless/cc) | 1,750.4 | 57.15 | 29.85 | 213.88 | 344.85 | 26,163 / 0 |
| buzzs Worker × musl (distroless/static) | 2,381.4 | 41.80 | 27.73 | 117.73 | 225.99 | 35,629 / 0 |
| Raddy + buzzs インプロセス × glibc | 663.9 | 151.35 | 112.60 | 386.98 | 498.32 | 9,861 / 0 |
| Raddy + buzzs インプロセス × musl | 571.9 | 173.55 | 123.44 | 388.83 | 763.04 | 8,480 / 0 |
| Raddy + buzzs Worker × glibc | 2,396.3 | 41.66 | 23.17 | 129.23 | 392.69 | 35,853 / 0 |
| Raddy + buzzs Worker × musl | 2,567.9 | 39.00 | 27.17 | 97.00 | 222.33 | 38,426 / 0 |
| Raddy + php-rust インプロセス × glibc | 694.6 | 144.34 | 91.72 | 401.16 | 491.41 | 10,321 / 0 |
| Raddy + php-rust インプロセス × musl | 1,056.3 | 94.80 | 84.62 | 141.53 | 271.43 | 15,748 / 0 |

## 6. 高並列スパイク負荷 (`/index.php`, c=300)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 7,805.1 | 38.45 | 38.21 | 55.71 | 65.53 | 116,820 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 9,474.2 | 31.68 | 31.46 | 46.17 | 53.26 | 141,868 / 0 |
| php-rust × glibc (distroless/cc) | 6,481.5 | 46.33 | 45.81 | 50.73 | 55.09 | 96,965 / 0 |
| php-rust × musl (distroless/static) | 6,578.7 | 45.64 | 45.39 | 49.40 | 53.18 | 98,428 / 0 |
| buzzs × glibc (distroless/cc) | 10,024.0 | 29.93 | 29.68 | 34.10 | 36.42 | 150,121 / 0 |
| buzzs × musl (distroless/static) | 9,573.8 | 31.35 | 30.98 | 35.92 | 39.43 | 143,357 / 0 |
| buzzs Worker × glibc (distroless/cc) | 17,406.4 | 17.23 | 17.08 | 20.85 | 22.80 | 260,893 / 0 |
| buzzs Worker × musl (distroless/static) | 17,030.3 | 17.61 | 17.52 | 21.01 | 22.96 | 255,246 / 0 |
| Raddy + buzzs インプロセス × glibc | 9,881.9 | 30.36 | 30.03 | 35.17 | 37.49 | 147,995 / 0 |
| Raddy + buzzs インプロセス × musl | 8,605.6 | 34.87 | 35.36 | 38.92 | 42.04 | 128,844 / 0 |
| Raddy + buzzs Worker × glibc | 18,278.4 | 16.41 | 16.07 | 20.25 | 24.85 | 273,979 / 0 |
| Raddy + buzzs Worker × musl | **18,484.6** | 16.23 | 16.10 | 18.64 | 20.95 | 277,064 / 0 |
| Raddy + php-rust インプロセス × glibc | 7,417.8 | 40.47 | 40.81 | 41.84 | 43.50 | 111,013 / 0 |
| Raddy + php-rust インプロセス × musl | 7,293.3 | 41.16 | 41.42 | 42.80 | 44.77 | 109,139 / 0 |

## 7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 11,622.1 | 8.60 | 6.91 | 24.22 | 28.82 | 174,260 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 14,390.6 | 6.94 | 5.50 | 19.79 | 23.73 | 215,805 / 0 |
| php-rust × glibc (distroless/cc) | 24,017.8 | 4.16 | 4.07 | 6.32 | 8.54 | 360,221 / 0 |
| php-rust × musl (distroless/static) | 21,177.6 | 4.72 | 4.42 | 8.40 | 10.63 | 317,641 / 0 |
| buzzs × glibc (distroless/cc) | 81,694.8 | 1.22 | 1.19 | 1.61 | 3.80 | 1,225,501 / 0 |
| buzzs × musl (distroless/static) | 81,731.5 | 1.22 | 1.19 | 1.52 | 3.57 | 1,226,068 / 0 |
| buzzs Worker × glibc (distroless/cc) | 83,111.4 | 1.20 | 1.16 | 1.79 | 3.72 | 1,246,798 / 0 |
| buzzs Worker × musl (distroless/static) | 83,975.2 | 1.19 | 1.17 | 1.42 | 2.83 | 1,259,691 / 0 |
| Raddy + buzzs インプロセス × glibc | 77,725.7 | 1.29 | 1.17 | 3.44 | 3.91 | 1,166,028 / 0 |
| Raddy + buzzs インプロセス × musl | 75,351.5 | 1.33 | 1.24 | 3.39 | 3.93 | 1,130,362 / 0 |
| Raddy + buzzs Worker × glibc | 80,043.1 | 1.25 | 1.21 | 1.89 | 3.70 | 1,200,799 / 0 |
| Raddy + buzzs Worker × musl | 79,528.6 | 1.26 | 1.23 | 1.82 | 3.68 | 1,193,062 / 0 |
| Raddy + php-rust インプロセス × glibc | **84,345.1** | 1.18 | 0.67 | 3.66 | 3.97 | 1,265,309 / 0 |
| Raddy + php-rust インプロセス × musl | 83,762.0 | 1.19 | 0.68 | 3.65 | 4.19 | 1,256,527 / 0 |

## 8. リソース効率・起動速度比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 885 ms | 24.3 MiB | 62.1 MiB | 243.99 s | 29.8 ms |
| FrankenPHP 公式 Worker (Go + C / glibc) | 202.1 MiB | 858 ms | 26.8 MiB | 61.4 MiB | 241.71 s | 14.7 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 1,537 ms | 69.1 MiB | 255.0 MiB | 237.76 s | 64.0 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 826 ms | 65.2 MiB | 241.7 MiB | 241.24 s | 89.9 ms |
| buzzs × glibc (distroless/cc) | 35.5 MiB | 1,040 ms | 82.1 MiB | 137.5 MiB | 236.79 s | 35.0 ms |
| buzzs × musl (distroless/static) | 27.7 MiB | 775 ms | 81.7 MiB | 138.8 MiB | 239.22 s | 61.0 ms |
| buzzs Worker × glibc (distroless/cc) | 35.5 MiB | 1,015 ms | 88.8 MiB | 175.0 MiB | 254.15 s | 143.3 ms |
| buzzs Worker × musl (distroless/static) | 27.7 MiB | 801 ms | 88.0 MiB | 152.7 MiB | 256.20 s | 152.1 ms |
| Raddy + buzzs インプロセス × glibc | 32.6 MiB | 814 ms | 80.2 MiB | 142.3 MiB | 238.72 s | 55.4 ms |
| Raddy + buzzs インプロセス × musl | 24.7 MiB | 1,021 ms | 78.3 MiB | 139.8 MiB | 238.49 s | 33.5 ms |
| Raddy + buzzs Worker × glibc | 32.6 MiB | 782 ms | 90.9 MiB | 163.9 MiB | 255.28 s | 133.6 ms |
| Raddy + buzzs Worker × musl | 24.7 MiB | 825 ms | 90.8 MiB | 155.4 MiB | 257.05 s | 66.7 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 816 ms | 68.8 MiB | 246.9 MiB | 240.80 s | 90.2 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 787 ms | 67.8 MiB | 244.3 MiB | 246.65 s | 55.3 ms |

