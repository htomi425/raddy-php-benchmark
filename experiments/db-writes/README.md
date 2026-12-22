# db_rw のリクエスト数と、値が変わった行数を比べる

`/db_rw.php` はトランザクション内で 20 行を読み、先頭の 1 行に `CURRENT_TIMESTAMP` を設定してコミットします。`updated_at` は秒単位なので、同じ秒に同じ行を再度更新すると、SQL が成功しても値が変わらない場合があります。

この手動実験では、同じ MySQL に対して Raddy の glibc 版の Worker で次の 2 条件を比較します。両方とも 1,000 行の初期データに同じ `touch_count BIGINT UNSIGNED NOT NULL DEFAULT 0` 列を追加します。

| 条件 | UPDATE | 確認すること |
| --- | --- | --- |
| `timestamp` | 元の PHP のまま時刻を設定 | 行の値が変わった件数と HTTP 200 の件数の差 |
| `counter` | 同じ文でさらに `touch_count = touch_count + 1` | HTTP 200 ごとに 1 行の値が変わり、増分の合計が一致するか |

アプリのファイルと初期化 SQL は一時ディレクトリに生成します。通常のベンチマーク、CI、ランキング、公開イメージには変更を加えません。

## 実行する

Linux、Python 3.10 以上、ローカルの Docker Engine、`!reset` が使える Docker Compose v2（確認環境は v2.40.3）を使います。リポジトリと一時ディレクトリを Docker にマウントできる環境で、リポジトリ直下から実行してください。イメージは事前に取得します。

```bash
docker pull ghcr.io/htomi425/raddy-php:raddy-ferric-glibc
docker pull ghcr.io/hatoo/oha:latest
docker pull mysql:8.4
python3 -B -m unittest discover -s experiments/db-writes -q
python3 -B experiments/db-writes/compare.py ./writes-01
```

- 出力先には存在しないディレクトリを指定します。既定は `--pairs 4 --seconds 15` で、両条件を 1 回ずつ測るペアを 4 回、計 8 試行です。偶数ペアを指定してください。奇数番目のペアでは時刻更新を先に、偶数番目ではカウンター加算を先に測ります。1 試行は 1〜90 秒です。
- 各試行でアプリを作り直し、2 秒間のウォームアップの後、oha で同時接続 100 の負荷をかけます。終了時は処理中のリクエストを待ちます。MySQL は同じプロジェクト内で起動したままにし、計測の前後の差を取ります。
- CPU の既定は `CPUSET_APP=0,1 CPUSET_MYSQL=2 CPUSET_BENCH=3` です。利用可能な CPU 番号に合わせて指定できます。別のレジストリから取得済みのイメージを使う場合は、`REGISTRY_PREFIX` にタグを除いたリポジトリ名を指定します。測定中はイメージのタグを更新せず、他の負荷を止めてください。
- アプリのファイル記述子の上限は標準の Compose 設定と同じ 65,535 です。rootless Docker などでホスト側の上限がこれより低い場合は、たとえば `WRITE_NOFILE=16384` のように指定できます。両条件に同じ値が適用されます。
- 例として CPU 0〜2 で動作だけを確認するには、次を使います。

```bash
CPUSET_APP=0 CPUSET_MYSQL=2 CPUSET_BENCH=1 \
  python3 -B experiments/db-writes/compare.py ./writes-smoke --pairs 2 --seconds 2
```

プロジェクト名は実行ごとに別の値を生成します。固定コンテナ名とホストへのポート公開を解除し、MySQL のデータは専用の tmpfs（上限 2 GiB）に置きます。終了時にはこのプロジェクトに対してだけ `docker compose down` を実行します。強制終了でリソースが残った場合は、`plan.json` にあるプロジェクト名を確認してください。

## 結果を読む

`plan.json` と `finished.json` には開始時と終了時のイメージ ID、CPU 割り当て、ファイル記述子の上限、実行条件を記録します。各試行の JSON に oha の出力と DB の計測前後の値を保存し、全試行に成功すると `summary.csv` に 1 試行 1 行で書き出します。以下で Docker を使わずに保存済みの JSON を再検査し、条件ごとの中央値を表示できます。

```bash
python3 -B experiments/db-writes/compare.py ./writes-01 --replay
```

- `http_per_sec` は HTTP 200 件数を oha の実測秒数で割った値です。`changed_per_sec` は `Innodb_rows_updated` の増分を同じ秒数で割った値です。`p99_ms` は各試行における応答時間の 99 パーセンタイルです。
- 非 200、通信エラー、期限切れ、`Com_update` または `Com_commit` の増分と HTTP 200 件数の不一致は失敗として扱います。`counter` では `SUM(touch_count)` の増分も行変更数も HTTP 200 件数と一致することを確認します。`timestamp` ではカウンターが増えないことを確認します。
- HTTP 本文の全件検査は行いません。カウンターの加算には追加の演算も含まれます。変更行数は物理書き込み回数を示しません。tmpfs は揮発性なので、この結果から永続ストレージでの耐久性や書き込み性能は判断できません。
