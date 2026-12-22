## 0. 計測環境（ランナー情報）

| 項目 | 値 |
| :--- | :--- |
| 計測時刻 (UTC) | 2026-12-22T12:29:41Z |
| CPU モデル | AMD EPYC 7763 64-Core Processor (x86_64) |
| 論理コア / メモリ | 4 vCPU / 15.61 GiB |
| カーネル | 7.0.0-1024-azure |
| cpuset 割り当て | APP: `0,1` / MYSQL: `2` / BENCH: `3` |
| 単一コア基準 (SHA-256) | 163.1 ms |
| MySQL データ領域（計測後） | `/var/lib/mysql` のファイルシステム `tmpfs`（上限 2,048.0 MiB） |
| MySQL 同期設定（計測後） | `innodb_flush_log_at_trx_commit=1` / `sync_binlog=1` / `log_bin=1` |
| Raddy + FerricPHP Worker × glibc の設定 | `threads=4` / `queue=512` |
| Raddy + FerricPHP Worker × musl の設定 | `threads=4` / `queue=512` |
| CI Run | #76 (`e66f42a`) |

実行時のイメージ識別子・`platform`・`repo_digests` は [images.tsv](images.tsv) を参照してください。

HTTP 200/s は HTTP 200 件数 ÷ 実測秒数。非200・エラー・打切がある行は順位と比率から除外。遅延は oha の全応答集計。

## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 5,996.9 | 0.80× | 16.66 | 16.41 | 25.29 | 30.70 | 180,035 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,475.5 | 1.00× (基準) | 13.37 | 12.83 | 21.95 | 26.74 | 224,360 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 4,879.9 | 0.65× | 20.48 | 20.30 | 25.36 | 26.80 | 146,493 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 4,696.6 | 0.63× | 21.28 | 20.98 | 26.51 | 27.82 | 141,003 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 7,052.9 | 0.94× | 14.17 | 14.16 | 17.32 | 19.61 | 211,685 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 6,580.9 | 0.88× | 15.19 | 15.27 | 18.23 | 20.28 | 197,542 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 11,102.2 | 1.49× | 9.00 | 8.65 | 13.90 | 17.38 | 333,146 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 11,186.8 | 1.50× | 8.93 | 8.67 | 12.90 | 15.78 | 335,705 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 7,387.9 | 0.99× | 13.53 | 13.74 | 16.54 | 19.34 | 221,741 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 7,258.7 | 0.97× | 13.77 | 13.89 | 16.76 | 19.46 | 217,841 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | **14,103.0** | 1.89× | 7.09 | 7.05 | 8.61 | 12.83 | 423,219 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | 13,909.0 | 1.86× | 7.19 | 7.14 | 9.17 | 12.69 | 417,360 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | 5,386.4 | 0.72× | 18.55 | 18.55 | 19.25 | 19.76 | 161,708 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 5,252.6 | 0.70× | 19.03 | 19.02 | 19.77 | 20.42 | 157,692 / 0 / 0 / 0 |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,749.1 | 0.32× | 57.11 | 56.00 | 66.01 | 74.07 | 52,570 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 5,535.2 | 1.00× (基準) | 18.05 | 17.96 | 27.75 | 33.61 | 166,162 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 1,404.9 | 0.25× | 71.09 | 69.72 | 83.10 | 92.21 | 42,243 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 1,401.6 | 0.25× | 71.25 | 70.51 | 76.31 | 88.91 | 42,147 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 1,796.4 | 0.32× | 55.60 | 54.45 | 64.59 | 72.64 | 53,992 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 1,749.9 | 0.32× | 57.08 | 55.97 | 66.43 | 74.36 | 52,592 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 11,516.4 | 2.08× | 8.68 | 8.54 | 13.36 | 15.75 | 345,582 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 11,609.0 | 2.10× | 8.61 | 8.51 | 12.83 | 14.81 | 348,372 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 1,760.8 | 0.32× | 56.73 | 56.00 | 61.34 | 73.97 | 52,927 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 1,758.9 | 0.32× | 56.79 | 55.80 | 65.24 | 71.74 | 52,867 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | **13,662.1** | 2.47× | 7.31 | 7.19 | 7.99 | 11.08 | 409,941 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | 13,415.8 | 2.42× | 7.45 | 7.27 | 8.88 | 11.48 | 402,597 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,528.2 | 0.28× | 65.36 | 64.52 | 69.77 | 83.49 | 45,942 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 1,516.0 | 0.27× | 65.88 | 64.98 | 70.30 | 84.51 | 45,583 / 0 / 0 / 0 |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 7,116.5 | 0.79× | 14.04 | 13.75 | 20.89 | 26.46 | 106,849 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 8,959.8 | 1.00× (基準) | 11.15 | 10.97 | 16.86 | 21.99 | 134,496 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 9,098.5 | 1.02× | 10.98 | 10.64 | 17.89 | 22.25 | 136,575 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 8,845.1 | 0.99× | 11.29 | 10.93 | 18.23 | 22.16 | 132,759 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 9,373.6 | 1.05× | 10.66 | 10.46 | 15.87 | 19.64 | 140,715 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 8,520.4 | 0.95× | 11.73 | 11.58 | 16.68 | 20.68 | 127,918 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 15,801.1 | 1.76× | 6.32 | 5.30 | 13.65 | 22.69 | 237,162 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 15,580.9 | 1.74× | 6.41 | 5.31 | 14.27 | 23.83 | 233,834 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 10,036.2 | 1.12× | 9.96 | 9.88 | 13.18 | 15.41 | 150,640 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 9,726.7 | 1.09× | 10.27 | 10.21 | 13.41 | 15.71 | 146,014 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | **24,567.9** | 2.74× | 4.07 | 3.91 | 6.36 | 7.98 | 368,657 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | 24,126.3 | 2.69× | 4.14 | 3.98 | 6.47 | 8.12 | 362,006 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | 12,404.1 | 1.38× | 8.06 | 8.02 | 10.93 | 13.99 | 186,142 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 12,116.2 | 1.35× | 8.25 | 8.22 | 11.36 | 14.01 | 181,861 / 0 / 0 / 0 |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 2,894.5 | 0.93× | 34.50 | 34.28 | 42.85 | 47.39 | 43,508 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 3,101.3 | 1.00× (基準) | 32.20 | 31.95 | 41.20 | 46.50 | 46,620 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 1,300.7 | 0.42× | 76.66 | 76.49 | 80.11 | 82.34 | 19,609 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 1,210.0 | 0.39× | 82.40 | 81.86 | 87.50 | 98.10 | 18,247 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 2,382.6 | 0.77× | 41.90 | 41.82 | 46.50 | 49.32 | 35,838 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 2,158.3 | 0.70× | 46.25 | 46.10 | 50.94 | 54.15 | 32,473 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 2,529.4 | 0.82× | 39.47 | 39.37 | 43.74 | 46.88 | 38,041 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 2,416.8 | 0.78× | 41.31 | 41.23 | 45.20 | 48.32 | 36,344 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 2,736.4 | 0.88× | 36.49 | 36.32 | 41.10 | 42.97 | 41,151 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 2,733.1 | 0.88× | 36.53 | 36.36 | 41.44 | 42.94 | 41,104 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | 3,189.5 | 1.03× | 31.31 | 31.02 | 33.10 | 34.21 | 47,946 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | **3,249.7** | 1.05× | 30.73 | 30.12 | 32.97 | 33.96 | 48,853 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | 1,360.6 | 0.44× | 73.30 | 73.23 | 76.05 | 77.80 | 20,510 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 1,286.9 | 0.41× | 77.48 | 77.47 | 80.04 | 81.35 | 19,405 / 0 / 0 / 0 |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 1,088.9 | 0.31× | 91.54 | 89.88 | 106.89 | 113.07 | 16,431 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 3,548.6 | 1.00× (基準) | 28.14 | 27.34 | 34.36 | 39.47 | 53,322 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 948.7 | 0.27× | 105.02 | 103.78 | 115.99 | 132.86 | 14,328 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 946.3 | 0.27× | 105.28 | 103.60 | 122.34 | 140.34 | 14,300 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 1,106.0 | 0.31× | 90.11 | 89.22 | 101.31 | 113.21 | 16,693 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 996.3 | 0.28× | 100.03 | 97.57 | 119.00 | 126.55 | 15,043 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 3,637.7 | 1.03× | 27.44 | 26.38 | 32.60 | 37.30 | 54,724 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 3,571.4 | 1.01× | 27.97 | 26.86 | 34.55 | 39.84 | 53,667 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 1,104.1 | 0.31× | 90.29 | 89.60 | 99.99 | 114.06 | 16,660 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 1,093.8 | 0.31× | 91.08 | 90.29 | 102.16 | 111.40 | 16,524 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | 3,673.7 | 1.04× | 27.18 | 26.19 | 32.37 | 36.77 | 55,200 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | **3,684.7** | 1.04× | 27.10 | 26.07 | 32.27 | 36.37 | 55,373 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | 988.1 | 0.28× | 100.84 | 99.94 | 109.27 | 126.69 | 14,921 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 985.1 | 0.28× | 101.15 | 99.92 | 111.94 | 128.62 | 14,876 / 0 / 0 / 0 |

### MySQL の更新状況

| 構成パターン | HTTP 200 | UPDATE | COMMIT | 変更行数 | 変更行/s | 変更行数 / UPDATE |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 16,431 | 16,431 | 16,431 | 9,944 | 659.0 | 60.5% |
| FrankenPHP 公式 Worker (Go + C / glibc) | 53,322 | 53,322 | 53,322 | 14,828 | 986.8 | 27.8% |
| php-rust × glibc (distroless/cc) | 14,328 | 14,328 | 14,328 | 9,326 | 617.5 | 65.1% |
| php-rust × musl (distroless/static) | 14,300 | 14,300 | 14,300 | 9,198 | 608.7 | 64.3% |
| FerricPHP × glibc (distroless/cc) | 16,693 | 16,693 | 16,693 | 10,050 | 665.9 | 60.2% |
| FerricPHP × musl (distroless/static) | 15,043 | 15,043 | 15,043 | 9,498 | 629.0 | 63.1% |
| FerricPHP Worker × glibc (distroless/cc) | 54,724 | 54,724 | 54,724 | 14,602 | 970.6 | 26.7% |
| FerricPHP Worker × musl (distroless/static) | 53,667 | 53,667 | 53,667 | 14,706 | 978.6 | 27.4% |
| Raddy + FerricPHP インプロセス × glibc | 16,660 | 16,660 | 16,660 | 10,161 | 673.4 | 61.0% |
| Raddy + FerricPHP インプロセス × musl | 16,524 | 16,524 | 16,524 | 10,119 | 669.8 | 61.2% |
| Raddy + FerricPHP Worker × glibc | 55,200 | 55,200 | 55,200 | 15,008 | 998.8 | 27.2% |
| Raddy + FerricPHP Worker × musl | 55,373 | 55,373 | 55,373 | 15,037 | 1,000.6 | 27.2% |
| Raddy + php-rust インプロセス × glibc | 14,921 | 14,921 | 14,921 | 9,519 | 630.4 | 63.8% |
| Raddy + php-rust インプロセス × musl | 14,876 | 14,876 | 14,876 | 9,464 | 626.7 | 63.6% |

専用 MySQL の `Com_update`、`Com_commit`、`Innodb_rows_updated` の計測前後の差です。同じ行を同じ秒に再更新すると `updated_at` が変わらない場合があります。
他に書き込みがない前提で、全件成功し、HTTP 200・UPDATE・COMMIT が同数で、変更行数が UPDATE 数以下のときだけ、変更行数を oha の実測秒数と UPDATE 数でそれぞれ割って表示します。

### DB 読み書き中の InnoDB の待ちと同期

| 構成パターン | 行ロック待ち (回) | 行ロック待ち合計 (ms) | ログバッファ待ち (回) | 空きページ待ち (回) | fsync (回) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 9 | 4 | 0 | 0 | 17,580 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 54 | 19 | 0 | 0 | 21,761 |
| php-rust × glibc (distroless/cc) | 5 | 3 | 0 | 0 | 17,231 |
| php-rust × musl (distroless/static) | 4 | 2 | 0 | 0 | 17,263 |
| FerricPHP × glibc (distroless/cc) | 14 | 7 | 0 | 0 | 17,524 |
| FerricPHP × musl (distroless/static) | 12 | 7 | 0 | 0 | 16,916 |
| FerricPHP Worker × glibc (distroless/cc) | 39 | 17 | 0 | 0 | 20,112 |
| FerricPHP Worker × musl (distroless/static) | 49 | 19 | 0 | 0 | 20,310 |
| Raddy + FerricPHP インプロセス × glibc | 5 | 4 | 0 | 0 | 17,641 |
| Raddy + FerricPHP インプロセス × musl | 15 | 9 | 0 | 0 | 17,620 |
| Raddy + FerricPHP Worker × glibc | 51 | 21 | 0 | 0 | 20,532 |
| Raddy + FerricPHP Worker × musl | 49 | 20 | 0 | 0 | 20,663 |
| Raddy + php-rust インプロセス × glibc | 6 | 4 | 0 | 0 | 17,653 |
| Raddy + php-rust インプロセス × musl | 6 | 3 | 0 | 0 | 17,583 |

専用 MySQL の計測前後の差です。取得できない値や減少したカウンターは `-` で示します。行ロック待ち時間は全処理の合計です。fsync はバックグラウンド処理を含む回数です。これらの集計だけでは個々のリクエストの遅延原因を特定できません。

## 6. 高並列スパイク負荷 (`/index.php`, c=300)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 5,861.9 | 0.83× | 51.06 | 50.76 | 72.15 | 84.71 | 88,232 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,047.0 | 1.00× (基準) | 42.48 | 42.04 | 61.01 | 70.81 | 106,001 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 4,816.0 | 0.68× | 62.12 | 62.11 | 68.88 | 76.02 | 72,537 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 4,596.8 | 0.65× | 65.08 | 65.56 | 71.23 | 73.85 | 69,240 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 6,668.2 | 0.95× | 44.89 | 44.99 | 49.68 | 52.92 | 100,314 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 6,187.9 | 0.88× | 48.37 | 48.32 | 53.35 | 56.46 | 93,109 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 10,645.1 | 1.51× | 28.14 | 28.13 | 40.88 | 47.19 | 159,916 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 10,707.6 | 1.52× | 27.98 | 27.62 | 38.95 | 44.95 | 160,893 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 7,399.3 | 1.05× | 40.46 | 40.03 | 46.98 | 49.14 | 111,317 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 7,187.4 | 1.02× | 41.65 | 41.14 | 48.13 | 50.20 | 108,114 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | **13,848.4** | 1.97× | 21.63 | 21.83 | 24.16 | 28.09 | 208,083 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | 13,629.1 | 1.93× | 21.98 | 21.95 | 24.71 | 27.68 | 204,771 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | 5,307.8 | 0.75× | 56.37 | 56.45 | 58.61 | 60.36 | 79,934 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 5,126.1 | 0.73× | 58.37 | 58.55 | 60.56 | 62.52 | 77,214 / 0 / 0 / 0 |

## 7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 9,192.7 | 0.82× | 10.87 | 9.16 | 29.11 | 33.86 | 137,997 / 0 / 0 / 0 |
| FrankenPHP 公式 Worker (Go + C / glibc) | 11,236.9 | 1.00× (基準) | 8.89 | 7.46 | 23.37 | 27.84 | 168,724 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | 14,829.2 | 1.32× | 6.74 | 6.72 | 9.93 | 11.19 | 222,550 / 0 / 0 / 0 |
| php-rust × musl (distroless/static) | 14,718.5 | 1.31× | 6.79 | 6.78 | 10.08 | 11.30 | 220,894 / 0 / 0 / 0 |
| FerricPHP × glibc (distroless/cc) | 59,138.3 | 5.26× | 1.69 | 1.66 | 1.90 | 3.68 | 887,258 / 0 / 0 / 0 |
| FerricPHP × musl (distroless/static) | 57,401.8 | 5.11× | 1.74 | 1.71 | 1.94 | 3.92 | 861,205 / 0 / 0 / 0 |
| FerricPHP Worker × glibc (distroless/cc) | 56,405.6 | 5.02× | 1.77 | 1.69 | 3.06 | 4.38 | 846,266 / 0 / 0 / 0 |
| FerricPHP Worker × musl (distroless/static) | 57,944.6 | 5.16× | 1.72 | 1.71 | 2.06 | 3.86 | 869,390 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × glibc | 57,164.3 | 5.09× | 1.75 | 1.70 | 2.76 | 4.18 | 857,666 / 0 / 0 / 0 |
| Raddy + FerricPHP インプロセス × musl | 57,831.8 | 5.15× | 1.73 | 1.73 | 2.49 | 3.45 | 867,658 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × glibc | 58,405.4 | 5.20× | 1.71 | 1.71 | 2.47 | 3.84 | 876,334 / 0 / 0 / 0 |
| Raddy + FerricPHP Worker × musl | 56,979.7 | 5.07× | 1.75 | 1.75 | 2.53 | 3.23 | 854,920 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × glibc | **63,408.3** | 5.64× | 1.58 | 1.55 | 2.29 | 3.91 | 951,440 / 0 / 0 / 0 |
| Raddy + php-rust インプロセス × musl | 61,277.9 | 5.45× | 1.63 | 1.56 | 2.65 | 4.25 | 919,396 / 0 / 0 / 0 |

## 8. リソース効率・起動速度比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間（7シナリオ合計） | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 202.6 MiB | 5,435 ms | 24.0 MiB | 61.7 MiB | 249.14 s | 15.8 ms |
| FrankenPHP 公式 Worker (Go + C / glibc) | 202.6 MiB | 957 ms | 26.2 MiB | 56.6 MiB | 253.65 s | 23.5 ms |
| php-rust × glibc (distroless/cc) | 54.6 MiB | 1,275 ms | 68.9 MiB | 246.0 MiB | 242.58 s | 50.2 ms |
| php-rust × musl (distroless/static) | 28.0 MiB | 844 ms | 65.1 MiB | 235.9 MiB | 243.28 s | 154.9 ms |
| FerricPHP × glibc (distroless/cc) | 36.1 MiB | 1,065 ms | 81.0 MiB | 167.5 MiB | 250.13 s | 214.6 ms |
| FerricPHP × musl (distroless/static) | 28.3 MiB | 901 ms | 78.6 MiB | 158.1 MiB | 250.37 s | 110.1 ms |
| FerricPHP Worker × glibc (distroless/cc) | 36.1 MiB | 916 ms | 91.3 MiB | 205.5 MiB | 266.54 s | 186.0 ms |
| FerricPHP Worker × musl (distroless/static) | 28.3 MiB | 898 ms | 89.2 MiB | 174.3 MiB | 266.09 s | 231.8 ms |
| Raddy + FerricPHP インプロセス × glibc | 33.1 MiB | 908 ms | 77.0 MiB | 116.9 MiB | 249.19 s | 83.2 ms |
| Raddy + FerricPHP インプロセス × musl | 25.3 MiB | 897 ms | 75.1 MiB | 116.7 MiB | 249.13 s | 41.4 ms |
| Raddy + FerricPHP Worker × glibc | 33.1 MiB | 854 ms | 87.7 MiB | 109.4 MiB | 263.94 s | 132.9 ms |
| Raddy + FerricPHP Worker × musl | 25.3 MiB | 891 ms | 87.2 MiB | 113.1 MiB | 263.66 s | 199.3 ms |
| Raddy + php-rust インプロセス × glibc | 50.5 MiB | 861 ms | 68.7 MiB | 241.5 MiB | 252.14 s | 89.2 ms |
| Raddy + php-rust インプロセス × musl | 24.0 MiB | 857 ms | 68.0 MiB | 236.1 MiB | 251.28 s | 106.3 ms |

