# Architektur

Euterpes besteht aus fünf Schichten. Ein Test (`tests/test_architecture.py`) lässt den Build fehlschlagen, wenn ein Import gegen eine Regel verstößt.

```text
ui/         Qt-Widgets. Das einzige Paket, das PySide6-Widgets importiert.
services/   Anwendungsfälle ohne Qt: das offene Dokument, Wiedergabe, Üben, Aufnahme, Import.
adapters/   Hardware und externe Programme: Soundkarte, MIDI-Ports, LilyPond, homr, MP3, Ogg.
dsp/        Signalverarbeitung mit numpy: Synthesizer-Stimmen, Soundfonts, Klicks, Tonhöhenerkennung.
core/       Die Domäne in reinem Python, nur Standardbibliothek: die LilyPond-Teilmenge, das
            Partiturmodell, Zeitberechnung, Notensatz-Layout, Übelogik und die Ports.
```

- `core` importiert ausschließlich die Standardbibliothek.
- `dsp` importiert numpy und `core`.
- `adapters` importieren ihre jeweilige Drittanbieterbibliothek, `core` und `dsp`; niemals Qt.
- `services` importieren ausschließlich `core`. Adapter werden als Konstruktorargumente übergeben.
- `ui` darf alles importieren. Nichts importiert `ui` außer `app.py`, dem Composition Root, `__main__.py` sowie `cli.py` mit `cli_tools.py`, die Bilder mit dem Painter des Notensetzers offscreen zeichnen.
- `mobile.py`, die Fassade der Android-App, und ihre Teile `mobile_*.py` importieren `core`, `dsp`, `services`, `paths` und `i18n`, dazu `omr_worker` mit homr für den Kamera-Scan und latex2mathml für LaTeX-Blöcke; nie Qt und nie `ui`.

Jede externe Abhängigkeit (die Uhr, die Soundkarte, der MIDI-Port, der Synthesizer, der Druck-Notensetzer, die Erkennungs-Engines, der MP3-Encoder) ist ein kleines `Protocol` in `core/ports.py`, mit einem Fake in den Tests. Deshalb lässt sich das ganze Programm ohne Hardware testen.

Drei Regeln prägen den Code:

1. **Der Text ist die Wahrheit.** Eine Partitur ist eine `.ly`-Datei. Bearbeitungen im Notensystem sind reine Funktionen, die Textänderungen zurückgeben (`core/lilypond/note_edits.py`, `editing.py`); das Partiturmodell wird nie geändert und zurückgeschrieben.
2. **Exakte Zeit.** Notierte Positionen und Längen sind `Fraction`s einer ganzen Note. Erst am Rand werden sie zu Float-Sekunden.
3. **Ports statt Hardware.** Ein Port kommt zusammen mit seinem ersten Nutzer hinzu.

Die Entscheidungen dahinter stehen in den [Entscheidungsprotokollen](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): der Technologie-Stack (ADR 1), die Schichten (ADR 2), der Text als einzige Wahrheitsquelle (ADR 3), die zwei Notensetzer (ADR 4), die eine Uhr (ADR 5), das Partiturformat, das LilyPond bleibt (ADR 6), Android mit Chaquopy (ADR 7), die vorab gerenderte Wiedergabe (ADR 8), Lesen und Bearbeiten (ADR 9), das Ergänzen des Partiturtexts (ADR 10) und ein Kern für jede Plattform (ADR 11).

## Die Core-Module

| Modul | Aufgabe |
|---|---|
| `core/pitch.py`, `duration.py` | Notierte Tonhöhen, Tonarten, Intervalle; Dauern als exakte Brüche |
| `core/model.py` | Das Partiturmodell: Ereignisse, Stimmen, Notensysteme, Takte, Wiederholungen |
| `core/lilypond/` | Lexer, Parser, Interpreter, Writer, Textänderungen, Dokument |
| `core/editing/` | Die Werkzeuge des Notensystems als reine Daten, gemeinsam für Desktop und Android: scharfgeschaltete Werkzeuge, Auswahlen, Platzierungen, Taktaktionen |
| `core/bars.py`, `timing.py` | Zeit in Takte schneiden; Tempokarte, Wiedergabereihenfolge |
| `core/playback.py` | Partitur in zeitlich festgelegte klingende Noten umwandeln |
| `core/metronome.py`, `transport.py`, `looping.py` | Klicks und Vorzähler; Wiedergabe, Springen, Tempo; Schleife und Temporampe |
| `core/engraving/`, `engraved.py` | Das Layout des Live-Notensetzers; das von LilyPond gesetzte Ergebnis |
| `core/practice/` | Erwartete Noten, Follower, Bewertung, Kalibrierung, Schwächenstatistik, Vorschläge |
| `core/exercises/` | Die Musik der Übungen (Phrasenpläne, Rhythmen, Melodien) und die Bewertung des Diktats |
| `core/recording.py`, `transcription.py` | Live gespielte Noten, in eine Partitur verwandelt; die eine Stimme, die in einer Aufnahme zu hören ist, aufgeschrieben |
| `core/importers/`, `core/exporters/` | MusicXML, MEI, ABC, MIDI und LaTeX hinein, mit den Reparaturen, die eine gescannte Seite braucht; MusicXML hinaus |
| `core/carrier.py` | Die Kopie der Partitur in jeder exportierten Datei |
| `core/latex_page.py` | Ein LaTeX-Block als Webseite mit MathML, für ein Handy ohne TeX |
| `core/instruments.py`, `tuning.py` | Tonumfänge der Instrumente; Stimmgerät-Mathematik und Saiten |
| `core/library.py` | Die Metadaten der Stücke in der Bibliothek |
| `core/midifile.py` | Ein minimaler Writer für Standard-MIDI-Dateien |

## Die anderen Schichten

| Schicht | Beispiele |
|---|---|
| `dsp/` | `synth.py` (integrierte Stimmen), `sf2.py` und `soundfont.py` (SoundFont-2-Dateien), `switching.py`, `offline.py` (Rendern in Samples), `flac.py` (FLAC-Export, nur mit numpy), `pitch.py` (YIN), `click.py`, `woodblock.py` (der Klang des Rhythmusspiels) |
| `adapters/` | `audio.py` (Soundkarte), `midi.py`, `lilypond.py`, `omr.py` (homr, ausgeführt von `omr_worker.py` in einem eigenen Prozess; die rund achtzig Module `omr_*.py` neben dem Worker in `euterpes/` lesen oder berichtigen je eine Sache einer Seite, etwa Wörter, Gabeln oder Pedal), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, über soundfile), `sound_files.py` (Aufnahmen, über miniaudio), `updates.py`, `downloads.py` (Soundfonts und Tectonic, per SHA-256 geprüft) |
| `services/` | `session.py`, `player.py`, `render_playback.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (die Verdrahtung; `window_parts.py` baut seine Teile, die Dateien `*_controller.py` enthalten seine Funktionen), die Seiten, `exercises.py` (die Reiter der Übungen), `staff_editor.py` (Gesten im Notensystem zu Textänderungen), `score_view.py`, `theme.py`, `tutorial.py` |

Veränderlicher Zustand lebt in wenigen Services; das Modell in `core` ist eingefroren (`slots`-Dataclasses).
