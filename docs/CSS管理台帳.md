# CSS管理台帳（現行統合版）

本書はCSS関連資料を統合した現行台帳です。設計原則と保守ルール、`assets/css/` 内の現行22ファイル、今後の整理事項を一か所で確認できます。古い個別資料と記述が異なる場合は本書を優先してください。

## 第1部：Rev.4 設計原則と保守・修正ルール

### 1. Rev.4 の目的と優先順位

Rev.4では、短く書くことより、誰が見ても責務と影響範囲が分かり、安全に修正できることを優先します。判断の優先順位は次のとおりです。

1. 保守性
2. 可読性
3. 責務分離
4. 拡張性
5. コード量の削減

変更は必要最小限にし、現状のCSSで実現できる場合は変更しません。似た見た目や同じ名前だけを理由に共通化せず、利用箇所・プロパティ・状態が同じ場合に限って共通部品にします。

### 2. 4レイヤーの役割

| レイヤー | 置くもの | 置かないもの |
|---|---|---|
| Base | CSS変数、リセット、サイト全体の文字・色・基本値 | ページ装飾、カード、フォーム、ヘッダー |
| Layout | 全ページ共通のコンテナ、ヘッダー、ナビゲーション、フッター、共通レイアウト | ページ専用配置や装飾 |
| Components | 複数ページで同じ役割・仕様を持つボタン、カード、フォーム、ページ送り | 1ページだけの構造や色・配置 |
| Pages | HOME、記録一覧、個別記録、検索、各固定ページの専用レイアウト・装飾 | 共通ヘッダー、共通カード文字階層、汎用ボタン |

ページ固有の変更で済む場合はPage CSSにとどめ、影響範囲をむやみにLayoutやBaseへ広げません。共通化を考える場合は、少なくとも2ページで同一仕様が必要かを確認します。

### 3. 読み込みとカスケードのルール

`assets/css/style.css` が現行CSSの読み込み入口です。現在の実際の読み込み順は次のとおりです。

```text
Base
  variables.css → reset.css → typography.css
Layout
  common.css → header.css → navigation.css → footer.css → responsive.css
Components
  button.css → card.css → form.css → pagination.css
Pages
  home.css → records.css → records-index.css → record.css
  → logs-index.css → about.css → blog.css → others.css → error.css
```

CSSの同一セレクタは後から読み込まれた宣言が優先されることがあります。ファイル名だけで最終スタイルを判断せず、読み込み順と同じセレクタのプロパティを確認してください。特に `records.css` と `records-index.css`、`components/card.css` と `pages/records-index.css` の重複・上書きに注意します。現在の `responsive.css` はLayoutのimport群にあり、Components・Pagesより前に読み込まれます。読み込み位置を変える場合は影響する全ページのカスケードを確認し、先に承認・記録してください。

### 4. どこに書くかの判断

| 変更内容 | 基本の配置先 | 判断・注意点 |
|---|---|---|
| 色、radius、shadow、共通文字値、共通寸法 | `base/variables.css` | 同じ値の既存tokenを検索し、重複tokenを作らない |
| reset、全ページ共通の要素規則 | `base/reset.css`、`base/typography.css` | 全ページに作用する変更だけにする |
| container、共通section、header、navigation、footer | `layout/` | 特定ページだけの要望をLayoutへ置かない |
| 共通ボタン、カード、フォーム、pagination | `components/` | 2ページ以上で同じ仕様か、ページ固有値が混ざらないか確認 |
| 特定ページだけの配置や見た目 | `pages/<page>.css` | 他ページの見た目を変える共通クラスを追加しない |
| 共通の見出し・container・footer切替 | `layout/responsive.css` | 現在の担当範囲。Rev.4の整理案では各責務別の節を維持する |

レスポンシブ規則は現状、`responsive.css` だけでなくComponentsやPagesのファイルにも残っています。旧資料間で配置方針に差があるため、**現行CSSの実態を移動済みと誤認しないこと**が重要です。今後の移管・集約は第3部のTo-Beとして扱い、通常の画面修正に混ぜて一括移動しないでください。現行のbreakpointは主に768px以下／769px以上ですが、個別記録には641px、logsには1024pxの規則もあります。新しいmedia queryを追加する前に対象ファイルと既存節を確認します。

### 5. CSS変更の手順

#### 変更前

1. 要望がデータ追加だけでCSS変更を必要としないものか確認する。
2. 対象ページのHTML、JavaScriptが付けるclass/idと、`style.css`からのimportを確認する。
3. 既存セレクタを検索し、セレクタ名だけでなくプロパティ、状態、読み込み順を比較する。
4. 変更先をBase / Layout / Components / Pagesから決め、影響ページとResponsiveの要否を記録する。
5. 共通値は既存CSS変数を再利用できるか確認する。無効なCSS値や、`var()`を欠いたtoken参照を作らない。

#### 実装・確認後

1. 担当ファイルだけを小さく変更し、既存コメントの責務見出し・セクション構成を保つ。
2. 影響を受けるPC表示とスマートフォン表示を確認する。PCは1920px・1366px程度、スマートフォンは768px以下を基本にし、641px・769px・1024pxなど対象ファイル固有の境界も確認する。
3. 横スクロール、文字やカードの重なり、折返し、画像比率、hover、keyboard focusを確認する。
4. 変更したセレクタ、理由、影響範囲、確認結果を台帳・履歴に反映する。CSSだけ直して台帳を放置しない。
5. 大きな変更、新規ページ・Component追加、Layout変更、広範囲のデザイン変更ではレビューを行う。

### 6. 命名・コメント・ファイル追加

* ファイル名は役割名またはページ名にし、内容が分からない略称を避けます。
* 既存ファイルの責務が増え続ける場合は、機能や責務単位で新ファイルを検討します。目安として300〜400行を超えて責務が混在する場合は分離を検討します。
* ファイル冒頭にはレイヤーと担当範囲が分かるコメントを置き、セクションコメントは「この場所が何を担当するか」が分かる表現にします。
* 新しいComponent/Page CSSは作成後に `style.css` の適切な位置へimportを追加し、読み込み順を確認します。
* legacyやbackupファイルを現行のimportへ追加しません。削除・移動・再利用は参照検索と影響確認を行い、別途記録します。

## 第2部：現行CSS全22ファイルの役割・主要セレクタ一覧

**現行ファイル数は22件です。** `style.css` 1件が、以下の21件をimportします。リストは現在の `style.css` の順番です。各行のセレクタは主要なものを示し、全セレクタの列挙ではありません。使われていない、または重複するセレクタは備考に明記しています。

| No. | ファイル | レイヤー | 役割・主要セレクタ |
|---:|---|---|---|
| 1 | [`style.css`](../assets/css/style.css) | Entry point | CSSの唯一の読み込み入口。次の21ファイルをBase → Layout → Components → Pages順にimportします。ページ別のスタイル本文は置きません。 |
| 2 | [`base/variables.css`](../assets/css/base/variables.css) | Base | `:root` に色（`--color-*`）、surface・border、shadow、card文字token（`--card-*`）、PC情報密度token（`--density-*`）、container幅、radius、transitionを定義します。共通surfaceとカード面は白の85%不透明度、山行記録カードは専用tokenで72%不透明度に設定します。 |
| 3 | [`base/reset.css`](../assets/css/base/reset.css) | Base | `*` / `*::before` / `*::after` のbox sizing、`html` smooth scroll、`body` の文字・背景画像、PC行間、`img`、`a`、リスト・table・form要素の基礎、`body.nav-open` の背景スクロール停止。 |
| 4 | [`base/typography.css`](../assets/css/base/typography.css) | Base | `h1`〜`h6` の色・行間・サイズ、`p` の余白、`small` の補助文字色。768px以下の見出しサイズ変更は `layout/responsive.css`。 |
| 5 | [`layout/common.css`](../assets/css/layout/common.css) | Layout | `.container`、`.site-main`、`.page-header`、`.page-description`、`.section`、`.text-center`、`.text-right`。PCではpage headerとsection余白にdensity tokenを使います。 |
| 6 | [`layout/header.css`](../assets/css/layout/header.css) | Layout | `.site-header`、`.header-inner`、`.site-brand`、`:hover` / `:focus-visible`、`.site-logo`、`.site-title`、HOME限定の`.site-counter`。総アクセス数をナビゲーション上段の右寄せバッジとして表示し、768px以下のheader・brand・logo・title・counter調整と380px以下の2段ヘッダーも現ファイル内にあります。 |
| 7 | [`layout/navigation.css`](../assets/css/layout/navigation.css) | Layout | `.site-nav`、`.nav-toggle` とその状態、`.nav-menu`、menu link、`[aria-current="page"]`、`.nav-overlay`、`.is-open`。PC横並びと768px以下のdrawer・overlay、380px以下の2段ヘッダーに合わせたメニュー位置を定義します。 |
| 8 | [`layout/footer.css`](../assets/css/layout/footer.css) | Layout | `.site-footer`、`.footer-inner`、`.footer-nav`、`.footer-top`、`.footer-copyright`、`.footer-nav-mobile` の基本外観。desktop/mobileの表示切替は `responsive.css`。 |
| 9 | [`layout/responsive.css`](../assets/css/layout/responsive.css) | Layout / Responsive | 768px以下の`h1`〜`h3`、`.section`、`.container`、`.footer-nav-desktop` / `.footer-nav-mobile`の切替。共通規則を置く現行ファイルです。 |
| 10 | [`components/button.css`](../assets/css/components/button.css) | Components | `.button` / `.btn` の基本ボタンとhover、`.button-outline` / `.btn-outline` の枠線ボタンとhover。 |
| 11 | [`components/card.css`](../assets/css/components/card.css) | Components | `.card`、`.card-body`、`.card-title` / `.card-meta` / `.card-summary`。共通カードは85%白背景と4px、山行記録カードは72%白背景と6pxの背景ぼかしを使用します。PC共通役割クラス `.card-content-standard`、`.card-title-standard`、`.card-meta-standard`、`.card-text-standard`、`.card-source-label`。記録カードの `.home-record-card` / `.record-card`、画像・本文・title/meta/summary、hover/focus、HOME概要3行clamp、768px以下の縦積み表示。 |
| 12 | [`components/form.css`](../assets/css/components/form.css) | Components | `.form-group`、`label`、text/search/number/date input、`select`、`textarea`、focus状態、`.checkbox-group` とそのlabel。 |
| 13 | [`components/pagination.css`](../assets/css/components/pagination.css) | Components | `.pagination`、`.pagination-btn`、hover、`.active`、disabled、`:focus-visible`、`.pagination-dots`。768px以下では間隔・ボタン・dotsを小さくします。 |
| 14 | [`pages/home.css`](../assets/css/pages/home.css) | Pages | `.home-page`、`.home-recent`内のsection header・控えめな一覧導線、HOMEの`.home-records-list`（PC・モバイルとも縦並び）、`.records-list`、HOME概要4行clamp、`.home-concept`、季節の記憶`.seasonal-memory*`と最近の記録カードの共通レイアウト、`.concept-card`、`.concept-title`、`.concept-text`。最近の記録カード画像はモバイル16:9、画像調整用の`.is-square`はモバイルで維持。`.home-records-section` は現行HOME HTMLにありません。 |
| 15 | [`pages/records.css`](../assets/css/pages/records.css) | Pages / Records | `.records-page`、`.records-container`、`.records-filter-panel`、`.records-count`、`.records-list`、`.records-pagination`。現行ページと名前が重なる一方、`.records-container` / `.records-filter-panel` / `.records-pagination` は現行HTMLで使われていません。`.records-page`・`.records-count`・`.records-list` は後続importの `records-index.css` と重複し、後者の宣言が後段でカスケードに加わります。 |
| 16 | [`pages/records-index.css`](../assets/css/pages/records-index.css) | Pages / Records index | `.records-page`、`.records-filter`、`.records-filter-actions`、`#recordsFilterResetButton`、`#recordsResetButton`、`.records-count`、`.records-list`、`.record-card*`、`.records-condition-*`、`.record-empty-message`、`.records-page.is-search-active ...`。検索条件表示は85%白背景と4pxぼかしを使用します。PC・768px以下の検索欄、カード、検索後表示を定義します。 |
| 17 | [`pages/record.css`](../assets/css/pages/record.css) | Pages / Record detail | `.record-page`、`.record-header` / `.record-title`、`.record-overview`、`.record-main-column` / `.record-main-image`、`.record-info` / `.record-meta`、`.record-section`、`.record-summary`、`.record-expand-button`、`.course-note`、`.gallery-*`、`.record-external-actions`、`.record-navigation`。641px以上の二列、769px以上の詳細配置、768px以下の単列・文字・ボタン調整を定義します。 |
| 18 | [`pages/logs-index.css`](../assets/css/pages/logs-index.css) | Pages / Logs | `.logs-page`、`.logs-filter*`、`.logs-count`、`.logs-list`、`.log-card*`、`.logs-condition-*`、`.logs-page.is-search-active ...`。ログカードと検索条件表示に85%白背景・4pxぼかしを使用します。769px以上のform配置、1024px以上の広画面配置、768px以下の検索フォームgrid・検索後表示を定義します。背景・枠線のtokenは現在 `var(--color-...)` 形式で参照します。 |
| 19 | [`pages/about.css`](../assets/css/pages/about.css) | Pages / About | `.about-page`、`.about-page section`、`.about-page h2`、`.about-page p`、`.about-section-card`。768px以下の余白・本文、769px以上の85%白背景・4pxぼかし付き説明カード外観。 |
| 20 | [`pages/blog.css`](../assets/css/pages/blog.css) | Pages / Blog | `.blog-page`、`.post-page` の1200px共通コンテナ内記事カード、`.post-header` / `.post-meta` / `.post-tags`、本文の見出し・行間・画像。769px以上は画像を最大幅420px、`.post-image-grid` 内を最大2列で表示し、768px以下は1列中央寄せ。画像キャプション・間隔、`.post-navigation` / `.post-back-link`、`.post-list`、`.blog-card-link` のhover/focus、`.blog-card-read-more` も管理します。 |
| 21 | [`pages/others.css`](../assets/css/pages/others.css) | Pages / Others | `.other-page`、`.other-nav`、`.other-section`、`.section-intro`、`.link-group`、`.link-list`、`.link-card`、`.link-title` / `.link-desc`。カード・ナビ面は85%白背景と4pxぼかしを使用します。モバイルのページ内ナビ・リンク文字・section余白も定義します。 |
| 22 | [`pages/error.css`](../assets/css/pages/error.css) | Pages / Error | `.error-page`、`.error-content`、見出し・段落、`.error-links`。768px以下で余白、404見出し、リンク配置を調整します。 |

### 22ファイルの読み方に関する注意

* `pages/records.css` は現在 `style.css` にimportされています。別の「非importの退避ファイル」として扱わず、実際に重なるセレクタと後段の上書きを確認してください。
* `pages/records.css` の一部セレクタは現在のHTML構造に対応していません。CSS定義があることだけを根拠に、該当UIが表示中だと判断しないでください。
* `.home-records-section` も現行HTMLにはなく、HOMEで使われる一覧クラスは `.home-recent` / `.home-records-list` です。
* `.records-list` はHOME CSSとRecords一覧CSSの両方にあります。import順と実際のDOMを合わせて確認します。
* `components/card.css` は共通カードとPCの文字階層を持ち、`records-index.css` や各Page CSSがページ固有のレイアウト・モバイル表示を加えます。
* `logs-index.css` の色指定は現行コードでは `var()` を含む有効なtoken参照です。過去のレビュー記述を見て古い無効値を再導入しないでください。

## 第3部：今後の整理・改善メモ

### 1. Rev.4の実装・運用状況

| 項目 | 現行ソースで確認できる状態 | 今後の扱い |
|---|---|---|
| 単一entry pointと4レイヤー | `style.css` がBase / Layout / Components / Pagesをimport | 維持。追加CSSはimport位置を含めて確認 |
| CSS変数・PC密度 | `--density-*`、`--card-*`がvariablesにあり、reset/common/card/Home/Records/Logsで利用 | 追加の直値を避け、tokenを適切に再利用 |
| 共通カード文字階層 | `.card-*-standard` がComponentsにあり、複数ページHTML/JSで利用 | 共通文字値・適用ルールをPage CSSへ複製しない |
| 個別記録情報カード | record layoutが`.card`、`.card-body`と標準役割クラスを利用 | 共通面と文字の設計を維持 |
| Responsiveの配置 | `responsive.css`に共通規則があり、`@media`はheader/navigation、Components、Pagesにも残る | 集約はTo-Be。現状の動作を確かめずに一括移動しない |
| Records旧CSS | `records.css`も現entry pointからimportされ、一部セレクタが後続ファイルと重複 | 不要セレクタの参照をHTML/JS全体で調査し、別変更として整理 |
| Logs token記述 | 現行`logs-index.css`は`var(--color-filter-bg)`、`var(--color-card-border)`、`var(--color-condition-bg)`を使用 | 過去のAs-Is台帳の「var()不足」という指摘は現行状態として扱わない |

過去の台帳では、CSS-R4-001のtoken修正やCSS-R4-017〜020の実施・確認状態が、現行ソースと完全には同期していません。CSS-R4-017〜020で扱ったPC情報密度、カード文字階層、標準役割クラス、個別記録の共通カード化に対応するコードは現行ファイルで確認できます。一方、ブラウザー確認やGitHub反映の完了をコードだけから推定せず、実施記録を確認してください。

### 2. To-Be（整理候補）

1. `records.css` のセレクタが現行HTML・CSS・JavaScriptから必要かを確認し、不要なら削除候補として管理する。別ファイルの同名セレクタを誤って削除しない。
2. `.records-list`、`.records-page`、`.records-count`、Record Cardの重複宣言を、画面幅ごとのcomputed styleを比較してから整理する。
3. Responsive規則の配置方針を一本化する。移管する場合は、既存の値・selector・適用幅を保った移動とし、デザイン変更を同時にしない。
4. `responsive.css`を分割する場合は、まず現行の節順（Header、Navigation、Footer、Button、Card、Form、Pagination、Home、Records、Record、Logs、About、Blog、Others、Error）で管理し、見通しが損なわれたときだけLayout用／Pages用の2ファイル分割を再検討する。
5. As-Isのselector所在や未実装扱いは、CSSを再走査して更新する。旧台帳の番号・行をそのまま現行コードの証拠として再利用しない。

### 3. 変更履歴の要点

* CSS-R4-001〜016は、token、Base/Responsive配置、Header/Navigation/Footer、Button/Card/Form/Pagination、各Page、legacy/backupの責務を調査したレビュー系列です。To-Beの移管案は、実装済みとみなさず現行コードと照合してください。
* CSS-R4-016は、legacyおよびbackup CSSを現行entry pointへ戻さず、削除も参照確認と別判断を経る扱いです。
* CSS-R4-017は、PC向け情報密度tokenと769px以上の余白・行間・カード間隔調整です。
* CSS-R4-018は、HOMEとRecordsの記録カード文字階層を共有する変更です。
* CSS-R4-019は、HOME・Records・Logs・About・Blog・OthersのPC共通カード文字階層と役割クラスです。
* CSS-R4-020は、個別山行記録の情報ブロックを共通カード面・文字役割へ合わせる変更です。
* ブログ記事詳細は `.post-page` を共通 `.container` 内の白いカードとし、タイトル・メタ情報・本文・ブログ一覧への戻りリンクと、本文の読みやすさ・画像表示を `pages/blog.css` で管理します。
* 共通のカード背景（`--color-card`、`--color-surface`、`--color-surface-strong`、`--color-condition-bg`）は白の85%不透明度に揃え、通常のカード・条件表示などの面に `backdrop-filter: blur(4px)` を適用します。山行記録カードは `--color-record-card` の72%白背景と6pxぼかしで背後の写真を見せつつ、文字の可読性を保ちます。検索入力欄の白背景は入力文字の可読性を保つため不透明のままです。
* CSS-R4-021は、ブログ記事のPC画像を最大420px・専用ブロックを2列に制限し、モバイルでは1列表示にした変更です。共通の白いカード背景を85%透過と4pxぼかしに統一し、本台帳へ反映しました。

詳細な管理番号は履歴資料に残っていますが、現行の作業判断・selector所在・現在状態は本台帳とCSSソースを基準にしてください。
