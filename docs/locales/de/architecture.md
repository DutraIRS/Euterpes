# Architektur

Euterpes besteht aus fünf Schichten. Ein Test (`tests/test_architecture.py`) lässt den Build fehlschlagen, wenn ein Import gegen eine Regel verstößt.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, recording, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, homr, MP3.
dsp/        Signal processing with numpy: synthesiser voices, soundfonts, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` importiert ausschließlich die Standardbibliothek.
- `dsp` importiert numpy und `core`.
- `adapters` importieren ihre jeweilige Drittanbieterbibliothek, `core` und `dsp`; niemals Qt.
- `services` importieren ausschließlich `core`. Adapter werden als Konstruktorargumente übergeben.
- `ui` darf alles importieren. Nichts importiert `ui` außer `app.py`, dem Composition Root, und `cli.py`, das Bilder mit dem Painter des Notensetzers offscreen zeichnet.

Jede externe Abhängigkeit (die Uhr, die Soundkarte, der MIDI-Port, der Synthesizer, der Druck-Notensetzer, die Erkennungs-Engines, der MP3-Encoder) ist ein kleines `Protocol` in `core/ports.py`, mit einem Fake in den Tests. Deshalb lässt sich das ganze Programm ohne Hardware testen.

Drei Regeln prägen den Code:

1. **Der Text ist die Wahrheit.** Eine Partitur ist eine `.ly`-Datei. Bearbeitungen im Notensystem sind reine Funktionen, die Textänderungen zurückgeben (`core/lilypond/note_edits.py`, `editing.py`); das Partiturmodell wird nie geändert und zurückgeschrieben.
2. **Exakte Zeit.** Notierte Positionen und Längen sind `Fraction`s einer ganzen Note. Erst am Rand werden sie zu Float-Sekunden.
3. **Ports statt Hardware.** Ein Port kommt zusammen mit seinem ersten Nutzer hinzu.

Die Entscheidungen dahinter stehen in den [Entscheidungsprotokollen](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): der Technologie-Stack (ADR 1), die Schichten (ADR 2), der Text als einzige Wahrheitsquelle (ADR 3), die zwei Notensetzer (ADR 4) und die eine Uhr (ADR 5).

## Die Core-Module

| Modul | Aufgabe |
|---|---|
| `core/pitch.py`, `duration.py` | Notierte Tonhöhen, Tonarten, Intervalle; Dauern als exakte Brüche |
| `core/model.py` | Das Partiturmodell: Ereignisse, Stimmen, Notensysteme, Takte, Wiederholungen |
| `core/lilypond/` | Lexer, Parser, Interpreter, Writer, Textänderungen, Dokument |
| `core/bars.py`, `timing.py` | Zeit in Takte schneiden; Tempokarte, Wiedergabereihenfolge |
| `core/playback.py` | Partitur in zeitlich festgelegte klingende Noten umwandeln |
| `core/metronome.py`, `transport.py`, `looping.py` | Klicks und Vorzähler; Wiedergabe, Springen, Tempo; Schleife und Temporampe |
| `core/engraving/`, `engraved.py` | Das Layout des Live-Notensetzers; das von LilyPond gesetzte Ergebnis |
| `core/practice/` | Erwartete Noten, Follower, Bewertung, Kalibrierung, Schwächenstatistik, Vorschläge |
| `core/exercises/` | Die Musik der Übungen (Phrasenpläne, Rhythmen, Melodien) und die Bewertung des Diktats |
| `core/recording.py` | Live gespielte Noten, in eine Partitur verwandelt |
| `core/importers/`, `core/exporters/` | MusicXML, MIDI, LaTeX hinein; MusicXML hinaus |
| `core/instruments.py`, `tuning.py` | Tonumfänge der Instrumente; Stimmgerät-Mathematik und Saiten |
| `core/library.py` | Die Metadaten der Stücke in der Bibliothek |
| `core/midifile.py` | Ein minimaler Writer für Standard-MIDI-Dateien |

## Die anderen Schichten

| Schicht | Beispiele |
|---|---|
| `dsp/` | `synth.py` (integrierte Stimmen), `sf2.py` und `soundfont.py` (SoundFont-2-Dateien), `switching.py`, `offline.py` (Rendern in Samples), `flac.py` (FLAC-Export, nur mit numpy), `pitch.py` (YIN), `click.py`, `woodblock.py` (der Klang des Rhythmusspiels) |
| `adapters/` | `audio.py` (Soundkarte), `midi.py`, `lilypond.py`, `omr.py` (homr, ausgeführt von `omr_worker.py` in einem eigenen Prozess), `mp3.py` (LAME), `ogg.py` (Ogg Vorbis, über soundfile), `updates.py` |
| `services/` | `session.py`, `player.py`, `practice.py`, `progress.py`, `recorder.py`, `library.py`, `importing.py`, `listening.py` |
| `ui/` | `main_window.py` (die Verdrahtung; `window_parts.py` baut seine Teile, die Dateien `*_controller.py` enthalten seine Funktionen), die Seiten, `exercises.py` (die Reiter der Übungen), `staff_editor.py` (Gesten im Notensystem zu Textänderungen), `score_view.py`, `theme.py`, `tutorial.py` |

Veränderlicher Zustand lebt in wenigen Services; das Modell in `core` ist eingefroren (`slots`-Dataclasses).
