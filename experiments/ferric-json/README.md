# FerricPHP の JSON 変換を手元で比較する

`/large.php` の配列生成やハッシュ計算、PHP のフラグ、Worker 数を共通にして、JSON 変換だけを変更した 3 つの実行ファイルを比較します。16 KiB 付近と、Rust のプロファイル誘導最適化（PGO）を調べる組み合わせも選べます。手動実験用です。既定の Docker ビルド、GitHub Actions、公開イメージ、ランキングには追加しません。

| 実行ファイル | JSON 変換 |
| --- | --- |
| `stock` | 上流のまま |
| `tuned` | `01-encode.patch` を適用し、簡易変換の二度手間と UTF-8 の事前走査を減らす |
| `blocks` | さらに `02-blocks.patch` を適用し、長い文字列のエスケープ候補を 32 バイトずつ調べる |
| `bound`（任意） | `blocks` に `03-bound.patch` を足し、配列のキー・区切り・入れ子を含む最小バイト数を調べる |

ここでの `stock` は FerricPHP の JSON 変換が未変更という意味です。Raddy への組み込み部分は、ビルド時のチェックアウトにある `raddy-php-embed` を全版で使います。たとえば [#13](https://github.com/htomi425/raddy-php-benchmark/pull/13) の取り込み後は `stock` にも CGI ヘッダーの探索変更が入ります。別のコミットで測った `stock` 同士を同じ基準として扱わず、同じビルド一式の中で比較してください。

## 実行方法

Linux の glibc、x86-64-v3 対応 CPU、Rust の nightly-2026-11-25、Git、GNU coreutils・sed・binutils、C/C++ のビルド環境、CMake、pkg-config、OpenSSL・Oniguruma の開発ファイルが必要です。測定には Python 3.10 以上、taskset と oha 1.17.0 を使います。リポジトリ直下で実行してください。

```bash
rustup toolchain install nightly-2026-11-25 --profile minimal
exp=experiments/ferric-json
out="$(mktemp -d)/build"
python3 -B -m unittest discover -s "$exp"
CARGO_BUILD_JOBS=2 bash "$exp/build.sh" "$out"
(cd "$out" && sha256sum -c SHA256SUMS)
python3 -B "$exp/bench.py" "$out" --smoke
python3 -B "$exp/bench.py" "$out"
```

- `build.sh` にはまだ存在しない出力先を渡します。別のディレクトリに [FerricPHP](https://github.com/FerricPHP/FerricPHP/tree/eeb64f973595117486a34a29a240dabb96ec149a) と [Raddy](https://github.com/fokx/raddy/tree/b5fd5dfcfe167db7d9dda7bdaa33df2dd5846cf6) を取得します。埋め込み側は手元の `raddy-php-embed` のコードをコピーします。各条件で `php-json` と `php-ext-json` のライブラリテストを実行します。
- 依存関係の解決は 1 回だけです。次回は `bash "$exp/build.sh" "$out2" "$out/Cargo.lock"` として同じロックファイルを指定できます。未指定の場合、取得日によってバージョンが変わります。ビルドは release、fat LTO、codegen-units=1 です。
- `--smoke` は各条件 1 回で動作だけを確認します。既定の本測定では実行順の全 6 通りを使い、試行ごとにサーバーを再起動します。73 件（16,325 バイト）と 300 件（68,581 バイト）を、元の英数文字列と、接頭辞のバイト数をそろえた日本語で測ります。元の `public/` は変更しません。
- 既定の glibc Worker 設定でループバックだけを使い、アプリと oha を使用可能な先頭 2 論理 CPU に 1 つずつ固定します。1 CPU だけなら競合します。サーバーは 4 Worker。各試行で同時 30 接続・2 秒の予熱後、同時 100 接続で 73 件は 5 秒、300 件は 7 秒測定し、未完了のリクエストを待ちます。ホストが空いているときに測ってください。
- 各試行の開始前と終了後に、応答本文全体の長さと SHA-256 を既知の期待値と照合します。予熱・測定中はステータス、エラー、総バイト数を照合し、不一致時は集計を止めます。測定時の全リクエストを内容まで検証するものではありません。出力先の `results-*/` に oha JSON とサーバーログが残ります。
- 集計は同じ巡の標準版に対する変化率の中央値です。HTTP 200/秒は成功件数を経過秒数で割り、大きいほど高性能です。p99 は小さいほど短い応答です。クライアントが完了のたびに次を送るため、各条件でリクエストの到着頻度が変わります。

実行するのは信頼できる環境で自分がビルドしたものに限ってください。測定前に `SHA256SUMS` とロックファイル・各バイナリを照合し、ビルド後の取り違えや破損を検出します。ハッシュ一覧自体の入手元の保証はできません。

## 16 KiB 境界の追加実験

境界を比較するには、上のビルドコマンドの代わりに次のように実行します。4 本すべて作るため、同じ出力先で既定の比較もできます。

```bash
out="$(mktemp -d)/build"
CARGO_BUILD_JOBS=2 bash "$exp/build.sh" --boundary "$out"
python3 -B "$exp/bench.py" "$out" --boundary --smoke
python3 -B "$exp/bench.py" "$out" --boundary
```

- `stock`、`blocks`、`bound` で全 6 順、73 件と 300 件に加え 74 件（16,549 バイト、5 秒）を計測します。比較は `blocks` 対 `stock` と、追加分を分離するための `bound` 対 `blocks` です。
- `bound` は文字列だけでは判定できない場合、短い配列のキーや区切りを含めたバイト数の下限を求めます。残り最大 128 行、各配列 16 要素以内、深さ 2、合計 1,536 値までに制限します。大部分が小さな値の場合や 16 KiB を下回る場合には、調べるコストだけが増える可能性があります。

## PGO の効果を分けて測る

`--pgo` は標準と 01＋02 のそれぞれについて、学習用バイナリから得た実行頻度を Rust の最適化に使います。学習時は専用の PHP ファイルだけを配信します。`--boundary` とは別の出力先を使ってください。Linux glibc の x86_64 用です。

```bash
rustup component add llvm-tools --toolchain nightly-2026-11-25
exp=experiments/ferric-json
out="$(mktemp -d)/build"
CARGO_BUILD_JOBS=2 bash "$exp/build.sh" --pgo "$out"
(cd "$out" && sha256sum -c SHA256SUMS)
python3 -B "$exp/bench.py" "$out" --pgo --smoke
python3 -B "$exp/bench.py" "$out" --pgo
```

PGO の学習からやり直すときは、リポジトリのコミットとツールチェーンをそろえ、最初の出力先にある `Cargo.lock` を渡します。下記は先ほどの `$out` を残したまま、別の出力先で再実行する例です。学習に使った件数と応答の記録も比較します。

```bash
out2="$(mktemp -d)/build"
CARGO_BUILD_JOBS=2 bash "$exp/build.sh" --pgo "$out2" "$out/Cargo.lock"
(cd "$out2" && sha256sum -c SHA256SUMS)
cmp "$out/Cargo.lock" "$out2/Cargo.lock"
cmp "$out/gen.train.json" "$out2/gen.train.json"
cmp "$out/genblocks.train.json" "$out2/genblocks.train.json"
python3 -B "$exp/bench.py" "$out2" --pgo --smoke
python3 -B "$exp/bench.py" "$out2" --pgo
```

| JSON 変換 | PGO なし | 学習専用 | PGO あり |
| --- | --- | --- | --- |
| 標準 | `stock` | `gen` | `optimized` |
| 01＋02 | `blocks` | `genblocks` | `optimizedblocks` |

- 同じ Cargo.lock とターゲットで 6 回ビルドします。ビルド時から Python、oha、taskset が必要です。出力先に新しく用意した Cargo の作業領域はビルドごとに解放し、実行ファイル・学習記録・プロファイルは残します。
- 学習用バイナリのリンク時には、すでに作ったバイナリとプロファイルに加えて、大きな一時ファイルも置きます。検証時は学習用のビルド 1 回で `cargo clean` が約 830 MiB の削除を報告しました。ツールチェーンや Cargo のキャッシュとは別に、出力先に 2 GiB 以上の空きを見込むと余裕を取れます。必要量は環境で変わります。
- 上の `mktemp -d` は一時ディレクトリを使います。メモリ上のファイルシステム（tmpfs）では、ビルド用ファイルもコンパイラと同じメモリ枠を消費する場合があります。検証時はほかの成果物を tmpfs に残した状態で 8 GiB のメモリ上限に達し、コンパイラが終了しました。必要に応じて `mktemp` の実行前に `TMPDIR` を空き容量のあるディスク上のディレクトリに設定してください。
- 学習はソート 7,500 件、注文の POST 7,500 件、商品一覧の 4 サイズで合計 12,000 件です。各処理の前後に HTTP ステータスと本文ハッシュを検査し、送信件数と総受信量を照合します。`gen.train.json` と `genblocks.train.json` の内容を一致させます。実行頻度にはスケジューリングなどの違いがあるためプロファイルのバイナリは毎回変わり得ます。
- 標準と 01＋02 に対して別々のプロファイルを作り、コンパイラと同じツールチェーンの llvm-profdata を使います。学習用バイナリは性能比較に含めません。4 本の評価用バイナリには `--target x86_64-unknown-linux-gnu` を共通で指定します。通常の実験とは別に、同じ PGO 用出力先の中で比較してください。
- 測定は既定と同じ英数・日本語の 73 件と 300 件です。4 本 × 4 条件 × 8 巡で合計 128 試行。各条件で各版が 1〜4 番目にそれぞれ 2 回、順序を区別した隣接ペアもそれぞれ 2 回現れます。PGO の効果は `optimized` 対 `stock` と `optimizedblocks` 対 `blocks`、両方の効果は `optimizedblocks` 対 `stock` で確認できます。

## 同じレートで p99 を比べる

同時接続数を固定する `bench.py` では、速い版ほど多くのリクエストを処理します。送信レートをそろえて比較するには、上の `build.sh --pgo` で用意した 4 本と oha 1.17.0 を使い、リポジトリのルートで次を実行します。既定のベンチマークと CI には含まれません。

```bash
python3 -B "$exp/pace.py" "$out" --rates 2200 --smoke
python3 -B "$exp/pace.py" "$out" --rates 2200 2600 3000 3400
```

- 数値はプロセス全体の目標件数/秒です。300 件の英数・日本語それぞれで 4 本を 8 巡し、各試行で起動と予熱をやり直します。測定は同時接続 100、`-q 目標値 -n 目標値×30 --latency-correction`。1 レートあたり 64 試行で約 35 分以上かかります。まず低い値で試してください。
- 全件が完了するまで待つため、飽和すると 30 秒を超えます。HTTP 200/秒は完了件数を実際の経過時間で割った値です。p99 は [oha が送信待ちのキューに入れる時刻](https://github.com/hatoo/oha/blob/4098f122720cd293239607f9157135123cec89c5/src/client.rs#L1449-L1458) からの遅延で、負荷生成側が予定時刻に起きられなかった分は含みません。
- `$out/pace-*/` に実行順・CPU・ハッシュを含む `plan.json` と試行別の生 JSON を保存します。前後に本文全体を照合し、負荷中は HTTP 200 件数、エラー、合計受信量を確認します。件数不足、エラー、タイムアウト、本文の不一致があれば測定を中止します。
- 本測定の全試行が成功すると `summary.json` に処理量と p99 の中央値、p99 の最大値、p99 が 100 ms 以下だった試行数を出力します。p99 は各試行で算出し、全試行の応答をまとめた分位点とは区別します。`--smoke` は目標 1 秒分を 1 巡して動作だけを確認します。

### 計測を中断した場合

同じマシンで同じオプションを使い、前回の開始時に表示された結果ディレクトリを `--resume` に指定できます。再開先は新しいディレクトリです。

```bash
python3 -B "$exp/pace.py" "$out" --rates 2200 2600 3000 3400 --resume "$out/pace-XXXXXXXX"
```

同じ巡・レート・言語の 4 本がすべて終了し、終了後の本文照合まで通ると `checkpoint.json` を更新します。中断時に 4 本そろっていない組は丸ごと測り直します。チェックポイントが一つもない場合は通常どおり最初から実行してください。

再開時はビルド、計測コード、PHP、設定、oha、CPU 番号、実行順を含む計画と、検査済みの各 JSON の SHA-256 を照合し、件数と受信量も再検査します。自分で取得した結果を使用してください。時間帯やホストの負荷は変化するため、結果を共有するときは `checkpoint.json` の `reused`（再利用した試行数）と `previous`（直前のディレクトリ名）も添えてください。

### HTTP の開始前にどれだけ待ったかを調べる

`--timings` は oha 1.17.0 の各リクエストの記録を使い、同じ応答の p99 を 3 通りの起点から求めます。手元の実験専用で、Python の標準モジュール sqlite3 が必要です。

```bash
python3 -B "$exp/pace.py" "$out" --rates 1800 --timings --smoke
python3 -B "$exp/pace.py" "$out" --rates 1800 3000 --timings
```

| `timings.json` の項目 | 起点と読み方 |
| --- | --- |
| `http_p99_ns` | oha が HTTP 処理を開始した時刻。接続処理を含み得ます。 |
| `queue_p99_ns` | キューへの投入時刻。通常の `summary.json` の元になる oha の補正済み p99 と照合します。 |
| `scheduled_p99_ns` | 一定間隔で送る予定だった時刻。負荷側がキューに入れる前に遅れた分も含む下限・上限です。 |
| `scheduled_p99_le_100ms` | 上限が 100 ms 以下なら true、下限も 100 ms 超なら false、範囲が境界をまたげば null です。 |
| `late_100ms`、`late_before_http_100ms` | 予定から完了までに 100 ms を超えた件数と、そのうち HTTP 開始時点ですでに超えていた件数。各項目は下限・上限の組です。 |

- 数値は試行ごとに記録し、時間の単位はナノ秒です。p99 は [oha の実装](https://github.com/hatoo/oha/blob/4098f122720cd293239607f9157135123cec89c5/src/result_data.rs#L42-L51) と同じく、昇順で 0 から数えた `floor(0.99 × 件数)` 番目を使います。別々の p99 の差から個々の待ち時間は求められません。
- [負荷生成のループ](https://github.com/hatoo/oha/blob/4098f122720cd293239607f9157135123cec89c5/src/client.rs#L1444-L1459) の開始時刻は [SQLite に記録](https://github.com/hatoo/oha/blob/4098f122720cd293239607f9157135123cec89c5/src/db.rs#L26-L53) されません。ループの開始は oha の計測開始から最初のキュー投入（`first_queue_ns`）までの間です。投入順に 0 番目から数え、各予定時刻を「ループ開始 ＋ 番号 ÷ レート」秒と置きます。両端を起点に全件で計算し、ナノ秒未満を範囲が広がる側へ丸めます。
- oha は計測終了後に SQLite へ書き込みます。各試行の結果は `*.json.gz` に保存されます。oha の JSON に追加する `requests_ns` は投入順の配列で、各行はキュー投入、HTTP 開始、完了、ステータス、本文バイト数です。先頭 3 項目は共通の計測開始からの時間です。キュー投入時刻が同一で順序を復元できない場合、時刻の矛盾、欠落、個々のステータスやサイズの異常があれば中止します。同じ長さの内容違いを確認するのは試行前後の本文照合時だけです。
- 追加の書き込み時間と容量はリクエスト数に比例します。`--resume` は同じバージョンの計測コードで `--timings` の有無もそろえて使ってください。再開時にも圧縮したファイルのハッシュを照合して各時刻を再検査します。短い動作確認でも `timings.json` を生成します。

## 変更の範囲と制約

FerricPHP の簡易変換が配列要素の出力後などに 16 KiB を超えると、通常変換が最初からやり直します。試作は 32 要素以上のリストについて 4 件目と 16 件目までの出力から超過を予想します。予想だけでは切り替えません。残りの最大 128 件と各子配列の先頭最大 16 フィールドから、一部の文字列だけで残り容量を超えると確定した場合に限り早く戻ります。16 KiB の判定や通常経路のメモリ制限は維持します。境界を少し超える場合には二度手間が残ります。

UTF-8 を確認済みの文字列を使えるフラグのときだけ、通常変換の事前走査をやめて使用時に検証します。32 バイト単位の判定は有効な UTF-8 の文字列を直接書ける場合に使います。制御文字・引用符・バックスラッシュ・スラッシュ・0xE2（U+2028 と U+2029 を含む先頭バイト）の候補があれば元の処理に任せます。テストは出力サイズ境界、無効な UTF-8、特殊文字や末尾の判定を含みます。全入力、メモリ制限付近、musl での互換性は未確認です。

差分は FerricPHP のソースに対する実験です。元の著作権表示・ライセンスは [LICENSE-FerricPHP](LICENSE-FerricPHP) を参照してください。
