# 楽譜テキスト

楽譜は LilyPond の `.ly` テキストファイルです。Euterpes はそのテキストを楽譜の唯一のコピーとして使い、それを読み込んでモデルを作り、譜表上での描画、再生、編集に使います。保存すると、見えているテキストがそのまま書き込まれます。編集のしかたは[音楽を書く](writing.md)を参照してください。

最小限の楽譜:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

同梱の `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly`（*セイキロスの墓碑銘*。作曲者名の上に絵があり、楽譜の下に 1 ページ分の言葉があり、歌詞はギリシャ文字とラテン文字の両方で書かれています）は、より大きな例です。

## 理解される内容

Euterpes は、ライブラリの 10 曲を含め、LilyPond の一般的な部分を読み取ります。

- 相対音高と絶対音高。LilyPond のどの音名言語でもかまいません（`\include "english.ly"` で選ぶ場合も含む）。
- 和音、タイ、スラー、連符（`\scaleDurations` も含む）、装飾音符、複数の声部と譜表（`\new Staff`、`\new PianoStaff`、`\parallelMusic`、`\change Staff`）。
- 音部記号、調、拍子、テンポ記号、リピート。
- `\include` で取り込む、楽譜と同じ場所のファイル。表示して演奏します。音符の変更はそのファイル側で行います。
- `\break`、`\pageBreak`、`\noBreak` と、`\autoBreaksOff`（`\autoLineBreaksOff` と `\autoPageBreaksOff` も）。その後は、ファイルが指定した場所でだけ段とページが変わります。
- マークアップが指定する大きさ、色、書体と、Scheme を使わずにファイルが定義するマークアップコマンド。
- `\paper` が指定する用紙、譜表サイズ、間隔、ページ番号、フッターと、各段の位置（`line-break-system-details`）。その `Y-offset` は LilyPond と同じ測り方で、ページの楽譜領域の上端から段のインクの上端までを測ります（その上にページが何を載せていても同じです）。`alignment-distances` は段の譜表の間隔を決めます。
- `\score` の前にある最上位の `\markup`（その音楽の上に印刷します）。
- 強弱記号、アーティキュレーション、フェルマータ、トリル、その他の一般的な装飾記号と記号。
- サステインペダル（`\sustainOn`、`\sustainOff`）、音符に付けた言葉（`^"dolce"`、`-\markup`）。
- ファイル独自の記号の短縮名。ファイルの定義どおりに読みます。`sn = \sustainOn` と `sf = \sustainOff` があれば、`\sf` はスフォルツァンドではなくペダルを離す意味になります。
- 作曲者名の上の絵: `\header` の中に `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` と書き、PNG を楽譜の横に置きます（16 は譜線間隔を単位とする高さ）。絵と名前は右余白で互いに中央揃えになります。タイトルの上に `dedication` として置くこともできます。LilyPond 2.24 以降でも印刷されます。
- 楽譜の下の言葉: その後に置いたトップレベルの `\markup` はそれぞれ 1 つの段落になり、段落の間には余白が入ります。`\justify-string` は幅いっぱいに揃え（Euterpes は 1 行目を字下げしますが、LilyPond はしません）、`\wordwrap-string` は行末を揃えずに組み、`\fill-line` は 1 行を中央揃えにし、`\center-column { ... }` はまとめた複数行を中央揃えにします。それぞれを `\italic` や `\bold` にできます。`\with-url` はクリックで開くリンクを作ります。
- 序文：マークアップだけを含む `\bookpart` は独自のページを使い、`\pageBreak` で次のページが始まります。`\box \column` は枠で囲まれ、`\justify-line` はその `line-width` いっぱいに広がります。
- 空の間は隠される譜表。1 段目でも `\with { \override VerticalAxisGroup.remove-first = ##t }` で隠せます。
- 段の先頭に置く小節番号の見た目（`\context { \Score … }` 内）：`\omit BarNumber` と、`font-size`、`font-series`、`font-shape`、`self-alignment-X`、`padding` を指定する `\override BarNumber`。
- 数え順の次ではない小節番号：`\set Score.currentBarNumber = #20`。
- 複数行にわたる `\header` 内の名前：`composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`、または `\column` や `\center-column`。
- ページのヘッダーとフッター（`oddHeaderMarkup`、`oddFooterMarkup`）：`\column` 内の行は `baseline-skip` が示す間隔で並びます。周囲の余白は `\pad-markup`、行の前は `\hspace`、さらに `\if \on-first-page`、`\unless \on-first-page`、`\if \on-last-page`。
- 歌詞の見た目（`\context { \Lyrics … }` 内）：`font-size`、`font-series`、`font-shape` を指定する `\override LyricText` と、`nonstaff-relatedstaff-spacing.basic-distance`（譜表から 1 番の歌詞まで）、`nonstaff-unrelatedstaff-spacing.padding`（歌詞の下の譜表までの余白）、`nonstaff-nonstaff-spacing.minimum-distance`（歌詞の番から番まで）を指定する `\override VerticalAxisGroup`。
- 強弱記号とヘアピンの並ぶ行の位置（譜表の中央から）：`\once \override DynamicLineSpanner.Y-offset = #-6`。音符からずらした強弱記号：`-\tweak extra-offset #'(1.5 . 0)\f`。
- テンポ記号の大きさと位置：`\once \override Score.MetronomeMark.font-size` と `extra-offset`。
- 音部記号から調号までの距離（楽譜全体）：`\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`。

スラー、タイ、アーティキュレーション、フェルマータ、トリル、強弱記号は譜表上に描画されます。

Euterpes が理解できない部分はテキストに残され、削除されることはなく、問題として示されます。テキストに下線が引かれ、マウスを載せると説明が表示され、下部バーで数えられます。楽譜の残りはそのまま表示・再生されます。読み込み時に保持するが描画しないものは、問題ではありません。

## Euterpes 独自の追加

ファイルには、Euterpes だけが読むデータ（たとえば絵の出典）を、LilyPond に支障のない 2 つの方法で持たせられます。

- **独自の `\header` フィールド**。名前にハイフンを含められます（`euterpes-source = "..."`）。LilyPond は知らないヘッダーフィールドを、エラーにせずそのまま保持します。
- **プレーンな文字列を引数とする、何もしない関数**。ファイル冒頭のブロックで定義し（`euterpes-note = #(define-void-function (text) (string?) #t)`）、トップレベル、音楽の中、または音楽を囲む形で呼び出します（`\euterpes-note "from page 12 of the scan"`）。このファイルはインクルードなしでどの LilyPond でもコンパイルでき、Euterpes は各呼び出しとその引数を 1 バイトも変えずに保持します。

どちらも黙って読み込まれます。問題にはならず、これによって音符が失われることもありません。

### サイレントコマンド

ページに必要なことを LilyPond で書き表せない場合は、Euterpes 独自のコマンドで示します。LilyPond は実行して無視し、Euterpes の組版エンジンは従う、何もしない関数です（[ADR 12](adr/012-silent-commands.md)）。これを呼び出すファイルは、Euterpes が `\version` の後に書くブロック（`% euterpes-commands: begin` と `% euterpes-commands: end` の間）で定義します。このブロックがないと LilyPond はファイルを実行できないため、`check` は警告を報告します。

| コマンド | 意味 |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | 段の最初の小節が始まる位置に、`line-break-system-details` と同じように書きます。段の各小節を終える小節線が始まる位置を、譜線の左端（字下げの後）からの譜線間隔で、小節ごとに 1 つの数で示します。各小節の音符はその幅に合わせて配置され、段は最後の数で終わります。 |
| `\euterpes-places "x1 x2 \| x3 … xn"` | `\euterpes-bars` の隣に書きます。段の音符の位置を小節ごとに示し、小節の間には小節線の記号を置きます。小節の中で、いずれかの譜表で何かが始まる時点ごとに 1 つの数：符頭または休符の中央を、同じ譜線間隔で示します。数のない小節や、数が時点の数と合わない小節（音符が追加された小節）は、Euterpes が配置します。 |
| `\euterpes-space "n"` | 最上位の、スコアとマークアップの間に書きます。Euterpes のページでその場所の余白を譜線間隔 `n` 個分増やします（負の数なら減らします）。LilyPond のページは動きません。`\vspace` は両方を動かします。 |

## 2 つの組版エンジン

編集する譜表は Euterpes 独自のライブ組版です。高速で、読んで編集するには十分な品質です。印刷するページには、LilyPond が同じテキストをよりきれいに組版します。[LilyPond による組版](lilypond.md)を参照してください。

## 安全性

Euterpes のリーダーは Scheme コードを決して実行しません。LilyPond は組版時に実行するため、信頼できない出所の楽譜は、内容を確認せずに組版しないでください。[プライバシー](privacy.md#楽譜ファイルの安全性)を参照してください。
