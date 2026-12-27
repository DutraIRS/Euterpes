# Entwicklung

## Einrichtung

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

(Unter Linux und macOS: `.venv/bin/python`.) Python 3.12 oder neuer. Alles wird in `.venv` installiert; nichts landet in der System-Python-Installation.

Um Scans aus dem Quellbaum zu importieren, führe einmal `.venv\Scripts\python tools\fetch_engines.py` aus: Es holt die drei Modelle, mit denen homr Musik liest, und die drei, mit denen RapidOCR Wörter liest, nach `engines/homr`, und weist jedes zurück, dessen SHA-256 nicht stimmt. Die Paketierungsskripte führen es vor dem Bauen aus.

Unter Linux kommen zuerst zwei Systempakete: die ALSA-Header, weil `python-rtmidi` kein Linux-Wheel
hat und bei der Installation kompiliert wird, und PortAudio für den Ton (Debian und Ubuntu:
`sudo apt install libasound2-dev libportaudio2`). `bash packaging/build-linux.sh` baut den App-Ordner,
das `.tar.gz` und das `.deb`; `packaging/make_appimage.sh` macht aus dem Ordner ein AppImage.

## Starten

```
.venv\Scripts\python -m euterpes            # the app
.venv\Scripts\python -m euterpes piece.ly   # open a file
.venv\Scripts\python -m euterpes --self-test
.venv\Scripts\python -m euterpes.cli check piece.ly
```

`--self-test` prüft ohne Fenster, dass sich jeder Teil importieren lässt und funktioniert. Der Build führt ihn am gepackten Programm aus.

## Prüfungen

Führe vor jedem Commit alle folgenden Prüfungen aus; CI führt genau dieselben aus.

```
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy
```

- **pytest**: Unit-, Property- (Hypothesis), Golden-, Architektur- und Vertragstests mit Branch-Coverage (Schwelle: 85 Prozent, und 90 für `euterpes/core`). Die Tests spiegeln das Paket: `tests/core/test_model.py` für `core/model.py`. Gemeinsame Partitur-Builder liegen in `tests/builders.py`, Fakes für die Ports in `tests/fakes.py`. UI-Tests laufen offscreen.
- **ruff**: Linting mit Docstring-Regeln (Google-Stil) und einer Komplexitätsgrenze von 10 pro Funktion.
- **mypy**: strict, über `euterpes/core`, `euterpes/services` und `euterpes/mobile.py`.

Die CI prüft außerdem die Abhängigkeiten auf bekannte Sicherheitslücken (`pip-audit`) und baut die Android-App mit ihren Kotlin-Unit-Tests (siehe [Euterpes unter Android](android.md#building)).

Markierungen: `-m "not lilypond"` überspringt Tests, die LilyPond brauchen; `-m hardware` führt nur die Tests aus, die ein echtes Gerät brauchen.

`tests/test_architecture.py` setzt die Schichten durch. Führe ihn nach jedem neuen Import aus.

### Im echten Fenster prüfen, nicht nur in Tests

Eine grüne Testsuite beweist wenig darüber, was ein Mensch sieht: Viele UI-Tests prüfen Zahlen, nicht den Bildschirm. Eine Funktion gilt erst als funktionierend, wenn sie im echten Fenster bedient und angesehen wurde.

- **Lesbare Offscreen-Screenshots** brauchen sowohl `QT_QPA_PLATFORM=offscreen` als auch `QT_QPA_FONTDIR=C:/Windows/Fonts`; ohne das zweite ist jeder Buchstabe ein leeres Kästchen.
- **Fass nie deine eigenen Einstellungen an:** Setze `EUTERPES_SETTINGS_FILE=<scratch>/settings.ini` und `LOCALAPPDATA=<scratch>/local`, bevor Qt importiert wird. Die Testsuite und `tools/screenshots.py` tun das bereits.
- **Bediene es wie ein Mensch:** Baue `MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())`, zeige es an und verwende `QTest`-Klicks und -Tasten auf den echten Widgets. Bring die Wiedergabe mit `clock.advance(dt)` und `window._tick()` voran. Lies den Text der Session zurück und was `RecordingSynth` spielen sollte, speichere dann `window.grab()` und sieh es dir an.
- **Probiere die Grenzfälle aus:** zwei Notensysteme, Akkorde, Pausen, Haltebögen, N-Tolen, die erste und letzte Note, Seiten-, Scroll- und Folgemodus, Zoom, ein anderes Design, ein großes Bibliotheksstück, Rückgängig und Wiederherstellen.

## Was auf der Festplatte liegt

Eingefroren mit 0.9.0, der ersten Beta: Jede spätere Version liest diese Formate, und eine Änderung braucht eine Migration.
`tests/test_formats.py` schlägt fehl, wenn eines bricht.

| Was | Wo | Version |
|---|---|---|
| Eine Partitur | eine `.ly`-Datei | die von LilyPond |
| Ein Stück der Bibliothek | `metadata.json` neben der Partitur, in einem nach dem Stück benannten Ordner | `format`, 1 (eine Datei ohne ist 1); Felder, die andere hinzufügen, bleiben erhalten |
| Ein aufgenommener Durchlauf | `take.json` und `microphone.wav` | `format`, 1 |
| Übungsverlauf | `practice-progress.json` | `version`, 1; die Datei einer späteren Version bleibt unberührt, eine unlesbare wird in `.unreadable` umbenannt |
| Einstellungen | QSettings: die Schlüssel aus `euterpes/settings.py` | kein Schlüssel wird entfernt oder bekommt einen anderen Typ |

Partituren, Metadaten und der Übungsverlauf werden mit `core.files.write_safely` geschrieben: ganz
oder gar nicht.

## Werkzeuge

| Werkzeug | Aufgabe |
|---|---|
| `tools/screenshots.py <folder>` | Rendert jede Seite des echten Programms, hell und dunkel, in PNG-Dateien. |
| `tools/build_site.py` (`python -m tools.build_site`) | Rendert `docs/` und die Website nach `website/`. |
| `tools/fetch_engines.py` | Die Modelle von homr und seinem Texterkenner, per SHA-256 festgelegt, nach `engines/`. |
| `tools/accuracy/benchmark.py train` (oder `test --at COMMIT`) | Liest den Benchmark des Imports gedruckter Musik: ein Trainingssatz und ein Testsatz (`tools/accuracy/benchmark.json`), jeder aus Scans echter Drucke, synthetischen Stücken und Mutopia-PDFs, die beiden letzten sowohl als Scan als auch aus den eigenen Zeichen des PDFs gelesen. Jedes Stück wird in einem eigenen Prozess gelesen und sofort gesichert, sodass ein abgebrochener Lauf dort weitermacht, wo er war. `--at COMMIT` liest mit dem Programm eines Commits, `--compare` stellt zwei Spalten Stück für Stück nebeneinander. Der Testsatz ist geschlossen: Er wird nur für eine Veröffentlichung gelesen, mit einem committeten Programm, und keines seiner Stücke wird genannt. |
| `tools/accuracy/omr_accuracy.py --piece NAME --misses` | Ein Stück oder eine Art von Stücken des Trainingssatzes, mit dem, was das Lesen verfehlt oder erfunden hat. |
| `tools/accuracy/accuracy_table.py` | Gibt die neuesten Zahlen jeder Spalte aus, die in `ACCURACY-TABLE.csv` stehen: Ein Lauf von `benchmark.py` trägt jede Spalte, die er liest, dort ein. |
| `tools/accuracy/release_record.py VERSION RUN` | Veröffentlicht, was eine Version liest: `tools/accuracy/releases/VERSION.json` und `ACCURACY.md`. Es weigert sich, wenn eine Zahl niedriger ist als in der Version davor. |
| `tools/accuracy/make_synthetic.py --seed N --count 20 --set train` | Neue Stücke für den Benchmark: zufällig aus einem Startwert komponierte und von LilyPond gesetzte Musik, damit der Leser an Stücken geprüft wird, an denen er nie nachgebessert wurde. |
| `tools/i18n.py extract`, `check`, `merge`, `rename` | Sammelt die Texte der Oberfläche in `messages.json`; meldet fehlende, veraltete und fehlerhafte Übersetzungen; fügt die Übersetzungen einer JSON-Datei hinzu; behält die Übersetzungen umformulierter Texte. |
| `tools/make_icon.py`, `make_smufl_subset.py` | Das Symbol und die Teilmenge der Notenschrift. |

Die Dokumentation liegt in `docs/`, die Übersetzungen in `docs/locales/<code>/`. Die Website wird generiert und bei jeder Änderung an `main` neu aus `docs/` gebaut (`.github/workflows/pages.yml`); solange die Version auf `main` noch nicht veröffentlicht ist, wartet der Bau und läuft erst mit ihrer Veröffentlichung. Bearbeite generiertes HTML nicht von Hand, und committe das neu gebaute `website/` zusammen mit Änderungen an der Dokumentation. Beschränke Aussagen auf das, was Code und Tests zeigen.

## Windows-Pakete erstellen

```
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

Das führt die Tests aus, baut den PyInstaller-Ordner, das portable ZIP (`dist\Euterpes-Portable.zip`) und den Inno-Setup-Installer (`dist\Euterpes-Setup.exe`, braucht Inno Setup 6) und führt den `--self-test` des gepackten Programms aus. Außerdem liefert es `euterpes-cli.exe` neben `Euterpes.exe` mit.

## Das Installationsprogramm testen

Nach dem Build:

```
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive
powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Interactive -DeleteData
```

Das Skript fasst dein eigenes Euterpes nie an. Es baut aus `dist\Euterpes` ein Probe-Installationsprogramm unter anderem Namen (*EuterpesProbe*: mit eigenem Deinstallationseintrag, Einstellungsschlüssel und Datenordner), installiert es still in einen temporären Ordner, führt den Selbsttest des installierten Programms mit seinen Einstellungen in diesem Ordner aus, prüft die Startmenü-Verknüpfung und den Deinstallationseintrag, deinstalliert und prüft, dass nichts übrig bleibt außer dem, was bleiben soll. Mit `-DeleteData` löscht das Deinstallationsprogramm eine Wegwerf-Bibliothek, die Einstellungen der Probe und ihren Datenordner. Mit `-Interactive` läuft die Deinstallation über die eigenen Fenster des Deinstallationsprogramms: `packaging\test_data_form.py` beantwortet „vollständig entfernen?“, prüft, dass das Datenformular mit leerem Kästchen öffnet, setzt den Haken für `-DeleteData`, drückt OK, speichert ein Bild des Formulars und schließt die abschließende Meldung. Es sendet Fenstermeldungen und bewegt nie die Maus, auch wenn die Fenster kurz zu sehen sind. Am Ende vergleicht das Skript deine echten Einstellungen mit einer zu Beginn angelegten Kopie und schlägt fehl, wenn sie sich geändert haben. Das Protokoll und das Bild des Formulars bleiben im temporären Ordner. `-Soundfont light|standard|best` testet zusätzlich einen Soundfont-Download.

## Ein Rundgang durch ein Modul

Eine neue Funktion berührt üblicherweise der Reihe nach:

1. `core/`: die Domänenlogik, mit Unit- und Property-Tests.
2. `services/`: den Anwendungsfall, der sie zusammensetzt, mit Fakes in den Tests.
3. `adapters/`: die echte Hardware oder das echte Programm, mit Vertragstests gegen das Fake.
4. `ui/`: die Widgets, offscreen getestet.
5. `docs/` und `CHANGELOG.md`.

Siehe [Architektur](architecture.md).
