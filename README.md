# hiro-san 山歩きサイト V5

## 概要

個人の山行記録サイト。

GitHub Pages + Jekyll で運用する。

## 基本方針

- GitHub Pages標準環境で動作
- プラグイン非依存
- データ駆動型設計
- 検索機能重視

## ローカルでの表示確認（Windows）

### 初回設定

RubyInstaller の Ruby+Devkit をインストールする。MSYS2 の開発ツールがまだの場合は、PowerShell で次を一度実行する。

```powershell
ridk install 3
```

プロジェクトのフォルダーで、Jekyll などの依存パッケージをインストールする。

```powershell
ridk exec bundle install
```

### サイトの起動

```powershell
ridk exec bundle exec jekyll serve
```

PC のブラウザーで `http://localhost:4000/yama-reco/` を開く。停止するには、起動した PowerShell で `Ctrl+C` を押す。

スマートフォンで確認する場合は、PC とスマートフォンを同じ Wi-Fi に接続し、次のように起動する。

```powershell
ridk exec bundle exec jekyll serve --host 0.0.0.0
```

`ipconfig` でPCのIPv4アドレスを調べ、スマートフォンで `http://<PCのIPv4アドレス>:4000/yama-reco/` を開く。ファイアウォールの確認が表示された場合は、プライベートネットワークでのアクセスを許可する。確認後は `Ctrl+C` でサーバーを停止する。

## 開発方針

本プロジェクトは設計優先で開発を行う。

既存V5アーキテクチャの範囲で実装すること。

仕様変更が必要な場合は実装を行わず、

- 変更理由
- メリット
- デメリット
- 影響範囲

を整理した上で提案を行うこと。

## ディレクトリ構成

フォルダー・ファイルの役割を含む一覧は、[docs/ディレクトリ構成.md](docs/ディレクトリ構成.md) を参照してください。

## 仕様書

詳細は以下を参照。

- [docs/システム仕様書.md](docs/システム仕様書.md) - 現行サイト全体の構成・データの流れ・ページ機能
- [docs/ディレクトリ構成.md](docs/ディレクトリ構成.md) - Git管理対象のフォルダー・ファイル一覧
- [docs/管理・運営マニュアル.md](docs/管理・運営マニュアル.md) - 最新の山行記録追加・復旧手順
- [docs/データ作成仕様書.md](docs/データ作成仕様書.md) - 現行データ項目・型・制限
- [docs/CSS管理台帳.md](docs/CSS管理台帳.md) - 現行CSS全22ファイル・Rev.4保守ルールの統合台帳
- [docs/制作計画書.md](docs/制作計画書.md) - Rev.4〜Rev.6の制作ロードマップ
- [docs/CODEX_RULES.md](docs/CODEX_RULES.md) - 開発・運用上のルール
- [docs/# VS Code Copilot Chat 貼り付け用プロンプト集.md](docs/%23%20VS%20Code%20Copilot%20Chat%20貼り付け用プロンプト集.md) - Copilot Chat用プロンプト

旧版の資料は [docs/archive/](docs/archive/) に保管しています。たとえば、旧データ仕様書の [DATA_SPEC_V1-rev1.md](docs/archive/DATA_SPEC_V1-rev1.md) は履歴・参考情報です。コマンドやデータ仕様に差がある場合は、上記の現行マニュアルとデータ作成仕様書を優先してください。
