# アーキテクチャ

Euterpes は5つのレイヤーで構成され、import が規則に違反するとテスト（`tests/test_architecture.py`）がビルドを失敗させます。

```text
ui/         Qt ウィジェット。PySide6 ウィジェットを import する唯一のパッケージ。
services/   Qt を使わないユースケース：開いている文書、再生、練習、録音、インポート。
adapters/   ハードウェアと外部プログラム：サウンドカード、MIDI ポート、LilyPond、homr、MP3。
dsp/        numpy による信号処理：シンセサイザーの音色、サウンドフォント、クリック、音高追跡。
core/       純粋な Python と標準ライブラリだけで実装したドメイン：LilyPond のサブセット、
            楽譜モデル、タイミング、組版レイアウト、練習ロジック、ポート。
```

- `core` が import できるのは標準ライブラリだけです。
- `dsp` は numpy と `core` を import します。
- `adapters` はそれぞれのサードパーティーライブラリ、`core`、`dsp` を import します。Qt は使用しません。
- `services` が import するのは `core` だけです。アダプターはコンストラクター引数として受け取ります。
- `ui` はすべてを import できます。`ui` を import するのは、コンポジションルートの `app.py` と、組版エンジンのペインターで画面外に画像を描く `cli.py` だけです。

外部依存（クロック、サウンドカード、MIDI ポート、シンセサイザー、印刷用組版エンジン、認識エンジン、MP3 エンコーダー）はすべて `core/ports.py` の小さな `Protocol` として定義され、テストではフェイクを使います。これによりハードウェアなしでプログラム全体をテストできます。

コードを形づくる規則は 3 つです。

1. **テキストが正本。** 楽譜は `.ly` ファイルです。譜表上での編集は、テキストの編集を返す純粋関数です（`core/lilypond/note_edits.py`、`editing.py`）。楽譜モデルを変更して書き戻すことはありません。
2. **正確な時間。** 記譜上の位置と長さは全音符に対する `Fraction` です。float の秒になるのは境界でだけです。
3. **ハードウェアではなくポート。** ポートは、それを最初に使うコードと一緒に追加します。

この構成の背景にある判断は[設計判断記録](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr)にあります。技術スタック（ADR 1）、レイヤー（ADR 2）、テキストを唯一の正とすること（ADR 3）、2 つの組版エンジン（ADR 4）、単一クロック（ADR 5）です。

## core のモジュール

| モジュール | 役割 |
|---|---|
| `core/pitch.py`、`duration.py` | 綴りを持つ音高、調、音程。正確な分数で表す音価 |
| `core/model.py` | 楽譜モデル：イベント、声部、譜表、小節、リピート |
| `core/lilypond/` | 字句解析、パーサー、インタープリター、ライター、テキスト編集、文書 |
| `core/bars.py`、`timing.py` | 時間を小節に区切る。テンポマップ、再生順序 |
| `core/playback.py` | 楽譜を時間指定された発音ノートに変換 |
| `core/metronome.py`、`transport.py`、`looping.py` | クリックとカウントイン。再生、シーク、テンポ。ループとテンポの漸増 |
| `core/engraving/`、`engraved.py` | ライブ組版エンジンのレイアウト。LilyPond の組版結果 |
| `core/practice/` | 期待ノート、追従、判定、較正、苦手の統計、提案 |
| `core/exercises/` | 練習問題の音楽（フレーズの設計、リズム、旋律）と聴音の採点 |
| `core/recording.py` | ライブ演奏の音符を楽譜にする |
| `core/importers/`、`core/exporters/` | MusicXML、MIDI、LaTeX の読み込み。MusicXML の書き出し |
| `core/instruments.py`、`tuning.py` | 楽器の音域。チューナーの計算と弦 |
| `core/library.py` | ライブラリの曲のメタデータ |
| `core/midifile.py` | 最小限の Standard MIDI File ライター |

## その他のレイヤー

| レイヤー | 例 |
|---|---|
| `dsp/` | `synth.py`（内蔵の音色）、`sf2.py` と `soundfont.py`（SoundFont 2 ファイル）、`switching.py`、`offline.py`（サンプルへのレンダリング）、`flac.py`（FLAC 書き出し、numpy のみ）、`pitch.py`（YIN）、`click.py`、`woodblock.py`（リズムゲームの音） |
| `adapters/` | `audio.py`（サウンドカード）、`midi.py`、`lilypond.py`、`omr.py`（homr。`omr_worker.py` が独立したプロセスで実行）、`mp3.py`（LAME）、`ogg.py`（Ogg Vorbis。soundfile を使用）、`updates.py` |
| `services/` | `session.py`、`player.py`、`practice.py`、`progress.py`、`recorder.py`、`library.py`、`importing.py`、`listening.py` |
| `ui/` | `main_window.py`（配線。`window_parts.py` が部品を組み立て、`*_controller.py` が各機能を持つ）、各ページ、`exercises.py`（練習問題のタブ）、`staff_editor.py`（譜表上の操作をテキスト編集に変換）、`score_view.py`、`theme.py`、`tutorial.py` |

変更可能な状態は少数のサービスにだけあり、`core` のモデルは不変です（`slots` 付きの dataclass）。
