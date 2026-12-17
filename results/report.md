## 0. 計測環境（ランナー情報）

| 項目 | 値 |
| :--- | :--- |
| 計測時刻 (UTC) | 2026-12-17T22:46:37Z |
| CPU モデル | AMD EPYC 9V45 96-Core Processor (x86_64) |
| 論理コア / メモリ | 4 vCPU / 15.61 GiB |
| カーネル | 7.0.0-1020-azure |
| cpuset 割り当て | APP: `0,1` / MYSQL: `2` / BENCH: `3` |
| 単一コア基準 (SHA-256) | 143.97 ms |
| CI Run | #51 (`4efd57a`) |

## 1. CPU & JSON 処理性能 (`/index.php`, c=100)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 2. MySQL I/O 並行処理性能 (`/db.php`, c=100)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 3. POST JSON リクエスト処理 (`/post.php`, c=100)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 4. 大容量 JSON レスポンス (`/large.php`, c=100)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | **4,978.2** | 1.00× (基準) | 20.09 | 19.81 | 30.08 | 35.72 | 74,588 / 0 |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | 4,840.6 | 97.2% | 20.66 | 20.24 | 23.00 | 24.78 | 72,525 / 0 |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 5. MySQL 読み書き混合・複数行 (`/db_rw.php`, c=100)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 6. 高並列スパイク負荷 (`/index.php`, c=300)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 7. 静的ファイル配信性能 (`/static/app.js`, 16KB, c=100)

| 構成パターン | RPS (req/s) | 対 Worker 基準 | 平均 (ms) | p50 (ms) | p95 (ms) | p99 (ms) | HTTP 200 / 非200 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | - | - | - | - | - | - | - / - |
| FrankenPHP 公式 Worker (Go + C / glibc) | - | - | - | - | - | - | - / - |
| php-rust × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| php-rust × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs × musl (distroless/static) | - | - | - | - | - | - | - / - |
| buzzs Worker × glibc (distroless/cc) | - | - | - | - | - | - | - / - |
| buzzs Worker × musl (distroless/static) | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs インプロセス × musl | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × glibc | - | - | - | - | - | - | - / - |
| Raddy + buzzs Worker × musl | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × glibc | - | - | - | - | - | - | - / - |
| Raddy + php-rust インプロセス × musl | - | - | - | - | - | - | - / - |

## 8. リソース効率・起動速度比較（cgroup v2 計測）

| 構成パターン | イメージサイズ | コールドスタート | アイドルメモリ | ピークメモリ (`memory.peak`) | 総CPU時間 | スロットリング |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| FrankenPHP 公式 (Go + C / glibc) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| FrankenPHP 公式 Worker (Go + C / glibc) | 208.4 MiB | 8,403 ms | 26.6 MiB | 42.0 MiB | 38.58 s | 2.2 ms |
| php-rust × glibc (distroless/cc) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| php-rust × musl (distroless/static) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| buzzs × glibc (distroless/cc) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| buzzs × musl (distroless/static) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| buzzs Worker × glibc (distroless/cc) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| buzzs Worker × musl (distroless/static) | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| Raddy + buzzs インプロセス × glibc | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| Raddy + buzzs インプロセス × musl | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| Raddy + buzzs Worker × glibc | 32.6 MiB | 1,430 ms | 93.6 MiB | 125.9 MiB | 39.98 s | 16.5 ms |
| Raddy + buzzs Worker × musl | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| Raddy + php-rust インプロセス × glibc | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |
| Raddy + php-rust インプロセス × musl | 0.0 MiB | 0 ms | 0.0 MiB | 0.0 MiB | 0.00 s | 0.0 ms |

