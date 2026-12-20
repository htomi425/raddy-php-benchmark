# raddy-php-benchmark

[English](README.en.md)

Raddy に Rust 製の PHP ランタイムを組み込んだ構成を、単体サーバーや FrankenPHP と比較します。既定では 9 イメージから 14 構成を起動し、7 シナリオを計測します。

## 比較対象

| 構成 | タグ | 構成数 |
| --- | --- | ---: |
| FrankenPHP 公式 PHP | `frankenphp-glibc`、`frankenphp-worker-glibc` | 2 |
| php-rust 単体 | `php-rust-{glibc,musl}` | 2 |
| FerricPHP 単体 | `buzzs-{glibc,musl}`、`buzzs-worker-{glibc,musl}` | 4 |
| Raddy + FerricPHP | `raddy-buzzs-{glibc,musl}`、`raddy-buzzs-worker-{glibc,musl}` | 4 |
| Raddy + php-rust | `raddy-php-rust-{glibc,musl}` | 2 |

`{glibc,musl}` はそれぞれ 2 タグを表します。Worker は同じイメージの起動設定で切り替えます。条件とシナリオは [計測スクリプト](run_bench_and_report.sh) で確認できます。

## 計測結果の確認

1. [イメージのビルド](.github/workflows/build-and-push.yml) に成功すると、[ベンチマーク](.github/workflows/benchmark.yml) が実行されます。手動実行ではタグやシナリオを絞れます。
2. [Actions の実行一覧](https://github.com/htomi425/raddy-php-benchmark/actions/workflows/benchmark.yml) で対象の実行を開くと、Summary にレポートが表示されます。Artifacts の `benchmark-results` にレポート、グラフ、oha の JSON、cgroup や MySQL の計測値が入ります。
3. 実行間のイメージを比較するには、成果物の `images.tsv` で `platform` と `image_id` を確認します。アプリと MySQL は実際のコンテナのイメージ、oha は終了時点でローカルにある Compose 指定のイメージです。取得できなかった行は警告を出して省略します。ローカルビルドでは `repo_digests` が空になることがあります。

GitHub CLI で実行 ID を指定して取得する例です。実行 ID は Actions の URL の `/runs/` の後にある数字です。

```bash
gh run download "$RUN_ID" --name benchmark-results --dir "bench-$RUN_ID"
```

計測ジョブはブランチへ直接 push しません。リポジトリの `results/` は過去のスナップショットです。更新する場合は実行番号と対象条件を確認し、取得した `report.md` と `benchmark_charts.png` を PR で反映してください。

### HTTP 200 の比較条件

HTTP 200/s は HTTP 200 件数を実測秒数で割った値です。非200・エラー・打切のある行と、正常な応答がない行は、順位・基準比・グラフの HTTP 200/s と p99 から除外します。基準行が対象外ならその表の比率も表示しません。

全件 HTTP 200 でも、固定長の応答では oha の `summary.totalData` が「件数 × 1件の本文バイト数」に一致するか確認します。受信量が不明または不一致なら表に理由を残し、比較から除外します。対象は CPU と spike（各 99 B）、POST（93 B）、large（68,581 B）、static（15,947 B）です。応答や POST 入力を変える場合は [期待値](oha_metrics.py) も確認してください。

この検査では同じ長さの誤応答や、過不足が相殺された誤応答は検出できません。DB と DB 読み書きは本文長が変わるため、この検査の対象外です。
