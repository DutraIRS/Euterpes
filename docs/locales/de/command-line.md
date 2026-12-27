# Kommandozeile

`euterpes-cli` erledigt ohne Fenster die Aufgaben des Programms. Es wird neben `Euterpes.exe` installiert (sowie als `euterpes-cli` mit `pip install`) und ist für Skripte und Stapelverarbeitung gedacht: einen Ordner voller Partituren prüfen, einen Stapel MusicXML-Dateien umwandeln oder das Audio einer Bibliothek berechnen.

```
euterpes-cli check piece.ly                      # problems; exit code 1 if there are any
euterpes-cli convert song.musicxml -o song.ly    # MusicXML, MEI, ABC, MIDI, LaTeX, a scan or a recording
euterpes-cli convert take.mp3 -o take.musicxml   # any format to any other, through LilyPond
euterpes-cli export piece.ly -o piece.pdf        # .pdf .png .jpg .svg .mid .wav .flac .mp3 .ogg .musicxml .ly
euterpes-cli render piece.ly -o piece.mp3        # the sound (.wav, .flac, .mp3 or .ogg); add --soundfont your.sf2 for your own
euterpes-cli --json check *.ly                   # answers in JSON, for scripts
euterpes-cli info piece.ly                       # titles, metre, key, tempo, length, each staff
euterpes-cli transpose piece.ly --to Bb -o b.ly  # to a key, or --interval "up M3"
euterpes-cli part piece.ly --staff cello -o c.ly # one staff as its own score; no --staff lists them
euterpes-cli library list                        # the library, under its folders
euterpes-cli library add song.musicxml --folder romantic/chopin
```

## Befehle

- **check** liest Partituren und nennt Unverständliches mit Zeile und Spalte. Mit `--left-out` nennt es außerdem Einstellungen und Befehle, die der Text bewahrt, die Partitur aber weder anzeigt noch wiedergibt; sie zählen als Anmerkungen, durch die die Prüfung nicht fehlschlägt. Bewahrte, aber nicht gezeichnete Bestandteile zählen nicht als Probleme. Unbekannte Befehle sind Warnungen, außer die Datei bindet mit `\include` eine andere ein, die sie definieren könnte. Der Aufruf eines von Euterpes' eigenen [stummen Befehlen](score-text.md#silent-commands) in einer Datei ohne den Block, der sie definiert, ist eine Warnung: LilyPond könnte diese Datei nicht ausführen.
- **convert** importiert eine andere Dateiart und schreibt LilyPond-Text nach `-o` oder auf die Standardausgabe. Nennt `-o` ein anderes Format (`.musicxml`, `.mid`, `.pdf`, `.mp3`, alles, was `export` schreibt), wird dorthin weiterverarbeitet. `--piece N` wählt einen Teil einer LaTeX-Datei mit mehreren Stücken, eine Melodie einer ABC-Melodiensammlung, ein Stück einer MEI-Datei oder eine Stimme eines PDFs, das mehrere nacheinander druckt. Scans (PDF, PNG, JPG, TIFF, SVG) liest [homr](https://github.com/liebharc/homr), das mit Euterpes geliefert wird; Aufnahmen (WAV, MP3, FLAC, Ogg) werden als eine Stimme transkribiert. Eine von Euterpes exportierte Datei gibt die Partitur unverändert zurück ([eingebettete Kopie](import-export.md#a-copy-of-the-score-in-every-file)). Bei einem Scan werden die Takte genannt, die mit der Seite zu vergleichen sind (`doubtful_bars` mit `--json`), ebenso die Seiten, von denen keine Musik gelesen wurde (`unread_pages`), und was einer Seite fehlt, wenn der Leser ihrer Wörter oder eines ihrer Zeichen versagt hat (`left_out`: die Seite und was fehlt), gleich welches Format `-o` nennt; nennt es ein anderes Format als LilyPond, wird auch gemeldet, was dieses Format nicht speichern kann (`loses`).
- **export** schreibt Bild (`.pdf`, `.png`, `.jpg`, `.svg`), MIDI, Audio (`.wav`, `.flac`, `.mp3`, `.ogg`), MusicXML (`.musicxml` oder `.xml`) oder eine Textkopie entsprechend dem Suffix von `-o`. Außer bei `--no-copy` enthält die Datei eine Partiturkopie, und was das Format von dieser Partitur nicht speichern kann, wird auf der Standardfehlerausgabe vermerkt (unter `"loses"` mit `--json`). Eine PDF enthält jede Partitur eines `\book`, eine nach der anderen, auf dem Blatt und mit den Rändern, die der `\paper`-Block der Datei festlegt; die anderen Formate nehmen die erste. Bilder zeichnet der programmeigene Notensetzer; `--engraver lilypond` setzt `.pdf`, `.png` oder `.svg` mit [LilyPond](lilypond.md) (`--lilypond PATH`, wenn es nicht im PATH liegt). Mehrseitige Bilder heißen `name-1`, `name-2` usw.
- **render** schreibt die Aufführung als 16-Bit-WAV-Datei, als FLAC-Datei mit denselben Samples in etwa halber Größe, wenn `-o` auf `.flac` endet, als Mono-MP3 mit 192 kbit/s und 44,1 kHz, wenn `-o` auf `.mp3` endet, oder als Ogg Vorbis, wenn es auf `.ogg` endet. MP3 benötigt den `lameenc`-Encoder und Ogg das Paket `soundfile`, die beide mitgeliefert werden; fehlt eines davon, meldet der Befehl das und endet mit 1. `--soundfont FILE.sf2` verwendet die eigene [Soundfont](soundfonts.md) (`--preset BANK:PROGRAM`, Standard ist das erste Preset); unbrauchbare Dateien erzeugen Fehler und Exitcode 1.
- **info** meldet Titel, Komponist, Taktzahl, Taktarten, Tonart, Tempoangaben, Länge in Sekunden, die Zahl der Probleme im Text, sowie Name, tiefste und höchste Note jedes Systems und gegebenenfalls Noten außerhalb des Instrumentenumfangs.
- **transpose** transponiert nach `--to` in eine Tonart (`D`, `Bb`, `F#m`, `c minor`) oder um `--interval` (`"up M3"`, `"down P5"`, `+m2`, `--interval=-A4`; P rein, M groß, m klein, A übermäßig, d vermindert). Tonarten wechseln mit; alles Übrige bleibt unverändert.
- **part** listet Systeme oder schreibt mit `--staff` Nummer/Name eines Systems als eigene Partitur. Die übrigen Systeme werden entfernt; Bögen, Liedtext und Kopf bleiben erhalten, wie bei *Stimme extrahieren* im Reiter Instrumente.
- **library** arbeitet mit der [Bibliothek](library.md), der des Programms, sofern `--root FOLDER` keine andere nennt. `list` zeigt alle Stücke unter ihren Ordnern; `add FILE` fügt eine `.ly`-Datei oder alles, was `convert` liest, samt PDF, MIDI und Audio hinzu; `--folder` setzt den Ort (`romantic/chopin`, in Kebab-Schreibweise), `--title` und `--composer` ersetzen, was die Datei angibt; `move PIECE-OR-FOLDER INTO` verschiebt ein Stück (anhand seines Slugs) oder einen Ordner (`/` ist die oberste Ebene); `render-audio` berechnet alles Audio neu.

`--version` gibt die Version aus und beendet sich. `--json` steht vor dem Befehl. Ein Befehl, der eine Datei schreibt, antwortet etwa mit `{"ok": true, "written": "piece.pdf"}`; `info`, `part` ohne `--staff` und `library list` antworten mit dem, was sie gefunden haben, und `check` mit den Problemen je Datei. Ein Fehlschlag ist `{"ok": false, "error": "..."}`.

## Exitcodes

| Code | Bedeutung |
|---|---|
| 0 | Alles erfolgreich. |
| 1 | Partiturprobleme, fehlende oder nicht erzeugbare Datei. |
| 2 | Ungültige Argumente. |

Nichts wird versendet; die Kommandozeile liest und schreibt nur die genannten Dateien.
