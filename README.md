# raddy-php-benchmark

Raddy（Rust製Webサーバー）と Rust 製 PHP ランタイム（`php-rust` / `buzzs-rust-php-project`）を組み合わせた 4 パターン（`glibc` / `musl`）と、リファレンス実装である公式 **FrankenPHP（Go + C言語 PHP）** の計 5 パターンを同一条件（2 vCPU / 512 MiB / c100 / 30s）で自動ビルド・比較計測するリポジトリです。

## 比較対象（5パターン）

| タグ名 (`IMAGE_TAG`) | Webサーバー | PHPランタイム | リンク方式 / ベースイメージ |
| :--- | :--- | :--- | :--- |
| `frankenphp-glibc` | FrankenPHP (Go) | 公式 PHP (C) | `dunglas/frankenphp:1-bookworm` (glibc) |
| `php-rust-glibc` | Raddy (Rust) | `francescotinti/php-rust` | `debian:bookworm-slim` (glibc) |
| `php-rust-musl` | Raddy (Rust) | `francescotinti/php-rust` | `busybox:musl` (static) |
| `buzzs-glibc` | Raddy (Rust) | `davidbuzz/buzzs-rust-php-project` | `debian:bookworm-slim` (glibc) |
| `buzzs-musl` | Raddy (Rust) | `davidbuzz/buzzs-rust-php-project` | `busybox:musl` (static) |

## 自動化ワークフロー

1. `.github/workflows/build-and-push.yml`: 全 5 パターンの Docker イメージを並列ビルドし、GHCR（および Secrets 設定時は Docker Hub）へ自動プッシュします。
2. `.github/workflows/benchmark.yml`: ビルド完了後、5 パターンのベンチマーク（`oha` + `cgroup v2`）を実行し、`results/report.md` と `results/benchmark_charts.png` を生成します。
