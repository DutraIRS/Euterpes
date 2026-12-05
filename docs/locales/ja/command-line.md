# コマンドライン

`euterpes-cli` は、ウィンドウを使わずにプログラムと同じ処理を行います。`Euterpes.exe` と同じ場所（`pip install` では `euterpes-cli`）にインストールされ、楽譜フォルダーの検査、複数の MusicXML ファイルの変換、ライブラリ音声のレンダリングなど、スクリプトやバッチ処理向けです。

```
euterpes-cli check piece.ly                      # problems; exit code 1 if there are any
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MIDI, LaTeX, a scan or a recording
euterpes-cli convert take.mp3 -o take.musicxml   # any format to any other, through LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .mp3 .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # the sound (.wav or .mp3); add --soundfont your.sf2 for your own
euterpes-cli --json check *.ly                   # answers in JSON, for scripts
euterpes-cli info piece.ly                       # titles, metre, key, tempo, length, each staff
euterpes-cli transpose piece.ly --to Bb -o b.ly  # to a key, or --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # one staff as its own score; no --staff lists them
euterpes-cli library list                        # the library, under its folders
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## コマンド

- **check** は各楽譜を読み、理解できなかった内容を行・列とともに一覧表示します。`--left-out` を付けると、テキストには保持されるものの、楽譜に表示も再生もしない設定やコマンドも、チェック失敗にしない注記として一覧表示します。
  読み込んで保持していても描画しない内容は問題ではありません。不明なコマンドは警告ですが、ファイルがそれを定義する別ファイルを `\include` している場合を除きます。
- **convert** は別形式のファイルをインポートし、LilyPond テキストを `-o` または標準出力へ書きます。`-o` に別形式（`.musicxml`、`.mid`、`.pdf`、`.mp3`、`export` が書ける形式）を指定すると、その形式まで変換します。`--piece N` は複数の断片を含む LaTeX ファイルから 1 つを選びます。スキャン（PDF、PNG、JPG、TIFF、SVG）は Euterpes に同梱の [homr](https://github.com/liebharc/homr) で読み取ります。録音（WAV、MP3、FLAC、Ogg）は 1 声部として記譜します。Euterpes がエクスポートしたファイルは楽譜を正確に復元します（[すべてのファイル内の楽譜コピー](import-export.md#すへてのファイル内の楽譜コヒー)）。
- **export** は `-o` の拡張子に従い、画像（`.pdf`、`.png`、`.jpg`、`.svg`）、MIDI、オーディオ、MusicXML（`.musicxml` または `.xml`）、テキストのコピーを書き出します。ファイルには `--no-copy` を指定しない限り楽譜コピーが含まれ、その形式で保持できない楽譜要素は標準エラーへ報告されます（`--json` では `"loses"`）。画像は独自の組版エンジンで描画されます。`--engraver lilypond` を指定すると、代わりに [LilyPond](lilypond.md) で `.pdf`、`.png`、`.svg` を生成します（PATH 上にない場合は `--lilypond PATH`）。複数ページ画像は `name-1`、`name-2` のように書き出されます。
- **render** は 16 ビット WAV、または `-o` が `.mp3` なら 44.1 kHz のモノラル 192 kbit/s MP3 として演奏をレンダリングします。MP3 にはプログラム同梱の `lameenc` エンコーダーが必要で、ない場合は理由を表示して終了コード 1 で終了します。`--soundfont FILE.sf2` で独自の[サウンドフォント](soundfonts.md)を使い、`--preset BANK:PROGRAM` で選択します（既定は先頭）。使用不能なファイルは報告され、終了コード 1 になります。
- **info** は楽譜のタイトル、作曲者、小節数、拍子、調、テンポ記号、秒単位の長さ、`check` が示す問題、各譜表の名前・最低音・最高音、楽器名になっている場合はその音域外の音符数を表示します。
- **transpose** は `--to` の調（`D`、`Bb`、`F#m`、`c minor`）、または `--interval` の音程（`"up M3"`、`"down P5"`、`+m2`、`--interval=-A4` など。P は完全、M 長、m 短、A 増、d 減）で楽譜を移調します。調号も移動し、その他のテキストは記述どおり保持します。
- **part** は楽譜の譜表を一覧表示し、`--staff` に譜表番号または名前を指定すると、その譜表を独立した楽譜として書き出します。他の譜表を除いたテキストとなるため、スラー、歌詞、ヘッダーを保ちます。「楽器」タブの *パートを取り出し* と同じ処理です。
- **library** は[ライブラリ](library.md)を操作します。`--root FOLDER` で別の場所を指定しない限りプログラムのライブラリです。`list` は各フォルダー配下の全曲を表示します。`add FILE` は `.ly` または `convert` が読める任意形式を追加し、PDF、MIDI、音声も生成します。`--folder`（`romantic/chopin` のように kebab-case で書く）で置き場所を決め、`--title` と `--composer` でファイルに書かれた内容を上書きできます。`move PIECE-OR-FOLDER INTO` は曲（スラッグ）またはフォルダーを移動し、`/` は最上位です。`render-audio` は全曲の音声を再レンダリングします。

`--version` はバージョンを表示して終了します。`--json` はコマンドの前に置きます。各コマンドは `{"ok": true, "written": "piece.pdf"}` や `{"ok": false, "error": "..."}` のようなオブジェクトを返し、`check` は各ファイルの問題を返します。

## 終了コード

| コード | 意味 |
|---|---|
| 0 | 正常に完了しました。 |
| 1 | 楽譜に問題がある、ファイルがない、またはファイルを作成できませんでした。 |
| 2 | 引数が正しくありません。 |

どこにも送信されません。コマンドラインが読み書きするのは指定したファイルだけです。
