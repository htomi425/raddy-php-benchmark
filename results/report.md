## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 13,683.4 | 7.31 | 7.02 | 13.26 | 15.60 | 410,439 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 15,037.8 | 6.65 | 6.43 | 12.04 | 14.35 | 451,085 / 0 |
| php-rust × glibc (distroless/cc) | 11,131.4 | 8.98 | 8.86 | 11.49 | 14.80 | 333,878 / 0 |
| php-rust × musl (distroless/static) | 10,718.5 | 9.33 | 9.19 | 11.78 | 15.15 | 321,483 / 0 |
| buzzs × glibc (distroless/cc) | 17,723.5 | 5.64 | 5.75 | 8.21 | 9.90 | 531,655 / 0 |
| buzzs × musl (distroless/static) | 17,058.5 | 5.86 | 5.94 | 8.29 | 9.92 | 511,711 / 0 |
| buzzs Worker × glibc (distroless/cc) | 23,817.9 | 4.20 | 4.15 | 6.58 | 8.65 | 714,511 / 0 |
| buzzs Worker × musl (distroless/static) | 23,753.4 | 4.21 | 4.16 | 6.59 | 8.66 | 712,562 / 0 |
| Raddy + buzzs インプロセス × glibc | 18,208.8 | 5.49 | 5.56 | 7.82 | 9.58 | 546,214 / 0 |
| Raddy + buzzs インプロセス × musl | 17,568.9 | 5.69 | 5.80 | 7.96 | 9.56 | 527,008 / 0 |
| Raddy + buzzs Worker × glibc | **25,459.4** | 3.93 | 3.93 | 5.43 | 7.61 | 763,757 / 0 |
| Raddy + buzzs Worker × musl | 25,435.0 | 3.93 | 3.93 | 5.42 | 7.65 | 763,022 / 0 |
| Raddy + php-rust インプロセス × glibc | 13,206.1 | 7.57 | 7.58 | 9.58 | 11.89 | 396,116 / 0 |
| Raddy + php-rust インプロセス × musl | 12,605.3 | 7.93 | 7.94 | 9.91 | 12.17 | 378,087 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 3,010.7 | 33.22 | 32.70 | 36.26 | 45.26 | 90,229 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 14,302.9 | 6.99 | 6.78 | 12.90 | 15.40 | 429,028 / 0 |
| php-rust × glibc (distroless/cc) | 2,474.4 | 40.43 | 40.05 | 42.87 | 52.76 | 74,140 / 0 |
| php-rust × musl (distroless/static) | 2,431.8 | 41.14 | 40.73 | 43.79 | 53.74 | 72,860 / 0 |
| buzzs × glibc (distroless/cc) | 3,067.6 | 32.61 | 32.19 | 35.26 | 44.65 | 91,938 / 0 |
| buzzs × musl (distroless/static) | 3,064.2 | 32.64 | 32.22 | 35.42 | 44.44 | 91,837 / 0 |
| buzzs Worker × glibc (distroless/cc) | 33,259.8 | 3.01 | 2.96 | 3.65 | 4.45 | 997,809 / 0 |
| buzzs Worker × musl (distroless/static) | 33,665.4 | 2.97 | 2.93 | 3.61 | 4.47 | 1,009,973 / 0 |
| Raddy + buzzs インプロセス × glibc | 3,100.5 | 32.26 | 31.88 | 34.80 | 43.91 | 92,926 / 0 |
| Raddy + buzzs インプロセス × musl | 3,093.2 | 32.34 | 31.96 | 34.73 | 44.22 | 92,705 / 0 |
| Raddy + buzzs Worker × glibc | 33,040.2 | 3.03 | 2.98 | 3.75 | 4.92 | 991,179 / 0 |
| Raddy + buzzs Worker × musl | **33,934.3** | 2.95 | 2.89 | 3.70 | 4.93 | 1,018,046 / 0 |
| Raddy + php-rust インプロセス × glibc | 2,617.0 | 38.23 | 37.83 | 40.68 | 50.71 | 78,416 / 0 |
| Raddy + php-rust インプロセス × musl | 2,584.1 | 38.72 | 38.33 | 41.03 | 51.40 | 77,431 / 0 |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 18,519.0 | 5.40 | 5.03 | 9.18 | 13.53 | 277,726 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 20,321.8 | 4.92 | 4.53 | 8.48 | 12.52 | 304,791 / 0 |
| php-rust × glibc (distroless/cc) | 22,938.6 | 4.36 | 4.44 | 6.97 | 9.61 | 344,032 / 0 |
| php-rust × musl (distroless/static) | 21,662.7 | 4.61 | 4.77 | 7.16 | 9.91 | 324,908 / 0 |
| buzzs × glibc (distroless/cc) | 29,031.1 | 3.44 | 3.42 | 5.33 | 6.38 | 435,448 / 0 |
| buzzs × musl (distroless/static) | 26,862.2 | 3.72 | 3.75 | 5.52 | 6.72 | 402,902 / 0 |
| buzzs Worker × glibc (distroless/cc) | 43,667.5 | 2.29 | 2.09 | 4.50 | 5.82 | 655,022 / 0 |
| buzzs Worker × musl (distroless/static) | **44,614.7** | 2.24 | 2.05 | 4.47 | 5.79 | 669,245 / 0 |
| Raddy + buzzs インプロセス × glibc | 29,055.9 | 3.44 | 3.39 | 5.13 | 6.11 | 435,821 / 0 |
| Raddy + buzzs インプロセス × musl | 27,263.0 | 3.67 | 3.64 | 5.35 | 6.40 | 408,925 / 0 |
| Raddy + buzzs Worker × glibc | 41,771.5 | 2.39 | 2.29 | 4.01 | 5.39 | 626,583 / 0 |
| Raddy + buzzs Worker × musl | 42,535.9 | 2.35 | 2.26 | 3.89 | 5.33 | 638,069 / 0 |
| Raddy + php-rust インプロセス × glibc | 33,540.1 | 2.98 | 3.07 | 4.48 | 5.60 | 503,107 / 0 |
| Raddy + php-rust インプロセス × musl | 30,670.2 | 3.26 | 3.33 | 4.79 | 6.18 | 459,999 / 0 |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | **7,592.2** | 13.17 | 12.84 | 21.64 | 25.40 | 113,804 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,499.9 | 13.33 | 12.98 | 21.76 | 26.30 | 112,418 / 0 |
| php-rust × glibc (distroless/cc) | 2,836.7 | 35.28 | 34.97 | 38.67 | 42.18 | 42,459 / 0 |
| php-rust × musl (distroless/static) | 2,623.5 | 38.15 | 37.86 | 41.52 | 45.33 | 39,261 / 0 |
| buzzs × glibc (distroless/cc) | 6,172.9 | 16.20 | 15.92 | 19.60 | 21.81 | 92,511 / 0 |
| buzzs × musl (distroless/static) | 6,097.6 | 16.40 | 16.13 | 19.89 | 21.97 | 91,377 / 0 |
| buzzs Worker × glibc (distroless/cc) | 6,556.0 | 15.26 | 15.04 | 17.77 | 20.69 | 98,258 / 0 |
| buzzs Worker × musl (distroless/static) | 6,551.5 | 15.27 | 15.05 | 17.65 | 20.61 | 98,189 / 0 |
| Raddy + buzzs インプロセス × glibc | 6,236.0 | 16.04 | 15.74 | 19.46 | 21.73 | 93,453 / 0 |
| Raddy + buzzs インプロセス × musl | 6,099.6 | 16.39 | 16.05 | 20.14 | 22.26 | 91,412 / 0 |
| Raddy + buzzs Worker × glibc | 6,904.0 | 14.49 | 14.13 | 17.17 | 20.13 | 103,476 / 0 |
| Raddy + buzzs Worker × musl | 6,928.0 | 14.44 | 14.10 | 17.15 | 20.17 | 103,840 / 0 |
| Raddy + php-rust インプロセス × glibc | 3,030.8 | 33.02 | 32.93 | 35.56 | 39.81 | 45,370 / 0 |
| Raddy + php-rust インプロセス × musl | 2,834.8 | 35.31 | 35.08 | 38.04 | 41.87 | 42,431 / 0 |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,736.1 | 57.70 | 57.19 | 64.15 | 75.21 | 25,947 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 6,369.4 | 15.70 | 14.43 | 23.61 | 27.51 | 95,460 / 0 |
| php-rust × glibc (distroless/cc) | 1,495.7 | 66.99 | 66.62 | 73.29 | 85.78 | 22,341 / 0 |
| php-rust × musl (distroless/static) | 1,463.1 | 68.49 | 67.78 | 75.34 | 90.15 | 21,851 / 0 |
| buzzs × glibc (distroless/cc) | 1,753.7 | 57.11 | 56.66 | 63.42 | 75.47 | 26,209 / 0 |
| buzzs × musl (distroless/static) | 1,736.7 | 57.68 | 57.18 | 63.96 | 73.33 | 25,954 / 0 |
| buzzs Worker × glibc (distroless/cc) | 7,526.3 | 13.29 | 11.67 | 20.95 | 23.02 | 112,804 / 0 |
| buzzs Worker × musl (distroless/static) | **7,748.8** | 12.91 | 11.39 | 20.03 | 22.21 | 116,149 / 0 |
| Raddy + buzzs インプロセス × glibc | 1,751.9 | 57.18 | 56.56 | 63.61 | 73.75 | 26,184 / 0 |
| Raddy + buzzs インプロセス × musl | 1,755.9 | 57.05 | 56.23 | 64.37 | 76.67 | 26,243 / 0 |
| Raddy + buzzs Worker × glibc | 7,624.9 | 13.11 | 11.53 | 20.32 | 22.63 | 114,291 / 0 |
| Raddy + buzzs Worker × musl | 7,576.8 | 13.20 | 11.61 | 20.51 | 22.42 | 113,574 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,533.4 | 65.33 | 64.59 | 72.90 | 87.31 | 22,907 / 0 |
| Raddy + php-rust インプロセス × musl | 1,526.3 | 65.63 | 64.92 | 72.26 | 85.86 | 22,800 / 0 |

## 6. 高並列スパイク負荷 (`/index.php`, c=300)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 13,944.8 | 21.52 | 20.88 | 33.41 | 39.68 | 208,939 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 15,361.2 | 19.53 | 18.80 | 31.51 | 36.92 | 230,192 / 0 |
| php-rust × glibc (distroless/cc) | 11,056.7 | 27.14 | 27.06 | 31.37 | 33.56 | 165,607 / 0 |
| php-rust × musl (distroless/static) | 10,653.8 | 28.17 | 28.03 | 32.46 | 34.61 | 159,562 / 0 |
| buzzs × glibc (distroless/cc) | 17,795.6 | 16.86 | 16.93 | 19.86 | 21.96 | 266,733 / 0 |
| buzzs × musl (distroless/static) | 17,168.6 | 17.47 | 17.50 | 20.21 | 22.18 | 257,315 / 0 |
| buzzs Worker × glibc (distroless/cc) | 23,889.9 | 12.56 | 12.48 | 15.16 | 17.69 | 358,155 / 0 |
| buzzs Worker × musl (distroless/static) | 23,798.5 | 12.60 | 12.51 | 15.03 | 17.72 | 356,818 / 0 |
| Raddy + buzzs インプロセス × glibc | 18,317.9 | 16.38 | 16.77 | 19.21 | 21.68 | 274,550 / 0 |
| Raddy + buzzs インプロセス × musl | 17,437.7 | 17.21 | 17.38 | 20.23 | 22.30 | 261,326 / 0 |
| Raddy + buzzs Worker × glibc | 25,728.8 | 11.66 | 11.58 | 14.14 | 17.11 | 385,773 / 0 |
| Raddy + buzzs Worker × musl | **25,844.7** | 11.61 | 11.54 | 13.49 | 17.10 | 387,494 / 0 |
| Raddy + php-rust インプロセス × glibc | 13,118.4 | 22.88 | 22.67 | 25.44 | 28.17 | 196,544 / 0 |
| Raddy + php-rust インプロセス × musl | 12,440.6 | 24.12 | 23.97 | 26.63 | 29.45 | 186,371 / 0 |

## 7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)

| 構成パターン | RPS (req/s) | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 25,878.3 | 3.86 | 3.05 | 10.38 | 13.19 | 388,161 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 31,222.6 | 3.20 | 2.39 | 9.01 | 11.34 | 468,334 / 0 |
| php-rust × glibc (distroless/cc) | 42,656.3 | 2.34 | 2.23 | 4.17 | 5.07 | 639,880 / 0 |
| php-rust × musl (distroless/static) | 42,833.4 | 2.33 | 2.22 | 4.09 | 5.01 | 642,559 / 0 |
| buzzs × glibc (distroless/cc) | 96,371.5 | 1.04 | 0.57 | 3.64 | 3.67 | 1,445,734 / 0 |
| buzzs × musl (distroless/static) | 94,587.5 | 1.06 | 0.58 | 3.63 | 3.68 | 1,418,957 / 0 |
| buzzs Worker × glibc (distroless/cc) | 93,232.7 | 1.07 | 0.57 | 3.65 | 3.69 | 1,398,693 / 0 |
| buzzs Worker × musl (distroless/static) | 94,264.8 | 1.06 | 0.57 | 3.65 | 3.70 | 1,414,153 / 0 |
| Raddy + buzzs インプロセス × glibc | 100,446.2 | 0.99 | 0.54 | 3.58 | 3.61 | 1,507,114 / 0 |
| Raddy + buzzs インプロセス × musl | 100,460.3 | 0.99 | 0.55 | 3.58 | 3.61 | 1,507,088 / 0 |
| Raddy + buzzs Worker × glibc | **101,368.1** | 0.98 | 0.54 | 3.58 | 3.61 | 1,520,995 / 0 |
| Raddy + buzzs Worker × musl | 100,227.0 | 1.00 | 0.55 | 3.58 | 3.61 | 1,503,943 / 0 |
| Raddy + php-rust インプロセス × glibc | 96,628.5 | 1.03 | 0.58 | 3.62 | 3.66 | 1,449,584 / 0 |
| Raddy + php-rust インプロセス × musl | 95,805.2 | 1.04 | 0.58 | 3.63 | 3.66 | 1,437,470 / 0 |

## 8. リソース効率・起動速度比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.1 MiB | 852 ms | 23.8 MiB | 65.8 MiB | 219.03 s | 3.8 ms |
| FrankenPHP 公式 Worker (Go + C / glibc) | 202.1 MiB | 752 ms | 26.4 MiB | 59.9 MiB | 217.25 s | 4.5 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 1,362 ms | 69.3 MiB | 254.4 MiB | 238.63 s | 63.4 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 710 ms | 65.5 MiB | 243.4 MiB | 238.96 s | 82.4 ms |
| buzzs × glibc (distroless/cc) | 35.5 MiB | 953 ms | 80.4 MiB | 119.8 MiB | 232.96 s | 12.6 ms |
| buzzs × musl (distroless/static) | 27.7 MiB | 759 ms | 80.0 MiB | 117.2 MiB | 233.28 s | 7.1 ms |
| buzzs Worker × glibc (distroless/cc) | 35.5 MiB | 746 ms | 88.8 MiB | 108.6 MiB | 254.56 s | 89.1 ms |
| buzzs Worker × musl (distroless/static) | 27.7 MiB | 736 ms | 90.4 MiB | 115.0 MiB | 255.76 s | 94.0 ms |
| Raddy + buzzs インプロセス × glibc | 32.6 MiB | 750 ms | 76.4 MiB | 120.6 MiB | 238.29 s | 43.6 ms |
| Raddy + buzzs インプロセス × musl | 24.7 MiB | 759 ms | 78.2 MiB | 118.8 MiB | 238.47 s | 36.5 ms |
| Raddy + buzzs Worker × glibc | 32.6 MiB | 753 ms | 81.8 MiB | 113.8 MiB | 259.05 s | 58.9 ms |
| Raddy + buzzs Worker × musl | 24.7 MiB | 745 ms | 86.2 MiB | 117.9 MiB | 259.15 s | 68.2 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 763 ms | 62.4 MiB | 245.0 MiB | 238.48 s | 85.8 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 769 ms | 67.9 MiB | 242.5 MiB | 238.70 s | 72.2 ms |

