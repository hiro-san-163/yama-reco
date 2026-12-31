# 他者ヤマレコCSV取り込み 運用仕様書

## 1. 目的と適用範囲

`hiro-san` 以外の山仲間・家族などが公開したヤマレコ山行記録CSVを読み込み、メンバー別JSONへ新しい記録だけを追加します。メンバー定義は [`scripts/process_ext_records.py`](../scripts/process_ext_records.py) の `MEMBERS_CONFIG` にまとめます。

この処理は検索用JSONを更新するためのものです。個人用の山行記事作成フローとは分離し、他者データについて次の作業はしません。

- `_posts/` 用の個別山行Markdownを生成しない
- AIによる要約や署名除去をしない
- 地図URLの手動抽出・埋め込みをしない
- 写真URLや地図データを追加しない

入出力・設定マニフェスト・バックアップは `data/` に置きます。入力CSVも `data/` に配置してください。

## 2. ファイル配置

| 用途 | パス例 |
|---|---|
| ヤマレコから取得したCSV | `data/STrecords20261231.csv` |
| メンバー別の検索JSON | `data/STrecords.json` |
| 更新前のJSONバックアップ | `data/STrecords.backup_20261231_174310.json` |
| メンバー設定を検索画面へ渡すマニフェスト | `data/external_members.json` |
| 取り込みスクリプト | `scripts/process_ext_records.py` |

JSONバックアップの命名は `data/<JSONファイル名の拡張子を除いた部分>.backup_YYYYMMDD_HHMMSS.json` です。既存の [`.gitignore`](../.gitignore) の `data/*.backup_*` によりGit管理対象外になります。バックアップは復旧が終わるまでローカルに保管してください。

## 3. メンバー設定

`MEMBERS_CONFIG` の各エントリーには、少なくとも次の設定を持たせます。

| 設定 | 目的 | 例 |
|---|---|---|
| メンバーID（辞書キー） | CLIの `--member` で指定する識別子 | `st` |
| `display_name` | 検索画面の表示名 | `ショウタン` |
| `input_pattern` | `data/` 直下で自動検出するCSV名のパターン | `STrecords*.csv` |
| `json_filename` | 出力JSONのファイル名 | `STrecords.json` |
| `badge_bg_color` | 検索画面のバッジ背景色 | `rgba(140, 90, 40, 0.16)` |
| `badge_text_color` | 検索画面のバッジ文字色 | `#8b4b1a` |

現在のIDは `sb`（silverboy）と `st`（ショウタン）です。既存のExcel形式を引き続き処理するための `master` 設定もありますが、CSV取り込みではExcel正本を読み書きしません。

`external_members.json` は `MEMBERS_CONFIG` からスクリプトが生成する検索画面用マニフェストです。検索画面はこの一覧を読み、メンバーのチェックボックス、表示名、JSONファイル、バッジ配色を設定します。新しいメンバーの追加時に表示用JavaScriptの配列を別途編集する必要はありません。生成後のマニフェストもコミット対象として更新します。

## 4. CSV入力と項目変換

UTF-8（BOMあり・なし）またはCP932のCSVを読み込みます。1行を1記録として扱い、CSVの引用符付きカンマ・改行を維持します。列名はヤマレコ標準の日本語名を使い、次のJSONスキーマへ変換します。日付・空欄・前後空白だけを正規化し、本文の書き換えやAI処理はしません。

| JSONキー | CSV列・処理 |
|---|---|
| `date_s` | `日程`。`YYYY-MM-DD` へ変換し、`（日帰り）` 等の日付注記を取り除く |
| `date_e` | 日帰り記録では `date_s` と同じ日付 |
| `duration` | `(date_e - date_s).days + 1` の文字列。日帰りは `"1"` |
| `record_id` | `URL` または `記録ページのURL` の `detail-<数字>.html` から取得 |
| `title` | `場所` |
| `area` | `エリア` |
| `genre` | `ジャンル` |
| `members` | `メンバー`。欠損は `""` |
| `summary` | `感想`。元の文字列を保持 |
| `sm2` | `summary` と同じ文字列。要約生成はしない |
| `yamareco_url` | `URL` または `記録ページのURL` |

出力JSONは既存サイト仕様との互換性を保つため11キー・全値文字列です。CSVに含まれる `天気`、`コースタイム`、`コース状況およびその他の情報` などは現行の他者用検索JSONスキーマに該当キーがないため出力しません。入力値やURLから数値IDを取得できない行は、誤った重複判定を避けるため処理を中止します。

## 5. 実行手順

リポジトリルートでPowerShellを開き、CSVを `data/` に置いてから実行します。

```powershell
python scripts\process_ext_records.py --member st --input data\STrecords20261231.csv
```

`--input` を省略した場合は設定済みの `input_pattern` で `data/` 内を検索します。一致するCSVが1件の場合だけ処理し、0件または複数件ならエラーで終了します。`--input` を指定する場合も、そのファイルは `data/` 内に置いてください。

処理は次の順で進みます。

1. CSVの列、日付、URL内の数値 `record_id` を検証・変換する。
2. 既存のメンバー別JSONがあれば読み込む。存在しない場合は空配列から始める。
3. `record_id` で重複を除き、新規レコードを既存レコードに統合する。
4. `date_s` の降順に並べ、既存JSONを更新する場合は更新前にタイムスタンプ付きJSONバックアップを作る。
5. `external_members.json` を設定辞書から更新する。
6. 新規件数、重複件数、更新後の総件数、出力JSONのパスを表示する。

新規レコードが0件の再実行では、JSONを不要に書き換えずバックアップも作成しません。

## 6. 追加メンバーの登録

新しいメンバー（例：`xx`）を追加する際は、次の設定を `MEMBERS_CONFIG` に追記します。

```python
"xx": {
    "display_name": "表示名",
    "input_pattern": "XXrecords*.csv",
    "json_filename": "XXrecords.json",
    "badge_bg_color": "rgba(60, 100, 140, 0.14)",
    "badge_text_color": "#345678",
},
```

この5項目とメンバーIDを追記すればCSV取り込みに使えます。既存メンバーの `master` はレガシーExcel入力用で、新メンバーでExcel形式も使う場合だけ追加します。続けて `data/XXrecords*.csv` を配置し、上記コマンドの `--member xx` で実行します。処理が成功するとマニフェストが更新され、検索画面にも新しいデータ元が表示されます。JSONファイル名は `data/` 直下に限定してください。

## 7. 確認・復旧

- 実行結果の新規件数・重複件数・総件数を確認します。
- `data/<member JSON>` の並び順、追加行、URL、本文が正しいことを確認します。
- 既存JSONの更新時に作られたバックアップが `data/` にあることを確認します。
- 不正な列、日付、またはURLがある場合はエラーを修正して再実行します。失敗を空データとして扱って成功に見せることはしません。
- 誤更新時は、対象JSONをバックアップで復旧する前に、差分と復旧対象ファイルを確認します。

他者のJSONは検索画面用データです。`_posts/`、hiro-san用 `records_master.json`、記事生成・地図処理の各工程には混ぜません。
