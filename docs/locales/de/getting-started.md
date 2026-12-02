# Erste Schritte

## Voraussetzungen

- Windows 10 oder neuer, 64-Bit, oder ein 64-Bit-Linux-Desktop: getestet unter Debian 13; Ubuntu 24.04 oder neuer und andere Distributionen mit glibc 2.39 oder neuer sollten funktionieren.
- Ein Audioausgabegerät.
- Optional: ein MIDI-Keyboard oder ein Mikrofon zum [Üben](practice.md) und [Aufnehmen](recording.md).
- Optional: [LilyPond](https://lilypond.org/) 2.24 oder neuer für druckreifen Notensatz.
- Optional: [Audiveris](https://audiveris.github.io/audiveris/), um eingescannte Noten zu lesen.

## Installieren

1. Lade **Euterpes-Setup.exe** vom [neuesten Release](https://github.com/DutraIRS/Euterpes/releases/latest) herunter und starte sie. Oder entpacke **Euterpes-Portable.zip** und starte `Euterpes.exe`.
2. Das Installationsprogramm kann auch ein Desktopsymbol anlegen und `.ly`-Dateien mit Euterpes verknüpfen, sodass ein Doppelklick sie öffnet.

Unter Linux installierst du **Euterpes-Linux-amd64.deb** unter Debian oder Ubuntu (`sudo apt install ./Euterpes-Linux-amd64.deb`) oder entpackst **Euterpes-Linux-x86_64.tar.gz** an einem beliebigen Ort und startest `Euterpes/Euterpes`. Auf einem System mit Flatpak lädst du [**Euterpes-Linux-x86_64.flatpak**](https://github.com/DutraIRS/Euterpes/releases/latest/download/Euterpes-Linux-x86_64.flatpak) aus dem Release herunter, installierst die lokale Datei mit `flatpak install --user ./Euterpes-Linux-x86_64.flatpak` und startest sie mit `flatpak run io.github.dutrairs.euterpes`; das ist kein Flathub-Paket. Für Ton wird PortAudio (`libportaudio2`) benötigt, das die .deb mitinstalliert; für druckreifen Notensatz `sudo apt install lilypond`. Das Flatpak kann den Home-Ordner lesen und die Audio-Geräte verwenden.

Euterpes braucht kein Konto und kein Internet.

## Der erste Start

**Du solltest sehen:** die Seite Write mit geöffnetem *Song of Seikilos*: links der LilyPond-Text, rechts das Notensystem, unten die Wiedergabeleiste.

Einmalig kann Folgendes angeboten werden:

- **Bibliothek auswählen.** Wähle einen Ordner für deine [Bibliothek](library.md). Vorgabe ist *Documents\Euterpes\Library*. Zehn Stücke zum Ausprobieren werden dort abgelegt. Nach der Windows-Installation, die bereits danach gefragt hat, wird dies übersprungen und die Bibliothek sofort gefüllt.
- **Orpheus' Journey.** Ein kurzes Abenteuer, das dir das Programm Fähigkeit für Fähigkeit beibringt. Wähle *Begin the adventure* oder *Not now*. Es wartet jederzeit im Menü **Help**.

## Das Fenster

Eine Leiste links wählt die Seite:

| Seite | Kürzel | Wofür |
|---|---|---|
| Write | Strg+1 | Text und Notensystem. |
| Practice | Strg+2 | Den eigenen Part spielen. |
| Tuner | Strg+3 | Ein Instrument stimmen. |
| Metronome | Strg+4 | Ein Klick mit schwingendem Pendel. |
| Composition | Strg+5 | Instrumentensysteme hinzufügen. |
| Library | Strg+6 | Deine Stücke. |

Unter der Leiste stehen **Donate** (Euterpes ist kostenlos; Donate öffnet Ko-fi) und **Options** (Strg+,).

Die Leiste unten enthält Play, Stop, das Tempo, einen Knopf zum Metronom, die Schalter für Mikrofon und Ton und eine Anzeige der Probleme im Text.

## Eine Partitur öffnen

Drücke **Strg+O** und wähle eine `.ly`-Datei. Du kannst Euterpes auch mit einer Datei starten: `Euterpes.exe piece.ly`. Andere Dateiarten siehe [Import und Export](import-export.md).

Mit **Strg+S** speicherst du. Euterpes speichert genau den Text, den du siehst.

## Designs

*View ▸ Theme* (oder Options) bietet Follow Windows (unter Linux Follow the system), Light, Dark, Sepia, Midnight und High contrast. Die Wahl wird gespeichert.

## Updates

Etwa vier Sekunden nach dem Start sendet Euterpes eine einzige HTTPS-Anfrage nach `https://dutrairs.github.io/Euterpes/version.json`. Sie enthält die Programmversion im User-Agent und sonst nichts. Gibt es eine neuere Version, bietet ein kleiner Hinweis **Download** an (öffnet die Release-Seite); er erscheint einmal pro Version. Fehler bleiben unbemerkt.

Zum Abschalten entfernst du den Haken bei *Help ▸ Check for updates at startup* oder bei *Check for updates at startup* in den Options.

## Deinstallieren

Nutze *Einstellungen ▸ Apps* oder das Deinstallationsprogramm im Installationsordner. Es fragt, ob **deine Bibliothek und alle Daten von Euterpes** gelöscht werden sollen (Einstellungen, Protokolle, Caches, Kopien von Soundfonts). Vorgabe ist, alles zu behalten, damit du neu installieren kannst, ohne etwas zu verlieren. Was wo liegt, steht unter [Datenschutz](privacy.md).

## Aus dem Quellcode starten

Entwickler können Euterpes aus einer Python-3.12-Umgebung starten; siehe [Entwicklung](development.md).
