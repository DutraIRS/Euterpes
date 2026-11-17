# Architektur

Euterpes besteht aus fünf Schichten. Ein Test (`tests/test_architecture.py`) lässt den Build fehlschlagen, wenn ein Import gegen eine Regel verstößt.

```text
ui/         Qt widgets. The only package that imports PySide6 widgets.
services/   Use cases without Qt: the open document, playback, practice, importing.
adapters/   Hardware and external programs: sound card, MIDI ports, LilyPond, OMR engines.
dsp/        Signal processing with numpy: synthesiser voices, clicks, pitch tracking.
core/       The domain in pure Python, standard library only: the LilyPond subset, the
            score model, timing, engraving layout, practice logic, and the ports.
```

- `core` importiert ausschließlich die Standardbibliothek.
- `dsp` importiert numpy und `core`.
- `adapters` importieren ihre jeweilige Drittanbieterbibliothek, `core` und `dsp`; niemals Qt.
- `services` importieren ausschließlich `core`. Adapter werden als Konstruktorargumente übergeben.
- `ui` darf alles importieren. Außer `app.py`, dem Composition Root, importiert nichts `ui`.

Jede externe Abhängigkeit — die Uhr, die Soundkarte, der MIDI-Port, der Synthesizer, der Notensatz-Renderer, die Erkennungs-Engines — ist als kleines `Protocol` in `core/ports.py` definiert und wird in Tests durch ein Fake ersetzt. So lässt sich das gesamte Programm ohne Hardware testen und durch Umschreiben nur von `adapters/` und `ui/` auf andere Plattformen portieren.

Die Entscheidungen hinter dieser Struktur stehen in den [Entscheidungsprotokollen](https://github.com/DutraIRS/Euterpes/tree/main/docs/adr): der Technologie-Stack (ADR 1), die Schichten (ADR 2), der Text als einzige Wahrheitsquelle (ADR 3), die zwei Notensatz-Renderer (ADR 4) und die eine Uhr (ADR 5).

## Die Core-Module

| Modul | Aufgabe |
|---|---|
| `core/pitch.py` | Notierte Tonhöhen, Intervalle, Tonarten, MIDI-Nummern |
| `core/duration.py` | Notierte Dauern als exakte Bruchteile einer ganzen Note |
| `core/model.py` | Das Partiturmodell: Ereignisse, Stimmen, Systeme, Takte, Wiederholungen |
| `core/bars.py` | Notierte Zeit in Takte unterteilen |
| `core/timing.py` | Tempokarte, Wiedergabereihenfolge, Takte und Schläge |
| `core/playback.py` | Partitur in zeitlich festgelegte klingende Noten umwandeln |
| `core/metronome.py` | Klick-Zeitpläne, Einzählen, Tempo durch Klopfen bestimmen |
| `core/transport.py` | Wiedergabe, Pause, Positionierung, Schleife, Tempofaktor, Halten |
| `core/midifile.py` | Ein minimaler Standard-MIDI-File-Writer |
| `core/lilypond/` | Lexer, Parser, Interpreter, Writer, Bearbeitungen, Dokument |
| `core/engraving/` | Layout des Live-Notensatzes |
| `core/practice/` | Erwartete Noten, Follower, Bewertung, Segmentierung |
