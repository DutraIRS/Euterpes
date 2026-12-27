# 開発

## セットアップ

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

（Linux と macOS の場合：`.venv/bin/python`。）Python 3.12 以降が必要です。すべて `.venv` 内にインストールし、システムの Python には何も追加しません。

ソースツリーからスキャンをインポートするには、`.venv\Scripts\python tools\fetch_engines.py` を一度実行します。homr が楽譜を読むための 3 つのモデルと、RapidOCR が文字を読むための 3 つのモデルを `engines/homr` に取得し、SHA-256 が一致しないものは拒否します。パッケージ作成スクリプトはビルド前にこれを実行します。

Linux では、先に 2 つのシステムパッケージが必要です。`python-rtmidi` には Linux 用の wheel がなくインストール時にコンパイルされるため ALSA のヘッダーと、音を出すための PortAudio です（Debian と Ubuntu：`sudo apt install libasound2-dev libportaudio2`）。`bash packaging/build-linux.sh` はアプリのフォルダー、`.tar.gz`、`.deb` をビルドし、`packaging/make_appimage.sh` はそのフォルダーを AppImage にします。

## 実行

```
.venv\Scripts\python -m euterpes            # プログラム
.venv\Scripts\python -m euterpes piece.ly   # ファイルを開く
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` は、ウィンドウを開かずに、すべての部分が import でき動作することを確認します。ビルドはパッケージ化したプログラムでこれを実行します。

## チェック

各コミットの前に以下をすべて実行してください。CI でも同じ一式を実行します。

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**：ユニット、プロパティ（Hypothesis）、ゴールデン、アーキテクチャ、契約テスト。分岐カバレッジ付きで、基準は 85%（`euterpes/core` は 90%）です。テストはパッケージと同じ構成です（`core/model.py` には `tests/core/test_model.py`）。共通の楽譜ビルダーは `tests/builders.py`、ポートのフェイクは `tests/fakes.py` にあります。UI テストはオフスクリーンで実行します。
- **ruff**：docstring 規則（Google スタイル）と関数あたり複雑度上限 10 を含む静的チェック。
- **mypy**：`euterpes/core`、`euterpes/services`、`euterpes/mobile.py` を厳格モードで検査。

CI はさらに、依存パッケージの既知の脆弱性を監査し（`pip-audit`）、Android アプリを Kotlin のユニットテストとともにビルドします（[Android 版 Euterpes](android.md#ヒルト)を参照）。

マーク：`-m "not lilypond"` で LilyPond が必要なテストを省き、`-m hardware` で実機が必要なテストだけを実行します。

`tests/test_architecture.py` がレイヤーの規則を強制します。import を追加したら実行してください。

### テストだけでなく実際のウィンドウで確認する

テストがすべて通っても、人が目にするものについてはあまりわかりません。多くの UI テストは画面ではなく数値を確認しているからです。機能が動くと言えるのは、実際のウィンドウで操作して目で確かめてからです。

- **読めるオフスクリーンのスクリーンショット**には `QT_QPA_PLATFORM=offscreen` と `QT_QPA_FONTDIR=C:/Windows/Fonts` の両方が必要です。後者がないと、文字がすべて空の四角になります。
- **自分の設定には決して触れない：** Qt を import する前に `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` と `LOCALAPPDATA=<scratch>/local` を設定します。テストスイートと `tools/screenshots.py` はすでにそうしています。
- **人と同じように操作する：** `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())` を作って表示し、実際のウィジェットに `QTest` でクリックやキーを送ります。再生は `clock.advance(dt)` と `window._tick()` で進めます。セッションのテキストと `RecordingSynth` が演奏を求められた内容を読み返し、`window.grab()` を保存して目で確かめます。
- **端のケースを試す：** 2 つの譜表、和音、休符、タイ、連符、最初と最後の音符、ページ・スクロール・追従の各モード、ズーム、別のテーマ、ライブラリの大きな曲、元に戻すとやり直し。

## ディスク上の形式

最初のベータ版である 0.9.0 で固定されました。以降のすべてのバージョンはこれらを読み込み、変更には移行処理が必要です。どれかが壊れると `tests/test_formats.py` が失敗します。

| 内容 | 場所 | バージョン |
|---|---|---|
| 楽譜 | `.ly` ファイル | LilyPond 自身のもの |
| ライブラリの曲 | 曲名のフォルダー内、楽譜の横の `metadata.json` | `format`、1（ないファイルは 1）。他のプログラムが加えたフィールドは保持 |
| 記録した練習 | `take.json` と `microphone.wav` | `format`、1 |
| 練習履歴 | `practice-progress.json` | `version`、1。より新しいバージョンのファイルには手を付けず、読めないファイルは `.unreadable` に名前を変更 |
| 設定 | QSettings：`euterpes/settings.py` のキー | キーを削除したり、種類を変えたりしない |

楽譜、メタデータ、練習履歴は `core.files.write_safely` で書き込みます。全部書けるか、何も書かないかのどちらかです。

## ツール

| ツール | 役割 |
|---|---|
| `tools/screenshots.py <folder>` | 実際のプログラムのすべてのページを、ライトとダークで PNG ファイルに描画します。 |
| `tools/build_site.py`（`python -m tools.build_site`） | `docs/` とウェブサイトを `website/` に生成します。 |
| `tools/fetch_engines.py` | homr とその文字読み取りのモデルを、SHA-256 で固定して `engines/` に取得します。 |
| `tools/accuracy/benchmark.py train` (または `test --at COMMIT`) | 印刷楽譜のインポートのベンチマークを読みます。訓練セットとテストセットが 1 つずつあり（`tools/accuracy/benchmark.json`）、それぞれ実際の印刷譜のスキャン、合成曲、Mutopia の PDF から成ります。後の 2 つはスキャンとしても、PDF 自身の記号からも読みます。各曲は独立したプロセスで読み、読み終えるとすぐ保存するので、中断した実行は続きから再開します。`--at COMMIT` はあるコミットのプログラムで読み、`--compare` は 2 つの列を曲ごとに並べます。テストセットは非公開です。リリースのときだけ、コミット済みのプログラムで読み、その曲名は示しません。 |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | 訓練セットの 1 曲または 1 種類の曲と、読み取りが見落としたものや作り出したもの。 |
| `tools/accuracy/accuracy_table.py` | `ACCURACY-TABLE.csv` に保存された各列の最新の数値を表示します。`benchmark.py` を実行すると、読んだ列がそこに記録されます。 |
| `tools/accuracy/release_record.py VERSION RUN` | リリースの読み取り結果を公開します：`tools/accuracy/releases/VERSION.json` と `ACCURACY.md`。数値が前のリリースより低い場合は拒否します。 |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | ベンチマーク用の新しい曲：シードからランダムに作曲し、LilyPond で組版した音楽。読み取りを、一度も調整に使っていない曲で試すためのものです。 |
| `tools/i18n.py extract`、`check`、`merge`、`rename` | インターフェースの文字列を `messages.json` に集めます。未翻訳、古い翻訳、壊れた翻訳を報告します。JSON ファイルの翻訳を加えます。言い換えた文字列の翻訳を引き継ぎます。 |
| `tools/make_icon.py`、`make_smufl_subset.py` | アイコンと、音楽フォントのサブセット。 |

ドキュメントは `docs/` に、翻訳は `docs/locales/<code>/` にあります。サイトは生成物で、`main` が変わるたびに `docs/` から作り直されます（`.github/workflows/pages.yml`）。ただし、`main` のバージョンがまだ公開されていない間は作り直されず、公開されたときに作り直されます。生成された HTML を手で編集せず、ドキュメントを変更したら再生成した `website/` も一緒にコミットしてください。説明は、コードとテストで確認できることに限ってください。

## Windows パッケージのビルド

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

テストを実行し、PyInstaller のフォルダー、ポータブル zip（`dist\Euterpes-Portable.zip`）、Inno Setup インストーラー（`dist\Euterpes-Setup.exe`。Inno Setup 6 が必要）をビルドし、パッケージ化したプログラムの `--self-test` を実行します。`Euterpes.exe` の横に `euterpes-cli.exe` も同梱します。

## インストーラーのテスト

ビルドの後で：

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

このスクリプトは、あなた自身の Euterpes には決して触れません。`dist\Euterpes` から別名（*EuterpesProbe*：独自のアンインストール項目、設定キー、データフォルダーを持つ）の試験用インストーラーを作り、一時フォルダーにサイレントインストールし、設定をそのフォルダーに置いてインストールしたプログラムのセルフテストを実行し、スタートメニューのショートカットとアンインストール項目を確認し、アンインストールして、残すべきもの以外が残っていないことを確認します。`-DeleteData` を付けると、アンインストーラーは使い捨てのライブラリ、試験用の設定、そのデータフォルダーを削除します。`-Interactive` を付けると、アンインストールはアンインストーラー自身のウィンドウを通ります。`packaging\test_data_form.py` が「完全に削除しますか？」に答え、データのフォームがチェックなしで開くことを確認し、`-DeleteData` ならチェックを入れ、OK を押し、フォームの画像を保存して、最後のメッセージを閉じます。ウィンドウメッセージを送るだけでマウスは動かしませんが、ウィンドウは一瞬表示されます。最後に、開始時に取った実際の設定のコピーと比べ、変わっていれば失敗します。ログとフォームの画像は一時フォルダーに残ります。`-Soundfont light|standard|best` を付けると、サウンドフォントのダウンロードもテストします。

## モジュール追加の流れ

機能追加では通常、次の順に変更します。

1. `core/` — ドメインロジックとユニットテスト・プロパティテスト。
2. `services/` — ロジックを組み合わせるユースケース。テストではフェイクを使用。
3. `adapters/` — 実際のハードウェアまたは外部プログラム。フェイクとの契約テストを追加。
4. `ui/` — オフスクリーンでテストするウィジェット。
5. `docs/` と `CHANGELOG.md`。

[アーキテクチャ](architecture.md)を参照してください。
