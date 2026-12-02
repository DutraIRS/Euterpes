# はじめに

## 必要なもの

- Windows 10 以降の 64 ビット版、または 64 ビットの Linux デスクトップ (Debian 13 で確認済み。Ubuntu 24.04 以降や、glibc 2.39 以降のほかのディストリビューションでも動作するはずです)。
- 音声出力デバイス。
- 任意: [練習](practice.md)や[録音](recording.md)に使う MIDI キーボードまたはマイク。
- 任意: 印刷品質の浄書用に [LilyPond](https://lilypond.org/) 2.24 以降。
- 任意: スキャンした楽譜を読み取る [Audiveris](https://audiveris.github.io/audiveris/)。

## インストール

1. [最新リリース](https://github.com/DutraIRS/Euterpes/releases/latest)から **Euterpes-Setup.exe** をダウンロードして実行します。または **Euterpes-Portable.zip** を展開して `Euterpes.exe` を実行します。
2. インストーラーでは、デスクトップアイコンの作成や、`.ly` ファイルを Euterpes に関連付けてダブルクリックで開けるようにすることもできます。

Linux では、Debian や Ubuntu に **Euterpes-Linux-amd64.deb** をインストールする (`sudo apt install ./Euterpes-Linux-amd64.deb`) か、**Euterpes-Linux-x86_64.tar.gz** を好きな場所に展開して `Euterpes/Euterpes` を実行します。Flatpak 対応システムでは、リリースから [**Euterpes-Linux-x86_64.flatpak**](https://github.com/DutraIRS/Euterpes/releases/latest/download/Euterpes-Linux-x86_64.flatpak) をダウンロードし、ローカルファイルを `flatpak install --user ./Euterpes-Linux-x86_64.flatpak` でインストールして、`flatpak run io.github.dutrairs.euterpes` で起動します。これは Flathub のパッケージではありません。音の再生には PortAudio (`libportaudio2`) が必要で、.deb が一緒にインストールします。印刷品質の浄書には `sudo apt install lilypond`。Flatpak はホームフォルダーを読み取り、音声デバイスを使用できます。

Euterpes にアカウントもインターネットも必要ありません。

## 初回起動

**次のように表示されます。** *Song of Seikilos* が開いた Write ページ。左に LilyPond テキスト、右に五線、下に再生バーがあります。

次の 2 つが一度だけ提案されることがあります。

- **ライブラリを選ぶ。** [ライブラリ](library.md)のフォルダーを選びます。既定は *Documents\Euterpes\Library* です。試すための 10 曲がそこに置かれます。
- **Orpheus' Journey.** プログラムの使い方をスキルごとに教える短い冒険です。*Begin the adventure* か *Not now* を選びます。いつでも **Help** メニューから始められます。

## ウィンドウ

左のレールでページを選びます。

| ページ | ショートカット | 用途 |
|---|---|---|
| Write | Ctrl+1 | テキストと五線。 |
| Practice | Ctrl+2 | 自分のパートを弾く。 |
| Tuner | Ctrl+3 | 楽器のチューニング。 |
| Metronome | Ctrl+4 | 振り子付きのクリック。 |
| Composition | Ctrl+5 | 楽器の五線を追加。 |
| Library | Ctrl+6 | あなたの曲。 |

レールの下には **Donate**（Euterpes は無料です。Donate は Ko-fi を開きます）と **Options**（Ctrl+,）があります。

下のバーには、Play、Stop、テンポ、メトロノームを開くボタン、マイクと音のスイッチ、テキストの問題の数があります。

## 楽譜を開く

**Ctrl+O** を押して `.ly` ファイルを選びます。ファイルを指定して起動することもできます: `Euterpes.exe piece.ly`。ほかの種類のファイルは[インポートとエクスポート](import-export.md)を参照してください。

**Ctrl+S** で保存します。Euterpes は見えているテキストをそのまま保存します。

## テーマ

*View ▸ Theme*（または Options）で Follow Windows (Linux では Follow the system)、Light、Dark、Sepia、Midnight、High contrast を選べます。選択は記憶されます。

## 更新

起動の約 4 秒後に、Euterpes は `https://dutrairs.github.io/Euterpes/version.json` へ HTTPS リクエストを 1 回だけ送ります。送るのはユーザーエージェントに含めたプログラムのバージョンだけです。新しいバージョンがあれば小さな通知で **Download**（リリースページを開く）が表示され、通知はバージョンごとに 1 回だけです。失敗しても何も表示されません。

確認をやめるには、*Help ▸ Check for updates at startup* または Options の *Check for updates at startup* のチェックを外します。

## アンインストール

*設定 ▸ アプリ*、またはインストール先フォルダーのアンインストーラーを使います。**ライブラリと Euterpes のすべてのデータ**（設定、ログ、キャッシュ、サウンドフォントのコピー）を削除するか確認されます。既定ではすべて残るので、何も失わずに再インストールできます。何がどこにあるかは[プライバシー](privacy.md)を参照してください。

## ソースから実行

開発者は Python 3.12 の環境から Euterpes を実行できます。[開発](development.md)を参照してください。
