# コマンドライン

`euterpes-cli` は、ウィンドウを使わずにプログラムと同じ処理を行います。`Euterpes.exe` と同じ場所（`pip install` では `euterpes-cli`）にインストールされ、楽譜フォルダーの検査、複数の MusicXML ファイルの変換、ライブラリ音声のレンダリングなど、スクリプトやバッチ処理向けです。

```
euterpes-cli check piece.ly                      # 問題の一覧。問題があれば終了コード 1
euterpes-cli convert song.musicxml -o song.ly    # MusicXML、MEI、ABC、MIDI、LaTeX、スキャン、録音
euterpes-cli convert take.mp3 -o take.musicxml   # LilyPond を経由して、どの形式からどの形式へも
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # 音（.wav、.flac、.mp3、.ogg）。自分の音色には --soundfont your.sf2
euterpes-cli --json check *.ly                   # スクリプト向けに JSON で回答
euterpes-cli info piece.ly                       # タイトル、拍子、調、テンポ、長さ、各譜表
euterpes-cli transpose piece.ly --to Bb -o b.ly  # 調へ、または --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # 1 譜表を独立した楽譜に。--staff なしで譜表の一覧
euterpes-cli library list                        # ライブラリをフォルダーごとに表示
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## コマンド

- **check** は各楽譜を読み、理解できなかった内容を行・列とともに一覧表示します。`--left-out` を付けると、テキストには保持されるものの、楽譜に表示も再生もしない設定やコマンドも、チェック失敗にしない注記として一覧表示します。
  読み込んで保持していても描画しない内容は問題ではありません。不明なコマンドは警告ですが、ファイルがそれを定義する別ファイルを `\include` している場合を除きます。Euterpes 独自の[サイレントコマンド](score-text.md#silent-commands)を、それを定義するブロックのないファイルで呼び出すと警告になります。LilyPond はそのファイルを処理できないからです。
- **convert** は別形式のファイルをインポートし、LilyPond テキストを `-o` または標準出力へ書きます。`-o` に別形式（`.musicxml`、`.mid`、`.pdf`、`.mp3`、`export` が書ける形式）を指定すると、その形式まで変換します。`--piece N` は複数の断片を含む LaTeX ファイルの 1 つ、ABC 曲集の 1 曲、MEI ファイルの 1 曲、または複数のパートを続けて印刷した PDF の 1 パートを選びます。スキャン（PDF、PNG、JPG、TIFF、SVG）は Euterpes に同梱の [homr](https://github.com/liebharc/homr) で読み取ります。録音（WAV、MP3、FLAC、Ogg）は 1 声部として記譜します。Euterpes がエクスポートしたファイルは楽譜を正確に復元します（[すべてのファイル内の楽譜コピー](import-export.md#すへてのファイル内の楽譜コヒー)）。スキャンでは、ページと見比べるべき小節（`--json` では `doubtful_bars`）、音楽が読み取れなかったページ（`unread_pages`）、文字や記号の読み取りが失敗したページとそこで欠けたもの（`left_out`：ページと欠けた内容）を、`-o` の形式にかかわらず知らせます。`-o` が LilyPond 以外の形式なら、その形式が保持できない内容（`loses`）も知らせます。
- **export** は `-o` の拡張子に従い、画像（`.pdf`、`.png`、`.jpg`、`.svg`）、MIDI、オーディオ（`.wav`、`.flac`、`.mp3`、`.ogg`）、MusicXML（`.musicxml` または `.xml`）、テキストのコピーを書き出します。ファイルには `--no-copy` を指定しない限り楽譜コピーが含まれ、その形式で保持できない楽譜要素は標準エラーへ報告されます（`--json` では `"loses"`）。PDF には `\book` のすべての楽譜が順に入り、用紙と余白はファイルの `\paper` の指定に従います。ほかの形式は最初の楽譜を書き出します。画像は独自の組版エンジンで描画されます。`--engraver lilypond` を指定すると、代わりに [LilyPond](lilypond.md) で `.pdf`、`.png`、`.svg` を生成します（PATH 上にない場合は `--lilypond PATH`）。複数ページ画像は `name-1`、`name-2` のように書き出されます。
- **render** は演奏を 16 ビット WAV としてレンダリングします。`-o` が `.flac` なら同じサンプルを約半分の容量に収めた FLAC、`.mp3` なら 44.1 kHz のモノラル 192 kbit/s MP3、`.ogg` なら Ogg Vorbis になります。MP3 には `lameenc` エンコーダー、Ogg には `soundfile` パッケージが必要で、どちらもプログラムに同梱されています。ない場合は理由を表示して終了コード 1 で終了します。`--soundfont FILE.sf2` で独自の[サウンドフォント](soundfonts.md)を使い、`--preset BANK:PROGRAM` で選択します（既定は先頭）。使用不能なファイルは報告され、終了コード 1 になります。
- **info** は楽譜のタイトル、作曲者、小節数、拍子、調、テンポ記号、秒単位の長さ、テキストの問題の数、各譜表の名前・最低音・最高音、楽器名になっている場合はその音域外の音符数を表示します。
- **transpose** は `--to` の調（`D`、`Bb`、`F#m`、`c minor`）、または `--interval` の音程（`"up M3"`、`"down P5"`、`+m2`、`--interval=-A4` など。P は完全、M 長、m 短、A 増、d 減）で楽譜を移調します。調号も移動し、その他のテキストは記述どおり保持します。
- **part** は楽譜の譜表を一覧表示し、`--staff` に譜表番号または名前を指定すると、その譜表を独立した楽譜として書き出します。他の譜表を除いたテキストとなるため、スラー、歌詞、ヘッダーを保ちます。「楽器」タブの *パートを取り出し* と同じ処理です。
- **library** は[ライブラリ](library.md)を操作します。`--root FOLDER` で別の場所を指定しない限りプログラムのライブラリです。`list` は各フォルダー配下の全曲を表示します。`add FILE` は `.ly` または `convert` が読める任意形式を追加し、PDF、MIDI、音声も生成します。`--folder`（`romantic/chopin` のように kebab-case で書く）で置き場所を決め、`--title` と `--composer` でファイルに書かれた内容を上書きできます。`move PIECE-OR-FOLDER INTO` は曲（スラッグ）またはフォルダーを移動し、`/` は最上位です。`render-audio` は全曲の音声を再レンダリングします。

`--version` はバージョンを表示して終了します。`--json` はコマンドの前に置きます。ファイルを書き込むコマンドは `{"ok": true, "written": "piece.pdf"}` のようなオブジェクトを返します。`info`、`--staff` なしの `part`、`library list` は見つけた内容を返し、`check` は各ファイルの問題を返します。失敗時は `{"ok": false, "error": "..."}` です。

## 終了コード

| コード | 意味 |
|---|---|
| 0 | 正常に完了しました。 |
| 1 | 楽譜に問題がある、ファイルがない、またはファイルを作成できませんでした。 |
| 2 | 引数が正しくありません。 |

どこにも送信されません。コマンドラインが読み書きするのは指定したファイルだけです。
