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
- 和音、タイ、スラー、連符（`\scaleDurations` も含む）、装飾音符、複数の声部と譜（`\new Staff`、`\new PianoStaff`、`\parallelMusic`、`\change Staff`）。
- 音部記号、調、拍子、テンポ記号、リピート。
- 強弱記号、アーティキュレーション、フェルマータ、トリル、その他の一般的な装飾記号と記号。
- サステインペダル（`\sustainOn`、`\sustainOff`）、音符に付けた言葉（`^"dolce"`、`-\markup`）。
- 作曲者名の上の絵: `\header` の中に `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` と書き、PNG を楽譜の横に置きます（16 は譜線間隔を単位とする高さ）。絵と名前は右余白で互いに中央揃えになります。タイトルの上に `dedication` として置くこともできます。LilyPond 2.24 以降でも印刷されます。
- 楽譜の下の言葉: その後に置いたトップレベルの `\markup` はそれぞれ 1 つの段落になり、段落の間には余白が入ります。`\justify-string` は幅いっぱいに揃え（Euterpes は 1 行目を字下げしますが、LilyPond はしません）、`\wordwrap-string` は行末を揃えずに組み、`\fill-line` は 1 行を中央揃えにし、`\center-column { ... }` はまとめた複数行を中央揃えにします。それぞれを `\italic` や `\bold` にできます。`\with-url` はクリックで開くリンクを作ります。
- 空の間は隠される譜。1 段目でも `\with { \override VerticalAxisGroup.remove-first = ##t }` で隠せます。

スラー、タイ、アーティキュレーション、フェルマータ、トリル、強弱記号は譜表上に描画されます。

Euterpes が理解できない部分はテキストに残され、削除されることはなく、問題として示されます。テキストに下線が引かれ、マウスを載せると説明が表示され、下部バーで数えられます。楽譜の残りはそのまま表示・再生されます。読み込み時に保持するが描画しないものは、問題ではありません。

## Euterpes 独自の追加

ファイルには、Euterpes だけが読むデータ（たとえば絵の出典）を、LilyPond に支障のない 2 つの方法で持たせられます。

- **独自の `\header` フィールド**。名前にハイフンを含められます（`euterpes-source = "..."`）。LilyPond は知らないヘッダーフィールドを、エラーにせずそのまま保持します。
- **プレーンな文字列を引数とする、何もしない関数**。ファイル冒頭のブロックで定義し（`euterpes-note = #(define-void-function (text) (string?) #t)`）、トップレベル、音楽の中、または音楽を囲む形で呼び出します（`\euterpes-note "from page 12 of the scan"`）。このファイルはインクルードなしでどの LilyPond でもコンパイルでき、Euterpes は各呼び出しとその引数を 1 バイトも変えずに保持します。

どちらも黙って読み込まれます。問題にはならず、これによって音符が失われることもありません。

## 2 つの組版エンジン

編集する譜表は Euterpes 独自のライブ組版です。高速で、読んで編集するには十分な品質です。印刷するページには、LilyPond が同じテキストをよりきれいに組版します。[LilyPond による組版](lilypond.md)を参照してください。

## 安全性

Euterpes のリーダーは Scheme コードを決して実行しません。LilyPond は組版時に実行するため、信頼できない出所の楽譜は、内容を確認せずに組版しないでください。[プライバシー](privacy.md#楽譜ファイルの安全性)を参照してください。
