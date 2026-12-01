# Euterpes unter Android

Euterpes läuft auf Android-Tablets und -Handys über **Chaquopy**, das Python in eine normale Android-App einbettet: Native Kotlin- und Jetpack-Compose-Oberflächen, ähnlich der Desktop-Version, steuern über die Qt-freie Fassade [`euterpes.mobile`](../euterpes/mobile.py) denselben Python-Kern. Begründung: [ADR 7](adr/007-android-with-chaquopy.md).

## Status (Alpha, zunächst Tablets, Handys begonnen)

Geprüft mit einem tabletgroßen Emulator (1280 × 800 dp, Querformat), hell und dunkel, am 23. November 2026:

- **Fenster** wie am Desktop: Seitenleiste (Spenden und Optionen unten), Seite und untere Leiste (Abspielen, Stoppen, Tempo 25 bis 200 %, Metronom, Takt/Zeit, Klang).
- **Schreiben**: Ribbon-Tabs Schreiben, Zeichen, Partitur und Ansicht; Neu, Öffnen, Speichern, Import, Aufnahme und Export rechts; farbiger LilyPond-Text mit Schiebetab; Notensatz des internen Satzprogramms auf A4 mit 2-cm-Rand. Zoomen per Pinch, Ziehen, Anpassen, Blättern und Wiedergabecursor. Partiturpapier bleibt unabhängig vom Design hell.
- **Bearbeiten wie am Desktop**: Note antippen und Symbol wählen; Notenwerte, Pausen, Vorzeichen, Tonhöhe, Note hinzufügen und Zwischenablage; Artikulationen, Verzierungen, Dynamik, Keile, Wörter; Tempo, Wiederholungen, Pedal, Schlüssel, Tonarten und Taktarten. Langer Druck benennt Symbole. Befehle stammen aus `euterpes/core/lilypond/commands.py`. Rückgängig/Wiederholen bleibt oben. Auch der Text ist editierbar und die Partitur folgt nach Tippause.
- **Bearbeiten oder Lesen**: *Bearbeiten* neben Rückgängig wechselt Auswahl und reine Lesefunktion. Im Lesemodus verschiebt ein Finger die Partitur, zwei zoomen, Doppeltipp zoomt ein oder auf Seitenbreite; nichts bleibt ausgewählt. Auf Handys zeigt das Ribbon Tabs nur beim Bearbeiten.
- **Neu und Speichern** wie am Desktop: Neu beginnt mit kurzer Melodie; mitgelieferte Stücke öffnen als Kopie und fragen beim ersten Speichern nach einem Titel. Eigene Stücke liegen unter *Meine Partituren* samt Bildern; später wird dorthin gespeichert. Stern am Titel und Nachfrage vor Verlust.
- **Export** mit Android-Dateiauswahl: PDF auf A4 mit 2-cm-Rand und Seitenzahlen, großes PNG/SVG (SVG enthält Umrisse und Bilder), MIDI, WAV (interner additiver Synthesizer in `Rendering.kt`), MusicXML und LilyPond-Text. MP3 steht als nicht verfügbar markiert, da Android keinen MP3-Encoder enthält.
- **Bibliothek**: Mitgelieferte Stücke werden beim ersten Start in den App-Speicher kopiert und wie am Desktop als Epoche/Autor/Stück angezeigt; Antippen zeigt Details, erneutes Antippen öffnet.
- **Metronom**: Desktop-Pendel; Stab ziehen setzt Tempo, antippen stoppt; 30 bis 250 pro Minute, Schläge pro Takt, Akzent, Tempo tippen. Es ist dasselbe Metronom wie unten; das kleine Pendel schlägt auf jeder Seite.
- **Stimmgerät**: YIN-Tonhöhenerkennung (`euterpes/dsp/pitch.py`, Kotlin in `Listening.kt`) bestimmt Note und Cent gegen die nächste oder gewählte Note. Referenzton haltend oder angeschlagen, Saiten oder beliebige Note, A4 von 400 bis 480 Hz. Android fragt einmal nach Mikrofonzugriff; Gehörtes bleibt nicht erhalten.
- **Globales Mikrofon-Stummschalten** in der unteren Leiste wie am Desktop.
- **Optionen** als Seite: sechs Designs, Bildverzögerung gegenüber Klang (0 bis 500 ms), Spenden und Programminformationen.
- **Taktansichten**: Pendel, Schlagbalken, schwingender Ball und Kreis; Antippen startet/stoppt.
- **Symbol** adaptiv, aus `tools/lyre.svg` über `tools/make_icon.py`; Launcher und Designs passen die Form bzw. Färbung an.
- **Handys**: unter 600 dp Breite oder 480 dp Höhe wechseln sofort beim Drehen/Entfalten die Layouts. Schreiben, Üben, Komposition, Bibliothek und Optionen (`≡`) liegen unten; Stimmgerät und Metronom öffnen aus der Steuerleiste. Eine schmale obere Leiste enthält Seitentitel, Bearbeiten, Rückgängig, Wiederholen, Text und Dateibefehle. Ribbon-Tabs liegen am Fuß von Schreiben und öffnen Gruppen über der weiterhin sichtbaren Partitur; Text kann die Partitur ersetzen. Partituren werden auf 100-mm-Papier gesetzt und fließen neu. Wiedergabe, Stopp, Position, Stimmgerät, Metronom, Tempo, Mikrofon und Klang bleiben sichtbar; Bibliotheksdetails stehen unter dem Baum, Metronom-/Stimmgerät-Bedienung bricht um.

Noch nicht auf Android: Gesangstext und Titel im Ribbon, Notenziehen, Mehrfachauswahl, Üben, Komposition, Desktop-Soundfonts (Androids General-MIDI-Synth wird verwendet), MP3, Stimmverlaufsdiagramm und Sitzungsübersicht, Import, Rollen-/Folgemodi, Übersetzungen und Querformat-Handylayout (siehe [Handys](../android/PHONES.md)).

## Bauen

Das Gradle-Projekt liegt in `android/`.

- Öffne `android/` in Android Studio oder starte dort `gradlew assembleDebug` mit JDK 17 oder neuer und Android SDK (API 35). Unter Windows etwa: `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…` und dann `gradlew assembleDebug`.
- Der Build kopiert das Paket `euterpes` ohne `ui/`, Desktop-Adapter und Kommandozeile sowie die Schrift Bravura und das Symbol als Android-Ressourcen.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` installiert auf Gerät oder Emulator. Tablet-Layout im Handy-Emulator: `adb shell wm size 2560x1600` und `adb shell wm density 320`; zurück mit `wm size reset` und `wm density reset`.

## Quellcodeorte

| Bereich | Ort |
|---|---|
| Kotlin-Fassade für Bibliothek, Satz, MIDI, Metronom und Stimmgerät | `euterpes/mobile.py` |
| Mit Desktop gemeinsames Seitenlayout | `euterpes/core/engraving/pages.py` |
| Android-Pfade (`IS_ANDROID`, privater App-Ordner) | `euterpes/paths.py` |
| Fenster, Leisten, Optionen, Layoutwahl | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Handyfenster, untere Seiten und Bedienelemente | `Phone.kt` |
| Seiten | `WritePage.kt`, `LibraryPage.kt`, `MetronomePage.kt`, `TunerPage.kt` |
| Partiturzeichnung und Cursor | `ScoreView.kt`, `Engraving.kt` |
| Zustand und Python-Aufrufe | `AppState.kt`, `Python.kt` |
| Wiedergabe, Klick, Ton | `Player.kt`, `Sound.kt` |
| Mikrofon und YIN | `Listening.kt` (Tests in `app/src/test/`) |
| Export und WAV | `Exports.kt`, `Rendering.kt` |
| SVG-Schreiber | `euterpes/core/engraving/svg.py` |
| Farben und Widgets | `Theme.kt`, `Widgets.kt` |
| Fassadentests | `tests/test_mobile.py` |
