# Erste Schritte

## Voraussetzungen

- Windows 10 oder neuer, 64-Bit, oder ein 64-Bit-Linux-Desktop: getestet unter Debian 13; Ubuntu 24.04 oder neuer und andere Distributionen mit glibc 2.39 oder neuer sollten funktionieren.
- Ein Audioausgabegerät.
- Optional: ein MIDI-Keyboard oder ein Mikrofon zum [Üben](practice.md) und [Aufnehmen](recording.md).
- Optional: [LilyPond](https://lilypond.org/) 2.24 oder neuer für druckreifen Notensatz.

## Installieren

1. Lade **Euterpes-Setup.exe** vom [neuesten Release](https://github.com/DutraIRS/Euterpes/releases/latest) herunter und starte sie. Oder entpacke **Euterpes-Portable.zip** und starte `Euterpes.exe`.
2. Das Installationsprogramm fragt, welche Soundfont es herunterladen soll (falls überhaupt eine) und wo deine **Bibliothek** mit Stücken liegen soll (*Documents\Euterpes\Library*, wenn du keinen anderen Ordner wählst); siehe [Die Bibliothek](library.md#choose-where-it-lives). Eine stille Installation nimmt `/LIBRARY=<folder>` und `/SOUNDFONT=light|standard|best|none` an.
3. Das Installationsprogramm kann auch ein Desktopsymbol anlegen und `.ly`-Dateien mit Euterpes verknüpfen, sodass ein Doppelklick sie öffnet. Euterpes hat nur ein Fenster: Eine Datei, die du öffnest, während es läuft, geht an dieses Fenster, das zuerst anbietet, deine Änderungen zu speichern, und dann in den Vordergrund kommt.

Jedes Paket liegt im [neuesten Release](https://github.com/DutraIRS/Euterpes/releases/latest), jeweils mit seiner SHA-256-Prüfsumme in `SHA256SUMS.txt`:

| Paket | Für | So geht’s |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 und 11, 64-Bit | Ausführen. Es fragt nach Soundfont und Bibliothek, wie oben. |
| **Euterpes-Portable.zip** | Windows, ohne Installation | Irgendwo entpacken und `Euterpes.exe` starten. Einstellungen und Protokolle landen wie beim Installationsprogramm in `%LOCALAPPDATA%\Euterpes`, und beim ersten Start wird gefragt, wo die Bibliothek liegen soll. |
| **Microsoft Store** | Windows | Aus dem Store beziehen; der Store hält es aktuell. |
| **Euterpes-Linux-amd64.deb** | Debian und Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Jedes 64-Bit-Linux | Irgendwo entpacken und `Euterpes/Euterpes` starten. |
| **Euterpes-Linux-x86_64.flatpak** | Jedes Linux mit Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, dann `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Jedes Linux mit snapd | `sudo snap install euterpes` oder über [den Snap Store](https://snapcraft.io/euterpes); er hält es aktuell. |

Für Ton wird PortAudio (`libportaudio2`) benötigt, das die .deb mitinstalliert; für druckreifen Notensatz `sudo apt install lilypond`. Das Flatpak kann deinen Home-Ordner lesen und verwendet die Audiogeräte; das Snap verlangt dasselbe über seine Interface-Plugs.

Euterpes braucht kein Konto und kein Internet.

## Der erste Start

**Du solltest sehen:** die Seite „Schreiben“ mit geöffnetem *Epitaph des Seikilos*: links der LilyPond-Text, rechts das Notensystem, unten die Wiedergabeleiste.

Einmalig kann Folgendes angeboten werden:

- **Wähle deine Bibliothek.** Wähle einen Ordner für deine [Bibliothek](library.md). Vorgabe ist *Documents\Euterpes\Library*. Zehn Stücke zum Ausprobieren werden dort abgelegt. Nach der Windows-Installation, die bereits danach gefragt hat, wird dies übersprungen und die Bibliothek sofort gefüllt.
- **Orpheus’ Reise.** Ein kurzes Abenteuer, das dir das Programm Fähigkeit für Fähigkeit beibringt. Wähle *Das Abenteuer beginnen* oder *Jetzt nicht*. Es wartet jederzeit im Menü **Hilfe**.

## Das Fenster

Eine Leiste links wählt die Seite:

| Seite | Kürzel | Wofür |
|---|---|---|
| Schreiben | Strg+1 | Text und Notensystem. |
| Üben | Strg+2 | Die eigene Stimme spielen. |
| Stimmgerät | Strg+3 | Ein Instrument stimmen. |
| Metronom | Strg+4 | Ein Klick mit schwingendem Pendel. |
| Bibliothek | Strg+5 | Deine Stücke. |

Unter der Leiste stehen **Spenden** (Euterpes ist kostenlos; Spenden öffnet Ko-fi) und **Optionen** (Strg+,).

Die Leiste unten enthält Wiedergeben, Stopp, das Tempo, eine Schaltfläche zum Metronom, die Schalter für Mikrofon und Ton und eine Anzeige der Probleme im Text.

## Eine Partitur öffnen

Drücke **Strg+O** und wähle eine `.ly`-Datei. Du kannst Euterpes auch mit einer Datei starten: `Euterpes.exe piece.ly`, oder zieh eine Datei aus dem Explorer oder einem Dateimanager auf das Fenster: Eine `.ly`-Datei wird geöffnet, jede andere (MusicXML, MIDI, eine Aufnahme, eine gescannte Seite) wird importiert. Andere Dateiarten siehe [Import und Export](import-export.md).

Mit **Strg+S** speicherst du. Euterpes speichert genau den Text, den du siehst. Hat ein anderes Programm die Datei geändert, seit Euterpes sie gelesen hat, wirst du vorher gefragt, und diese Fassung wird unter einem anderen Namen daneben aufbewahrt.

## Designs und Sprache

*Ansicht ▸ Design des Programms* (oder Optionen) bietet Windows folgen (unter Linux Systemeinstellung folgen), Hell, Dunkel, Sepia, Mitternacht, Schwarz und Hoher Kontrast. Die Wahl wird gespeichert. *Optionen ▸ Allgemein ▸ Sprache* wählt die Sprache, die ab dem nächsten Start gilt, und *Optionen ▸ Barrierefreiheit* die Größe des ganzen Programms, von 100 bis 200 %. In den Optionen gibt es außerdem *Lange Zeilen im Editor am Fensterrand umbrechen*: standardmäßig aus, damit ein langer Takt auf einer Textzeile bleibt; setze den Haken, um den Text stattdessen an der Breite des Bereichs umzubrechen.

## Updates

Etwa vier Sekunden nach dem Start sendet Euterpes eine einzige HTTPS-Anfrage nach `https://dutrairs.github.io/Euterpes/version.json`. Sie enthält die Programmversion im User-Agent und sonst nichts. Gibt es eine neuere Version, sagt ein kleiner Hinweis in einem Satz, was neu ist, und bietet **Herunterladen** an; er erscheint einmal pro Version. **Herunterladen** öffnet bei einem Snap den Snap Store, bei einer `.deb`-Installation das neueste `.deb`, unter Windows den Microsoft Store und sonst die Downloads auf der Website. Unter Windows erscheint der Hinweis erst, wenn der Microsoft Store die neue Version anbietet, was einige Tage nach einer Veröffentlichung sein kann. Fehler bleiben unbemerkt.

Zum Abschalten entfernst du den Haken bei *Hilfe ▸ Beim Start nach Updates suchen* oder bei *Beim Start nach Updates suchen* in den Optionen.

## Deinstallieren

Nutze *Einstellungen ▸ Apps* oder das Deinstallationsprogramm im Installationsordner. Es zeigt ein leeres Kästchen, **Delete the library, the settings, the logs and the caches** (dieses Kästchen ist nur englisch beschriftet): Klickst du auf *OK*, ohne es anzuhaken, wird nur das Programm entfernt, sodass du neu installieren kannst, ohne etwas zu verlieren. Was wo liegt, steht unter [Datenschutz](privacy.md#where-your-data-lives).

## Aus dem Quellcode starten

Entwickler können Euterpes aus einer Python-3.12-Umgebung starten; siehe [Entwicklung](development.md).
