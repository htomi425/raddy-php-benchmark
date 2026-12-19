## 0. 計測環境（ランナー情報）

| 項目 | 値 |
| :--- | :--- |
| 計測時刻 (UTC) | 2026-12-19T13:52:44Z |
| CPU モデル | AMD EPYC 9V45 96-Core Processor (x86_64) |
| 論理コア / メモリ | 4 vCPU / 15.61 GiB |
| カーネル | 7.0.0-1024-azure |
| cpuset 割り当て | APP: `0,1` / MYSQL: `2` / BENCH: `3` |
| 単一コア基準 (SHA-256) | 121.0 ms |
| CI Run | #57 (`3f0894b`) |

HTTP 200/s は HTTP 200 件数 ÷ 実測秒数。非200・エラー・打切がある行は順位と比率から除外。遅延は oha の全応答集計。

## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 14,829.1 | 1.00× (基準) | 6.74 | 6.56 | 12.45 | 15.07 | 444,986 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 20,926.7 | 1.41× | 4.78 | 4.66 | 7.60 | 9.82 | 627,936 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | **27,048.7** | 1.82× | 3.70 | 3.81 | 4.41 | 4.74 | 811,580 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 12,921.0 | 1.00× (基準) | 7.74 | 7.54 | 14.37 | 17.09 | 387,773 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | **26,067.2** | 2.02× | 3.83 | 3.70 | 6.11 | 7.45 | 782,118 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | 25,836.8 | 2.00× | 3.87 | 3.80 | 4.21 | 5.60 | 775,224 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 20,019.8 | 1.00× (基準) | 4.99 | 4.64 | 8.46 | 12.97 | 300,403 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 34,381.6 | 1.72× | 2.91 | 2.53 | 6.00 | 8.52 | 515,877 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | **58,447.9** | 2.92× | 1.71 | 1.63 | 2.85 | 3.66 | 876,895 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | **6,172.2** | 1.00× (基準) | 16.19 | 15.91 | 25.32 | 30.15 | 92,681 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 5,276.9 | 85.5% | 18.94 | 18.77 | 22.99 | 27.30 | 79,253 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | 6,005.8 | 97.3% | 16.64 | 16.69 | 17.95 | 19.52 | 90,195 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,362.6 | 1.00× (基準) | 13.57 | 12.00 | 22.09 | 25.22 | 110,564 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | **8,041.7** | 1.09× | 12.43 | 10.54 | 21.44 | 25.41 | 120,719 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | 6,359.9 | 86.4% | 15.71 | 12.55 | 30.92 | 34.60 | 95,517 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 6. 高並列スパイク負荷 (`/index.php`, c=300)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 8. リソース効率・起動速度比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 Worker (Go + C / glibc) | 208.4 MiB | 5,356 ms | 26.6 MiB | 45.8 MiB | 186.74 s | 4.5 ms |
| buzzs Worker × glibc (distroless/cc) | 35.8 MiB | 1,298 ms | 94.1 MiB | 177.1 MiB | 208.45 s | 103.6 ms |
| Raddy + buzzs Worker × glibc | 32.8 MiB | 751 ms | 51.1 MiB | 68.5 MiB | 193.51 s | 72.7 ms |

