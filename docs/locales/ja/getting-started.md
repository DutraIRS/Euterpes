# はじめに

## 必要なもの

- Windows 10 以降の 64 ビット版、または 64 ビットの Linux デスクトップ (Debian 13 で確認済み。Ubuntu 24.04 以降や、glibc 2.39 以降のほかのディストリビューションでも動作するはずです)。
- 音声出力デバイス。
- 任意: [練習](practice.md)や[録音](recording.md)に使う MIDI キーボードまたはマイク。
- 任意: 印刷品質の組版用に [LilyPond](https://lilypond.org/) 2.24 以降。

## インストール

1. [最新リリース](https://github.com/DutraIRS/Euterpes/releases/latest)から **Euterpes-Setup.exe** をダウンロードして実行します。または **Euterpes-Portable.zip** を展開して `Euterpes.exe` を実行します。
2. インストーラーは、ダウンロードするサウンドフォント（ダウンロードしないことも選べます）と、曲の**ライブラリ**を置く場所（別のフォルダーを選ばなければ *Documents\Euterpes\Library*）を尋ねます。[ライブラリ](library.md#保存場所を選ふ)を参照してください。サイレントインストールでは `/LIBRARY=<folder>` と `/SOUNDFONT=light|standard|best|none` を指定できます。
3. インストーラーでは、デスクトップアイコンの作成や、`.ly` ファイルを Euterpes に関連付けてダブルクリックで開けるようにすることもできます。Euterpes のウィンドウは 1 つだけです。起動中に開いたファイルはそのウィンドウに送られ、ウィンドウは先に変更を保存するか尋ねてから前面に出ます。

すべてのパッケージは[最新リリース](https://github.com/DutraIRS/Euterpes/releases/latest)にあり、それぞれの SHA-256 チェックサムが `SHA256SUMS.txt` に載っています。

| パッケージ | 対象 | 使い方 |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 / 11（64 ビット） | 実行します。上のとおり、サウンドフォントとライブラリについて尋ねます。 |
| **Euterpes-Portable.zip** | Windows（インストール不要） | 好きな場所に展開して `Euterpes.exe` を実行します。設定とログはインストーラー版と同じく `%LOCALAPPDATA%\Euterpes` に保存され、初回にライブラリの場所を尋ねます。 |
| **Microsoft Store** | Windows | Store に掲載されたら、Store から入手します。Store が最新の状態に保ちます。 |
| **Euterpes-Linux-amd64.deb** | Debian と Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | 64 ビットの Linux 全般 | 好きな場所に展開して `Euterpes/Euterpes` を実行します。 |
| **Euterpes-Linux-x86_64.flatpak** | Flatpak のある Linux | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak` のあと `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | snapd のある Linux | `sudo snap install euterpes`、または [Snap Store](https://snapcraft.io/euterpes) から。自動で更新されます。 |

音の再生には PortAudio (`libportaudio2`) が必要で、.deb が一緒にインストールします。印刷品質の組版には `sudo apt install lilypond`。Flatpak はホームフォルダーを読み取り、音声デバイスを使用できます。snap はインターフェイスのプラグを通じて同じ権限を求めます。

Euterpes にアカウントもインターネットも必要ありません。

## 初回起動

**次のように表示されます。** *セイキロスの墓碑銘* が開いた「書く」ページ。左に LilyPond テキスト、右に五線、下に再生バーがあります。

次の 2 つが一度だけ提案されることがあります。

- **ライブラリを選択。** [ライブラリ](library.md)のフォルダーを選びます。既定は *Documents\Euterpes\Library* です。試すための 10 曲がそこに置かれます。すでに場所を尋ねた Windows インストーラーを使った場合はこの手順は省かれ、ライブラリはすぐに用意されます。
- **オルフェウスの旅。** プログラムの使い方をスキルごとに教える短い冒険です。*冒険を始める* か *後で* を選びます。いつでも **ヘルプ** メニューから始められます。

## ウィンドウ

左のレールでページを選びます。

| ページ | ショートカット | 用途 |
|---|---|---|
| 書く | Ctrl+1 | テキストと五線。 |
| 練習 | Ctrl+2 | 自分のパートを弾く。 |
| チューナー | Ctrl+3 | 楽器のチューニング。 |
| メトロノーム | Ctrl+4 | 振り子付きのクリック。 |
| ライブラリ | Ctrl+5 | あなたの曲。 |

レールの下には **寄付する**（Euterpes は無料です。「寄付する」は Ko-fi を開きます）と **オプション**（Ctrl+,）があります。

下のバーには、再生、停止、テンポ、メトロノームを開くボタン、マイクとサウンドのスイッチ、テキストの問題の数があります。

## 楽譜を開く

**Ctrl+O** を押して `.ly` ファイルを選びます。ファイルを指定して起動するか（`Euterpes.exe piece.ly`）、エクスプローラーやファイルマネージャーからファイルをウィンドウにドラッグすることもできます。`.ly` ファイルは開き、それ以外（MusicXML、MIDI、録音、スキャンしたページ）はインポートされます。ほかの種類のファイルは[インポートとエクスポート](import-export.md)を参照してください。

**Ctrl+S** で保存します。Euterpes は見えているテキストをそのまま保存します。

## テーマと言語

*表示 ▸ プログラムのテーマ*（またはオプション）で *Windows に従う*（Linux では *システムに従う*）、*ライト*、*ダーク*、*セピア*、*ミッドナイト*、*ブラック*、*高コントラスト* を選べます。選択は記憶されます。*オプション ▸ 一般 ▸ 言語* で言語を選び（次回の起動から使われます）、*オプション ▸ アクセシビリティ* でプログラム全体の大きさを 100% から 200% まで設定します。オプションには *ウィンドウの端でエディタの長い行を折り返す* もあります。既定ではオフなので、長い小節もテキストの 1 行に収まります。チェックを入れると、テキストがパネルの幅で折り返されます。

## アップデート

起動の約 4 秒後に、Euterpes は `https://dutrairs.github.io/Euterpes/version.json` へ HTTPS リクエストを 1 回だけ送ります。送るのはユーザーエージェントに含めたプログラムのバージョンだけです。新しいバージョンがあれば小さな通知で新しい点が一文で示されるとともに **ダウンロード** が表示され、通知はバージョンごとに 1 回だけです。**ダウンロード** は、snap では Snap Store を、`.deb` でのインストールでは最新の `.deb` を、Windows では Microsoft Store（掲載後）を、それ以外では Web サイトのダウンロード一覧を開きます。失敗しても何も表示されません。

確認をやめるには、*ヘルプ ▸ 起動時にアップデートを確認* またはオプションの *起動時にアップデートを確認* のチェックを外します。

## アンインストール

*設定 ▸ アプリ*、またはインストール先フォルダーのアンインストーラーを使います。チェックの入っていないボックス **Delete the library, the settings, the logs and the caches** が表示されます（このボックスの文言は英語のみです）。そのまま *OK* を押すとプログラムだけが削除されるので、何も失わずに再インストールできます。何がどこにあるかは[プライバシー](privacy.md#テータの場所)を参照してください。

## ソースから実行

開発者は Python 3.12 の環境から Euterpes を実行できます。[開発](development.md)を参照してください。
