# 開発

## セットアップ

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt -r requirements-dev.txt
```

（Linux と macOS の場合：`.venv/bin/pip`。）

Python 3.12 以降が必要です。すべて `.venv` 内にインストールし、システムの Python には何も追加しません。

## 実行

```
.venv\Scripts\python -m euterpes
```

## チェック

各コミットの前に以下をすべて実行してください。CI でも同じ一式を実行します。

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- pytest：ユニット、プロパティ（Hypothesis）、ゴールデン、アーキテクチャ、契約テスト。分岐カバレッジの基準は全体85%、`core` で90%です。
- ruff：docstring 規則と関数あたり複雑度上限10を含む静的チェック。
- mypy：`euterpes/core` と `euterpes/services` を厳格モードで検査。

`lilypond` マーク付きテストは LilyPond がインストールされた環境でのみ実行されます。`hardware` マーク付きテストは実機が必要で、`-m hardware` を指定した場合のみ実行されます。

ドキュメントのソースは `docs/` にあり、静的 Rational Web サイトはこれらの Markdown ページから生成されます。`.venv\Scripts\python -m tools.build_site` で再生成してください。ドキュメントまたはサイトを変更した場合は、生成された `website/` ツリーもコミットしてください。生成 HTML を手作業で編集しないでください。Pages ワークフローは `website/` を再ビルドしてからデプロイします。貢献時の説明は、コードとテストで確認できる機能に限ってください。プロジェクト計画は機能一覧ではありません。
## 構成

[architecture.md](architecture.md) を参照してください。新規参加者が特に注意すべきルールは、`core/` は標準ライブラリのみを使い、各レイヤーは `tests/test_architecture.py` が許可するものだけを import できることです。

## モジュール追加の流れ

機能追加では通常、次の順に変更します。

1. `core/` — ドメインロジックとユニットテスト・プロパティテスト。
2. `services/` — ロジックを組み合わせるユースケース。テストではフェイクを使用。
3. `adapters/` — 実際のハードウェアまたは外部プログラム。フェイクとの契約テストを追加。
4. `ui/` — オフスクリーンでテストするウィジェット。
5. `docs/` と `CHANGELOG.md`。

## Windows パッケージのビルド

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

PyInstaller のフォルダー、ポータブル zip、Inno Setup インストーラー、MSIX パッケージが生成されます。それぞれパッケージ化されたプログラムの `--self-test` で検証されます。
