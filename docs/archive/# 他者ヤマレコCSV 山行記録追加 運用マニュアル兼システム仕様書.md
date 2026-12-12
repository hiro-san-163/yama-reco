# 他者ヤマレコCSV 山行記録追加 運用マニュアル兼システム仕様書

> **旧版資料:** 本書は現行コードより前の手順を含みます。最新の工程・コマンドは[管理・運営マニュアル](../管理・運営マニュアル.md)、項目・型・制限は[データ作成仕様書](../データ作成仕様書.md)を参照してください。差異がある場合は現行文書を優先してください。

## 1. 概要と目的
本仕様書は、`hiro-san` 以外のメンバー（`silverboy`, `ショウタン` および将来追加されるメンバー）のヤマレコCSVデータから、検索用JSONを更新するための軽量ワークフローを定義する。

* **メインフローとの違い**: 他者データは検索画面（`logs/index.html`）からヤマレコ本番ページへ直接外部リンクする仕様のため、**`_posts/` へのMDファイル生成・AI要約（`sm2`）・署名除去・写真や地図の手動転記は一切行わない。**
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

### 工程2：項目名変換・`record_id`抽出・重複確認・正本マージ（Python自動）
汎用スクリプト（`scripts/process_ext_records.py`）を実行し、以下の処理を自動で行う。

#### 2-1. 項目変換および自動抽出ルール（全11項目）
CSV由来の10項目を英語キーへリネームし、さらに `yamareco_url` から `record_id` を自動抽出して付与する（既存正本Excel・既存JSONの列順に合わせる）。

| 変換後キー | 取得元・CSV項目名 | 変換・クレンジング仕様 |
| :--- | :--- | :--- |
| `record_id` | **`yamareco_url` から自動抽出** | URL内の `detail-(\d+)\.html` から数値IDを正規表現で抽出（既存データとの型・構造を一致させる）。 |
| `date_s` | 日程 | `YYYY-MM-DD` 形式の文字列に統一（スプレッドシートの日付シリアル値や `/` 区切りの揺れを吸収）。 |
| `title` | 場所 | 前後空白除去。 |
| `area` | エリア | 前後空白除去。 |
| `genre` | ジャンル | 前後空白除去。 |
| `members` | メンバー | 前後空白除去。 |
| `weather` | 天気 | 前後空白除去。 |
| `course_time` | コースタイム | 前後空白除去。 |
| `course_note` | コース状況およびその他の情報 | 欠損時は空文字 `""`（※CSV側の「及び」表記揺れも許容）。 |
| `summary` | 感想 | 欠損時は空文字 `""`（AI要約・文字数制限・署名除去は行わない）。 |
| `yamareco_url` | 記録ページのURL | 前後空白除去。 |

#### 2-2. 初回正本Excelの自動初期化（フォールバック）
* 対象メンバーの蓄積正本Excel（例：`data/ST_records.xlsx`）が存在せず、既存の本番JSON（例：`data/STrecords.json`）のみが存在する場合、初回実行時に既存JSONを読み込んで正本Excelを自動生成してからマージ処理を行う。

#### 2-3. 重複確認と降順マージ
1. 正本Excelの既存データと **`record_id`**（抽出不可のレコードがある場合は `yamareco_url`）をキーにして突合し、既に登録済みのレコードを除外する。
2. **新規レコードのみ**を抽出し、`date_s` の降順（新しい日付が上）にソートする。
3. 実行前の正本Excelのバックアップを `data/` 配下に作成した上で、新規レコードを先頭へ結合し、正本Excelを上書き保存する。

### 工程3：本番JSON更新・動作確認（Python自動＋手動確認）
1. 更新された蓄積正本Excelの全データを読み込み、対象メンバーの本番JSON（例：`data/SBrecords.json`）を全件再出力する（UTF-8・インデント整形・`ensure_ascii=False`・既存JSONのキー構造と完全一致）。
2. コンソールに出力される処理サマリー（新規追加件数・重複スキップ件数・更新後の総件数）を確認する。
3. ローカル環境（`bundle exec jekyll serve`）で山行検索ページ（`/logs/`）を開き、対象メンバーの件数増加・フィルタ絞り込み・外部リンク動作を確認後、GitHubへプッシュする。

---

## 4. 新規メンバー追加時の手順（4人目以降）
新しいメンバー（例：識別子 `xx`）を追加する場合は、以下の2箇所を更新するだけで運用を開始できる。

1. **`scripts/process_ext_records.py` の `MEMBERS_CONFIG` に設定を追加**:
   * 識別子 `xx` に対応する正本Excel（`data/XX_records.xlsx`）および出力JSON（`data/XXrecords.json`）のパスを登録する。
2. **検索画面（`logs/index.html`）の更新**:
   * 対象データのチェックボックスにメンバーを追加し、JSの `Promise.all` 読み込み配列に `data/XXrecords.json` を追加する。
