# アーキテクチャ

Euterpes は5つのレイヤーで構成され、import が規則に違反するとテスト（`tests/test_architecture.py`）がビルドを失敗させます。

```text
ui/         Qt ウィジェット。PySide6 ウィジェットを import する唯一のパッケージ。
services/   Qt を使わないユースケース：開いている文書、再生、練習、インポート。
adapters/   ハードウェアと外部プログラム：サウンドカード、MIDI ポート、LilyPond、OMR エンジン。
dsp/        numpy による信号処理：シンセサイザーの音色、クリック、音高追跡。
core/       純粋な Python と標準ライブラリだけで実装したドメイン：LilyPond のサブセット、
            楽譜モデル、タイミング、譜面レイアウト、練習ロジック、ポート。
```

- `core` が import できるのは標準ライブラリだけです。
- `dsp` は numpy と `core` を import します。
- `adapters` はそれぞれのサードパーティーライブラリ、`core`、`dsp` を import します。Qt は使用しません。
- `services` が import するのは `core` だけです。アダプターはコンストラクター引数として受け取ります。
- `ui` はすべてを import できます。`ui` を import できるのは、コンポジションルートの `app.py` だけです。

外部依存（クロック、サウンドカード、MIDI ポート、シンセサイザー、印刷用エングレーバー、認識エンジン）はすべて `core/ports.py` の小さな `Protocol` として定義され、テストではフェイクを使います。これによりハードウェアなしでプログラム全体をテストでき、`adapters/` と `ui/` だけを書き換えて移植できます。

この構成の背景にある判断は[設計判断記録](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr)にあります。技術スタック（ADR 1）、レイヤー（ADR 2）、テキストを唯一の正とすること（ADR 3）、2種類のエングレーバー（ADR 4）、単一クロック（ADR 5）を参照してください。

## 主な core モジュール

| モジュール | 役割 |
|---|---|
| `core/pitch.py` | 音名表記、音程、調号、MIDI 番号 |
| `core/duration.py` | 全音符を基準とする正確な分数での記譜上の音価 |
| `core/model.py` | 楽譜モデル：イベント、声部、譜表、小節、リピート |
| `core/bars.py` | 記譜上の時間を小節に区切る |
| `core/timing.py` | テンポマップ、再生順序、小節と拍 |
| `core/playback.py` | 楽譜を時間指定された発音ノートに変換 |
| `core/metronome.py` | クリック列、カウントイン、タップテンポ |
| `core/transport.py` | 再生、一時停止、シーク、ループ、テンポ倍率、保留 |
| `core/midifile.py` | 最小限の Standard MIDI File ライター |
| `core/lilypond/` | 字句解析、パーサー、インタープリター、ライター、編集、文書 |
| `core/engraving/` | ライブエングレーバーのレイアウト |
| `core/practice/` | 期待ノート、追従、評価、セグメント化 |
