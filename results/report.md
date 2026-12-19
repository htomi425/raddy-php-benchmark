## 0. 計測環境（ランナー情報）

| 項目 | 値 |
| :--- | :--- |
| 計測時刻 (UTC) | 2026-12-19T13:52:40Z |
| CPU モデル | AMD EPYC 9V74 80-Core Processor (x86_64) |
| 論理コア / メモリ | 4 vCPU / 15.61 GiB |
| カーネル | 7.0.0-1024-azure |
| cpuset 割り当て | APP: `0,1` / MYSQL: `2` / BENCH: `3` |
| 単一コア基準 (SHA-256) | 142.13 ms |
| CI Run | #56 (`ab541cf`) |

HTTP 200/s は HTTP 200 件数 ÷ 実測秒数。非200・エラー・打切がある行は順位と比率から除外。遅延は oha の全応答集計。

## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 9,668.0 | 1.00× (基準) | 10.34 | 10.15 | 18.92 | 22.52 | 290,163 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 15,351.1 | 1.59× | 6.51 | 6.31 | 10.03 | 12.74 | 460,651 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | **19,290.0** | 2.00× | 5.18 | 5.07 | 7.68 | 10.82 | 578,800 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 7,982.7 | 1.00× (基準) | 12.52 | 12.15 | 20.86 | 25.50 | 239,582 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 16,720.9 | 2.09× | 5.98 | 5.81 | 9.44 | 11.31 | 501,725 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | **22,802.3** | 2.86× | 4.38 | 4.33 | 6.61 | 7.75 | 684,203 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | 12,176.2 | 1.00× (基準) | 8.21 | 7.99 | 12.94 | 17.65 | 182,742 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 25,998.3 | 2.14× | 3.84 | 3.10 | 8.90 | 14.31 | 390,114 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | **39,320.0** | 3.23× | 2.54 | 2.47 | 3.96 | 5.18 | 589,970 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | **4,242.3** | 1.00× (基準) | 23.55 | 23.12 | 34.59 | 41.31 | 63,726 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 3,706.1 | 87.4% | 26.95 | 26.83 | 31.55 | 35.62 | 55,692 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | 3,932.8 | 92.7% | 25.40 | 24.82 | 38.57 | 44.12 | 59,098 / 0 / 0 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - / - / - |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | HTTP 200/s | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | 200 / 非200 / その他エラー / 打切 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - / - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | **3,258.9** | 1.00× (基準) | 30.65 | 22.66 | 68.76 | 186.22 | 49,000 / 0 / 0 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - / - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| buzzs Worker × glibc (distroless/cc) | 2,865.1 | 87.9% | 34.87 | 24.16 | 97.95 | 159.56 | 43,034 / 0 / 0 / 0 |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - / - / - |
| Raddy + buzzs Worker × glibc | 2,518.9 | 77.3% | 39.62 | 21.50 | 190.09 | 297.17 | 37,898 / 0 / 0 / 0 |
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
| FrankenPHP 公式 Worker (Go + C / glibc) | 208.4 MiB | 1,185 ms | 26.7 MiB | 45.2 MiB | 185.25 s | 1.9 ms |
| buzzs Worker × glibc (distroless/cc) | 35.8 MiB | 2,405 ms | 93.9 MiB | 172.8 MiB | 199.64 s | 183.7 ms |
| Raddy + buzzs Worker × glibc | 32.8 MiB | 835 ms | 162.9 MiB | 197.6 MiB | 196.76 s | 47.0 ms |

