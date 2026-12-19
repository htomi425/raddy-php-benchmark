# FerricPHP の JSON 変換を手元で比較する

`/large.php` の配列生成やハッシュ計算、PHP のフラグ、Worker 数を共通にして、JSON 変換だけを変更した 3 つの実行ファイルを作ります。手動実験用です。既定の Docker ビルド、GitHub Actions、公開イメージ、ランキングには追加しません。

| 実行ファイル | JSON 変換 |
| --- | --- |
| `stock` | 上流のまま |
| `tuned` | `01-encode.patch` を適用し、簡易変換の二度手間と UTF-8 の事前走査を減らす |
| `blocks` | さらに `02-blocks.patch` を適用し、長い文字列のエスケープ候補を 32 バイトずつ調べる |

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
- `--smoke` は各条件 1 回で動作だけを確認します。本測定では実行順の全 6 通りを使い、試行ごとにサーバーを再起動します。73 件（16,325 バイト）と 300 件（68,581 バイト）を、元の英数文字列と、接頭辞のバイト数をそろえた日本語で測ります。元の `public/` は変更しません。
- 既定の glibc Worker 設定でループバックだけを使い、アプリと oha を使用可能な先頭 2 論理 CPU に 1 つずつ固定します。1 CPU だけなら競合します。サーバーは 4 Worker。各試行で同時 30 接続・2 秒の予熱後、同時 100 接続で 73 件は 5 秒、300 件は 7 秒測定し、未完了のリクエストを待ちます。ホストが空いているときに測ってください。
- 開始前と終了後に独立して生成した期待本文をバイト単位で照合します。予熱・測定中はステータス、エラー、総バイト数を照合し、不一致時は集計を止めます。測定時の全リクエストを内容まで検証するものではありません。出力先の `results-*/` に oha JSON とサーバーログが残ります。
- 集計は同じ巡の標準版に対する変化率の中央値です。HTTP 200/秒は成功件数を経過秒数で割り、大きいほど高性能です。p99 は小さいほど短い応答です。クライアントが完了のたびに次を送るため、各条件でリクエストの到着頻度が変わります。

## 変更の範囲と制約

FerricPHP の簡易変換が配列要素の出力後などに 16 KiB を超えると、通常変換が最初からやり直します。試作は 32 要素以上のリストについて 4 件目と 16 件目までの出力から超過を予想します。予想だけでは切り替えません。残りの最大 128 件と各子配列の先頭最大 16 フィールドから、一部の文字列だけで残り容量を超えると確定した場合に限り早く戻ります。16 KiB の判定や通常経路のメモリ制限は維持します。境界を少し超える場合には二度手間が残ります。

UTF-8 を確認済みの文字列を使えるフラグのときだけ、通常変換の事前走査をやめて使用時に検証します。32 バイト単位の判定は有効な UTF-8 の文字列を直接書ける場合に使います。制御文字・引用符・バックスラッシュ・スラッシュ・0xE2（U+2028 と U+2029 を含む先頭バイト）の候補があれば元の処理に任せます。テストは出力サイズ境界、無効な UTF-8、特殊文字や末尾の判定を含みます。全入力、メモリ制限付近、musl での互換性は未確認です。

差分は FerricPHP のソースに対する実験です。元の著作権表示・ライセンスは [LICENSE-FerricPHP](LICENSE-FerricPHP) を参照してください。
