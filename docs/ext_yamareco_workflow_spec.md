# 他者ヤマレコCSV 山行記録追加 運用マニュアル兼システム仕様書

## 1. 概要と目的
本仕様書は、`hiro-san` 以外のメンバー（`silverboy`, `ショウタン` および将来追加されるメンバー）のヤマレコCSVデータから、検索用JSONを更新するための軽量ワークフローを定義する。

* **メインフローとの違い**: 他者データは検索画面（`logs/index.html`）からヤマレコ本番ページへ直接外部リンクする仕様のため、**`_posts/` へのMDファイル生成・AIによる文章要約・署名除去・写真や地図の手動転記は一切行わない。**
* **既存JSONスキーマとの完全互換**: 既存の `data/SBrecords.json` と同一の11項目・キー順序・データ型（すべて文字列型）で出力する。
* **拡張性**: スクリプト冒頭の設定辞書（`MEMBERS_CONFIG`）に定義を追加するだけで、4人目以降のメンバーにもそのまま対応できる設計とする。

---

## 2. メンバー別ファイル管理構成（`data/` フォルダ統一）
作業用Excel・蓄積正本Excel・本番JSON・バックアップファイルは、すべてメインフローと同様に **`data/` フォルダ直下** に配置する。

| メンバー識別子 | 表示名 | 作業用Excel（入力） | 蓄積正本Excel | 本番JSON（出力） | MD出力 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `sb` | silverboy | `data/SB_recordsyyyymmdd.xlsx` | `data/SB_records.xlsx` | `data/SBrecords.json` | **なし** |
| `st` | ショウタン | `data/ST_recordsyyyymmdd.xlsx` | `data/ST_records.xlsx` | `data/STrecords.json` | **なし** |
| *(追加時)* | *(任意)* | `data/<ID>_recordsyyyymmdd.xlsx` | `data/<ID>_records.xlsx` | `data/<ID>records.json` | **なし** |

* **バックアップファイル命名規則**: 正本Excel上書き前に `data/<ID>_records.backup_YYYYMMDD_HHMMSS.xlsx` を自動生成する。

---

## 3. 業務フロー（全3工程）

### 工程1：ヤマレコCSV取得・作業用Excel作成（手動）
1. 対象メンバーのヤマレコ山行記録CSVをダウンロードする。
2. ExcelまたはGoogleスプレッドシートで開き、`data/` フォルダ直下に作業用Excel（例：`data/SB_records20261210.xlsx`）として保存する。

### 工程2：項目変換・重複確認・正本マージ（Python自動）
汎用スクリプト（`scripts/process_ext_records.py`）を実行し、以下の処理を自動で行う。

#### 2-1. 項目変換および自動生成ルール（全11項目・既存JSON完全互換）
作業用Excelから対象列を抽出し、既存JSONと同じ以下の11項目・順序・文字列型へ変換する（CSVの `天気`・`コースタイム`・`コース状況` 列はJSON出力対象外とする。ただし正本Excelに既存列がある場合は既存Excelの列構成に合わせる）。

| 順序 | 変換後キー | 取得元・算出ルール | 型・クレンジング仕様 |
| :--- | :--- | :--- | :--- |
| 1 | `date_s` | CSV「日程」 | 文字列（`YYYY-MM-DD` 形式に統一） |
| 2 | `date_e` | CSV「終了日」または `date_s` | 文字列（CSVに終了日列がなければ `date_s` と同値を設定） |
| 3 | `duration` | `date_s` と `date_e` から算出 | 文字列（`(date_e - date_s).days + 1` を文字列化。日帰りなら `"1"`） |
| 4 | `record_id` | **`yamareco_url` から自動抽出** | **文字列**（URL内の `detail-(\d+)\.html` から数字部分を抽出） |
| 5 | `title` | CSV「場所」 | 文字列（前後空白除去） |
| 6 | `area` | CSV「エリア」 | 文字列（前後空白除去） |
| 7 | `genre` | CSV「ジャンル」 | 文字列（前後空白除去） |
| 8 | `members` | CSV「メンバー」 | 文字列（欠損時は空文字 `""`） |
| 9 | `summary` | CSV「感想」 | 文字列（欠損時は空文字 `""`。署名除去や文字数制限なし） |
| 10 | `sm2` | **`summary` の値をそのままコピー** | 文字列（AI要約は行わず `summary` と同一文字列を格納） |
| 11 | `yamareco_url` | CSV「記録ページのURL」 | 文字列（前後空白除去） |

#### 2-2. 初回正本Excelの自動初期化（フォールバック）
* 対象メンバーの蓄積正本Excel（例：`data/ST_records.xlsx`）が存在せず、既存の本番JSON（例：`data/STrecords.json`）のみが存在する場合、初回実行時に既存JSONを読み込んで正本Excelを自動生成してからマージ処理を行う。

#### 2-3. 重複確認と降順マージ
1. 正本Excelの既存データと **`record_id`**（抽出不可時は `yamareco_url`）をキーにして突合し、既に登録済みのレコードを除外する。
2. **新規レコードのみ**を抽出し、`date_s` の降順（新しい日付が上）にソートする。
3. 実行前の正本Excelのバックアップを `data/` 配下に作成した上で、新規レコードを先頭へ結合し、正本Excelを上書き保存する。

### 工程3：本番JSON更新・動作確認（Python自動＋手動確認）
1. 更新された蓄積正本Excelの全データを読み込み、対象メンバーの本番JSON（例：`data/SBrecords.json`）を全件再出力する（UTF-8・インデント2スペース・`ensure_ascii=False`・全値文字列型）。
2. コンソールに出力される処理サマリー（新規追加件数・重複スキップ件数・更新後の総件数）を確認する。
3. ローカル環境（`bundle exec jekyll serve`）で山行検索ページ（`/logs/`）を開き、対象メンバーの件数増加・フィルタ絞り込み・外部リンク動作を確認後、GitHubへプッシュする。

---

## 4. 新規メンバー追加時の手順（4人目以降）
新しいメンバー（例：識別子 `xx`）を追加する場合は、以下の2箇所を更新するだけで運用を開始できる。

1. **`scripts/process_ext_records.py` の `MEMBERS_CONFIG` に設定を追加**:
   * 識別子 `xx` に対応する正本Excel（`data/XX_records.xlsx`）および出力JSON（`data/XXrecords.json`）のパスを登録する。
2. **検索画面（`logs/index.html`）の更新**:
   * 対象データのチェックボックスにメンバーを追加し、JSの `Promise.all` 読み込み配列に `data/XXrecords.json` を追加する。
