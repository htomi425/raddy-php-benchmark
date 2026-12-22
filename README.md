# raddy-php-benchmark

[English](README.en.md)

Raddy に Rust 製の PHP ランタイムを組み込んだ構成を、単体サーバーや FrankenPHP と比較します。既定では 9 イメージから 14 構成を起動し、7 シナリオを計測します。

## 比較対象

| 構成 | タグ | 構成数 |
| --- | --- | ---: |
| FrankenPHP 公式 PHP | `frankenphp-glibc`、`frankenphp-worker-glibc` | 2 |
| php-rust 単体 | `php-rust-{glibc,musl}` | 2 |
| FerricPHP 単体 | `ferric-{glibc,musl}`、`ferric-worker-{glibc,musl}` | 4 |
| Raddy + FerricPHP | `raddy-ferric-{glibc,musl}`、`raddy-ferric-worker-{glibc,musl}` | 4 |
| Raddy + php-rust | `raddy-php-rust-{glibc,musl}` | 2 |

`{glibc,musl}` はそれぞれ 2 タグを表します。Worker は同じイメージの起動設定で切り替えます。条件とシナリオは [計測スクリプト](run_bench_and_report.sh) で確認できます。

### 公開コンテナイメージ

ビルド済みイメージは以下のレジストリで公開しています。

- GHCR: `ghcr.io/htomi425/raddy-php:<tag>`（[GitHub Container Registry](https://github.com/htomi425/raddy-php-benchmark/pkgs/container/raddy-php)）
- Docker Hub: `htomi425/raddy-php:<tag>`（[Docker Hub](https://hub.docker.com/r/htomi425/raddy-php)）

## 計測結果の確認

最新の結果は **`results/`** に 1 セットのみ保持しており、ゲストを含め誰でもそのまま閲覧できます。生データや過去の実行は GitHub Actions の **Artifacts** にあります。

- [results/report.md](results/report.md) — 最新フルスイートの計測レポート
- [results/benchmark_charts.png](results/benchmark_charts.png) — 比較グラフ
- [results/images.tsv](results/images.tsv) — 実行時のイメージ識別子（`platform`、`image_id`、`repo_digests`）
- [results/host_info.json](results/host_info.json) — 実行ホスト環境と Raddy Worker 設定

### 自動更新と詳細データ（Artifacts）

1. [イメージのビルド](.github/workflows/build-and-push.yml) に成功すると、[ベンチマーク](.github/workflows/benchmark.yml) が実行されます。手動実行ではタグやシナリオを絞れます。
2. `main` でのフルスイート完了時、`publish-results` ジョブが rolling branch（`chore/update-benchmark-results`）へ上記 4 ファイルを反映し、`main` 向けの PR を作成・更新します。ルールセットを維持するため、ブランチへ直接 push はしません。
3. 各シナリオの生 `oha` JSON・cgroup 統計・MySQL 計測値などの詳細データや、過去・絞り込み実行の結果は [Actions の実行一覧](https://github.com/htomi425/raddy-php-benchmark/actions/workflows/benchmark.yml) から該当実行を開き、Summary または Artifacts の `benchmark-results` を確認してください。
4. 実行間のイメージ比較には `images.tsv` の `platform` と `image_id` を使います。アプリと MySQL は実際のコンテナのイメージ、oha は終了時点でローカルにある Compose 指定のイメージです。取得できなかった行は警告を出して省略します。ローカルビルドでは `repo_digests` が空になることがあります。

GitHub CLI で実行 ID を指定して Artifacts を取得する例です。実行 ID は Actions の URL の `/runs/` の後にある数字です。

```bash
gh run download "$RUN_ID" --name benchmark-results --dir "bench-$RUN_ID"
```

### HTTP 200 の比較条件

HTTP 200/s は HTTP 200 件数を実測秒数で割った値です。非200・エラー・打切のある行と、正常な応答がない行は、順位・基準比・グラフの HTTP 200/s と p99 から除外します。基準行が対象外ならその表の比率も表示しません。

全件 HTTP 200 でも、固定長の応答では oha の `summary.totalData` が「件数 × 1件の本文バイト数」に一致するか確認します。受信量が不明または不一致なら表に理由を残し、比較から除外します。対象は CPU と spike（各 99 B）、POST（93 B）、large（68,581 B）、static（15,947 B）です。応答や POST 入力を変える場合は [期待値](oha_metrics.py) も確認してください。

この検査では同じ長さの誤応答や、過不足が相殺された誤応答は検出できません。DB と DB 読み書きは本文長が変わるため、この検査の対象外です。
